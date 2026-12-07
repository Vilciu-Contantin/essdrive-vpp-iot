import os, json, uuid, threading, time
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import desc
import paho.mqtt.client as mqtt
from .database import Base, engine, get_db, SessionLocal
from .models import Plant, Device, Telemetry, DeviceCommand
from .schemas import PlantCreate, TelemetryIn, CommandIn
from .mqtt_service import publish_command

app = FastAPI(title="ESSDRIVE VPP API", version="0.1.0")
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def seed():
    db = SessionLocal()
    try:
        if not db.get(Plant, "plant-001"):
            db.add_all([
                Plant(id="plant-001", name="ESSDRIVE Solar Demo 01", location="București", capacity_kwp=120, owner="Demo Owner"),
                Plant(id="plant-002", name="ESSDRIVE Solar Demo 02", location="Ploiești", capacity_kwp=85, owner="Demo Owner")
            ])
        if not db.get(Device, "gateway-001"):
            db.add_all([
                Device(id="gateway-001", plant_id="plant-001", name="Linux Gateway 01", kind="gateway", status="ONLINE"),
                Device(id="gateway-002", plant_id="plant-002", name="Linux Gateway 02", kind="gateway", status="ONLINE")
            ])
        db.commit()
    finally:
        db.close()

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    seed()
    if os.getenv("DEMO_MODE", "true").lower() == "true":
        threading.Thread(target=demo_loop, daemon=True).start()
    threading.Thread(target=mqtt_listener, daemon=True).start()

def demo_loop():
    import random
    while True:
        db = SessionLocal()
        try:
            for device_id, plant_id, cap in [("gateway-001","plant-001",120),("gateway-002","plant-002",85)]:
                pv = round(random.uniform(0.35, 0.85) * cap, 2)
                load = round(random.uniform(8, 24), 2)
                payload = {"pv_power_kw": pv, "load_power_kw": load, "battery_soc_pct": round(random.uniform(35,95),1), "battery_power_kw": round(random.uniform(-12,12),2), "grid_power_kw": round(pv-load,2)}
                db.add(Telemetry(device_id=device_id, plant_id=plant_id, timestamp=datetime.now(timezone.utc), measurements=payload))
                d = db.get(Device, device_id)
                d.status, d.last_seen = "ONLINE", datetime.now(timezone.utc)
            db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()
        time.sleep(10)

