import { useEffect, useState } from 'react';
import { Activity, BatteryCharging, Building2, Gauge, RadioTower, RefreshCw, Zap } from 'lucide-react';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';
type Summary = {plants:number;devices:number;online_devices:number;pv_power_kw:number;load_power_kw:number;net_power_kw:number};
type Plant = {id:string;name:string;location:string;capacity_kwp:number;owner:string};
type Device = {id:string;plant_id:string;name:string;kind:string;status:string;last_seen:string|null};
type Telemetry = {id:number;device_id:string;plant_id:string;timestamp:string;measurements:Record<string,number>};

export default function App() {
  const [summary,setSummary] = useState<Summary|null>(null);
  const [plants,setPlants] = useState<Plant[]>([]);
  const [devices,setDevices] = useState<Device[]>([]);
  const [telemetry,setTelemetry] = useState<Telemetry[]>([]);
  const [error,setError] = useState('');
  async function refresh() {
    try {
      const [s,p,d,t] = await Promise.all(['summary','plants','devices','telemetry/latest'].map(x=>fetch(`${API}/api/v1/${x}`).then(r=>{if(!r.ok) throw new Error('API error'); return r.json()})));
      setSummary(s); setPlants(p); setDevices(d); setTelemetry(t); setError('');
    } catch { setError('Nu pot accesa API-ul. Verifică dacă backend-ul rulează pe portul 8000.'); }
  }
  useEffect(()=>{refresh(); const id=setInterval(refresh,5000); return ()=>clearInterval(id)},[]);
  async function ping(id:string) {
    try { await fetch(`${API}/api/v1/devices/${id}/commands`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({command:'PING',parameters:{source:'web-dashboard'}})}); refresh(); }
    catch { setError('Comanda nu a putut fi trimisă.'); }
  }
  return <div className="shell">
    <aside><div className="brand"><div className="logo">E</div><div><b>ESSDRIVE</b><small>VPP CONTROL CENTER</small></div></div><nav><a className="active"><Gauge size={18}/> Overview</a><a><Building2 size={18}/> Power Plants</a><a><RadioTower size={18}/> IoT Devices</a><a><Activity size={18}/> Telemetry</a><a><BatteryCharging size={18}/> Energy Balance</a></nav><div className="sidefoot">VPP platform · MVP 0.1</div></aside>
    <main><header><div><span className="eyebrow">ENERGY MANAGEMENT PLATFORM</span><h1>Portfolio Overview</h1><p>Monitorizare centralizată pentru centrale și gateway-uri IoT.</p></div><button onClick={refresh}><RefreshCw size={16}/> Refresh</button></header>
      {error && <div className="error">{error}</div>}
      <section className="metrics">
        <Metric icon={<Building2/>} label="Power plants" value={summary?.plants ?? '—'} unit="active assets"/>
        <Metric icon={<RadioTower/>} label="Gateways online" value={`${summary?.online_devices ?? '—'} / ${summary?.devices ?? '—'}`} unit="device connectivity"/>
        <Metric icon={<Zap/>} label="PV production" value={summary?.pv_power_kw?.toFixed(1) ?? '—'} unit="kW"/>
        <Metric icon={<Activity/>} label="Net power" value={summary?.net_power_kw?.toFixed(1) ?? '—'} unit="kW"/>
      </section>
      <section className="panel"><div className="panelhead"><div><h2>Power plants</h2><p>Registered assets in the VPP portfolio</p></div><span className="pill">LIVE DATA / DEMO</span></div>
        <div className="tablewrap"><table><thead><tr><th>Plant</th><th>Location</th><th>Capacity</th><th>Owner</th></tr></thead><tbody>{plants.map(p=><tr key={p.id}><td><b>{p.name}</b><small>{p.id}</small></td><td>{p.location}</td><td>{p.capacity_kwp} kWp</td><td>{p.owner}</td></tr>)}</tbody></table></div>
      </section>
      <section className="panel"><div className="panelhead"><div><h2>Gateway management</h2><p>Connectivity and remote diagnostic commands</p></div></div>
        <div className="devices">{devices.map(d=><div className="device" key={d.id}><div className="deviceicon"><RadioTower/></div><div className="deviceinfo"><b>{d.name}</b><small>{d.id} · {d.plant_id}</small></div><span className={d.status==='ONLINE'?'online':'offline'}>{d.status}</span><button className="subtle" onClick={()=>ping(d.id)}>Send PING</button></div>)}</div>
      </section>
      <section className="panel"><div className="panelhead"><div><h2>Latest telemetry</h2><p>Most recent measurements received by the platform</p></div></div>
        <div className="tablewrap"><table><thead><tr><th>Device</th><th>PV (kW)</th><th>Load (kW)</th><th>Battery SOC</th><th>Timestamp</th></tr></thead><tbody>{telemetry.slice(0,8).map(t=><tr key={t.id}><td>{t.device_id}</td><td>{t.measurements.pv_power_kw ?? '—'}</td><td>{t.measurements.load_power_kw ?? '—'}</td><td>{t.measurements.battery_soc_pct ?? '—'}%</td><td>{new Date(t.timestamp).toLocaleTimeString()}</td></tr>)}</tbody></table></div>
      </section>
      <footer>ESSDRIVE · Device → MQTT → Python → PostgreSQL → Dashboard → Command back</footer>
    </main>
  </div>
}
function Metric({icon,label,value,unit}:{icon:React.ReactNode;label:string;value:string|number;unit:string}) {return <div className="metric"><div className="metric-top">{icon}<span>{label}</span></div><strong>{value}</strong><small>{unit}</small></div>}
