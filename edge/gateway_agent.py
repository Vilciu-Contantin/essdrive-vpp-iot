'''Linux IoT gateway starter: simulated telemetry + command acknowledgement.'''
import os, json, time, uuid, random
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

HOST=os.getenv("MQTT_HOST","127.0.0.1")
PORT=int(os.getenv("MQTT_PORT","1883"))
TENANT=os.getenv("TENANT_ID","demo")
PLANT=os.getenv("PLANT_ID","plant-001")
DEVICE=os.getenv("DEVICE_ID","gateway-001")
INTERVAL=float(os.getenv("PUBLISH_INTERVAL_SECONDS","5"))
BASE=f"essdrive/v1/{TENANT}/{PLANT}/{DEVICE}"

def on_message(client, userdata, message):
    try:
        command=json.loads(message.payload.decode())
        # Only safe diagnostics are acknowledged by this starter agent.
        name=command.get("command")
        if name not in ("PING","REQUEST_STATUS"):
            result="FAILED"
            detail="Command not enabled in starter agent"
        else:
            result="ACKNOWLEDGED"
            detail="Gateway is reachable"
        client.publish(f"{BASE}/command-result",json.dumps({
            "command_id":command.get("command_id"),"status":result,
            "detail":detail,"timestamp":datetime.now(timezone.utc).isoformat()
        }),qos=1)
    except Exception as exc:
        print("Invalid command:",exc)

def main():
    client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id=f"essdrive-{DEVICE}")
    client.on_message=on_message
    client.will_set(f"{BASE}/status",json.dumps({"status":"COMMUNICATION_LOST"}),qos=1,retain=True)
    client.connect(HOST,PORT,30)
    client.subscribe(f"{BASE}/commands",qos=1)
    client.loop_start()
    client.publish(f"{BASE}/status",json.dumps({"status":"ONLINE"}),qos=1,retain=True)
    print(f"Gateway {DEVICE} connected to MQTT at {HOST}:{PORT}")
    try:
        while True:
            # Replace this block with a verified Modbus driver for the actual inverter/meter.
            measurements={
                "pv_power_kw":round(random.uniform(15,75),2),
                "load_power_kw":round(random.uniform(4,20),2),
                "battery_soc_pct":round(random.uniform(30,95),1),
                "battery_power_kw":round(random.uniform(-8,8),2),
                "grid_power_kw":round(random.uniform(-15,35),2)
            }
            payload={"schema_version":1,"message_id":str(uuid.uuid4()),"tenant_id":TENANT,
                     "plant_id":PLANT,"device_id":DEVICE,
                     "timestamp":datetime.now(timezone.utc).isoformat(),"measurements":measurements}
            client.publish(f"{BASE}/telemetry",json.dumps(payload),qos=1)
            print("Published:",measurements)
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        client.publish(f"{BASE}/status",json.dumps({"status":"OFFLINE"}),qos=1,retain=True)
    finally:
        client.loop_stop()
        client.disconnect()

if __name__=="__main__":
    main()