def mqtt_listener():
    host = os.getenv("MQTT_HOST", "localhost")
    port = int(os.getenv("MQTT_PORT", "1883"))
    def on_connect(client, userdata, flags, reason_code, properties):
        client.subscribe("essdrive/v1/+/+/+/telemetry", qos=1)
        client.subscribe("essdrive/v1/+/+/+/status", qos=1)
        client.subscribe("essdrive/v1/+/+/+/command-result", qos=1)
    def on_message(client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
            parts = msg.topic.split("/")
            if len(parts) < 6: return
            plant_id, device_id, kind = parts[3], parts[4], parts[5]
            db = SessionLocal()
            try:
                device = db.get(Device, device_id)
                if not device: return
                device.last_seen = datetime.now(timezone.utc)
                if kind == "telemetry":
                    db.add(Telemetry(device_id=device_id, plant_id=plant_id, timestamp=datetime.fromisoformat(data["timestamp"].replace("Z","+00:00")) if data.get("timestamp") else datetime.now(timezone.utc), measurements=data.get("measurements",{})))
                    device.status = "ONLINE"
                elif kind == "status":
                    device.status = data.get("status", "ONLINE")
                elif kind == "command-result":
                    cmd = db.get(DeviceCommand, data.get("command_id"))
                    if cmd: cmd.status = data.get("status", "ACKNOWLEDGED")
                db.commit()
            finally: db.close()
        except Exception as exc:
            print("MQTT message error:", exc)
    try:
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        c.username_pw_set(os.getenv("MQTT_USERNAME") or None, os.getenv("MQTT_PASSWORD") or None)
        c.on_connect, c.on_message = on_connect, on_message
        c.connect(host, port, 10)
        c.loop_forever()
    except Exception as exc:
        print("MQTT listener unavailable; REST ingestion remains available:", exc)

@app.get("/health")
def health():
    return {"status":"ok","service":"essdrive-vpp-api"}

@app.get("/api/v1/plants")
def list_plants(db: Session = Depends(get_db)):
    return db.query(Plant).all()

@app.post("/api/v1/plants")
def create_plant(body: PlantCreate, db: Session = Depends(get_db)):
    if db.get(Plant, body.id): raise HTTPException(409, "Plant ID already exists")
    plant = Plant(**body.model_dump())
    db.add(plant); db.commit(); db.refresh(plant)
    return plant

@app.get("/api/v1/devices")
def list_devices(db: Session = Depends(get_db)):
    return db.query(Device).all()

@app.get("/api/v1/telemetry/latest")
def latest_telemetry(db: Session = Depends(get_db)):
    rows = db.query(Telemetry).order_by(desc(Telemetry.timestamp)).limit(50).all()
    return rows

@app.post("/api/v1/telemetry")
def ingest_telemetry(body: TelemetryIn, db: Session = Depends(get_db)):
    device = db.get(Device, body.device_id)
    plant = db.get(Plant, body.plant_id)
    if not device or not plant or device.plant_id != plant.id:
        raise HTTPException(404, "Unknown device or plant association")
    ts = body.timestamp or datetime.now(timezone.utc)
    row = Telemetry(device_id=body.device_id, plant_id=body.plant_id, timestamp=ts, measurements=body.measurements)
    device.status, device.last_seen = "ONLINE", datetime.now(timezone.utc)
    db.add(row); db.commit(); db.refresh(row)
    return {"accepted": True, "id": row.id}

@app.get("/api/v1/summary")
def summary(db: Session = Depends(get_db)):
    plants = db.query(Plant).count()
    devices = db.query(Device).all()
    rows = db.query(Telemetry).order_by(desc(Telemetry.timestamp)).limit(100).all()
    latest = {}
    for r in rows:
        if r.device_id not in latest: latest[r.device_id] = r
    pv = sum(float(r.measurements.get("pv_power_kw",0)) for r in latest.values())
    load = sum(float(r.measurements.get("load_power_kw",0)) for r in latest.values())
    return {"plants":plants,"devices":len(devices),"online_devices":sum(d.status=="ONLINE" for d in devices),"pv_power_kw":round(pv,2),"load_power_kw":round(load,2),"net_power_kw":round(pv-load,2)}

@app.post("/api/v1/devices/{device_id}/commands")
def send_command(device_id: str, body: CommandIn, db: Session = Depends(get_db)):
    device = db.get(Device, device_id)
    if not device: raise HTTPException(404, "Device not found")
    if body.command not in {"PING", "REQUEST_STATUS"}:
        raise HTTPException(400, "Only non-actuating diagnostic commands are enabled in this starter")
    command_id = str(uuid.uuid4())
    cmd = DeviceCommand(id=command_id, device_id=device_id, command=body.command, parameters=body.parameters, status="PENDING")
    db.add(cmd); db.commit()
    try:
        topic = publish_command(device.plant_id, device.id, command_id, {"command":body.command,"parameters":body.parameters})
        cmd.status = "SENT"; db.commit()
        return {"command_id":command_id,"status":cmd.status,"topic":topic}
    except Exception as exc:
        cmd.status = "FAILED"; db.commit()
        raise HTTPException(503, f"MQTT publish failed: {exc}")

@app.get("/api/v1/commands")
def commands(db: Session = Depends(get_db)):
    return db.query(DeviceCommand).order_by(desc(DeviceCommand.created_at)).limit(50).all()
