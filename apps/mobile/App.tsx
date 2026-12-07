import React,{useEffect,useState} from 'react';
import {SafeAreaView,ScrollView,Text,View,StyleSheet,RefreshControl} from 'react-native';
const API=process.env.EXPO_PUBLIC_API_URL||'http://10.0.2.2:8000';
export default function App(){
 const [summary,setSummary]=useState<any>(null),[plants,setPlants]=useState<any[]>([]),[refreshing,setRefreshing]=useState(false),[error,setError]=useState('');
 async function load(){setRefreshing(true);try{const [s,p]=await Promise.all([fetch(API+'/api/v1/summary').then(r=>r.json()),fetch(API+'/api/v1/plants').then(r=>r.json())]);setSummary(s);setPlants(p);setError('')}catch{setError('API indisponibil. Verifică adresa backend-ului.')}finally{setRefreshing(false)}}
 useEffect(()=>{load();const id=setInterval(load,10000);return()=>clearInterval(id)},[]);
 return <SafeAreaView style={st.safe}><ScrollView refreshControl={<RefreshControl refreshing={refreshing} onRefresh={load}/>}>
 <Text style={st.brand}>ESSDRIVE</Text><Text style={st.kicker}>VPP MOBILE CONTROL</Text><Text style={st.title}>Portfolio</Text><Text style={st.muted}>Monitorizare centrale și gateway-uri IoT</Text>
 {error?<Text style={st.error}>{error}</Text>:null}
 <View style={st.grid}><Card label="Power plants" value={summary?.plants??'—'}/><Card label="Gateways online" value={`${summary?.online_devices??'—'} / ${summary?.devices??'—'}`}/><Card label="PV production" value={`${summary?.pv_power_kw??'—'} kW`}/><Card label="Net power" value={`${summary?.net_power_kw??'—'} kW`}/></View>
 <Text style={st.section}>Power plants</Text>{plants.map(p=><View style={st.plant} key={p.id}><Text style={st.plantName}>{p.name}</Text><Text style={st.muted}>{p.location} · {p.capacity_kwp} kWp</Text><Text style={st.id}>{p.id}</Text></View>)}
 <Text style={st.note}>Actualizare periodică · date demo până la conectarea gateway-urilor reale</Text>
 </ScrollView></SafeAreaView>
}
function Card({label,value}:{label:string,value:any}){return <View style={st.card}><Text style={st.muted}>{label}</Text><Text style={st.value}>{value}</Text></View>}
const st=StyleSheet.create({safe:{flex:1,backgroundColor:'#0a1020'},brand:{color:'#55d6b3',fontSize:18,fontWeight:'800',letterSpacing:2,marginTop:20},kicker:{color:'#71829a',fontSize:10,letterSpacing:2,marginTop:4},title:{color:'#f0f4fa',fontSize:30,fontWeight:'700',marginTop:28},muted:{color:'#8a9ab0',fontSize:12,marginTop:5},grid:{flexDirection:'row',flexWrap:'wrap',gap:10,marginTop:25},card:{width:'48%',backgroundColor:'#111e32',borderColor:'#25364e',borderWidth:1,borderRadius:12,padding:15,minHeight:95},value:{color:'#f3f6fb',fontSize:23,fontWeight:'700',marginTop:13},section:{color:'#f1f5fa',fontSize:18,fontWeight:'700',marginTop:30,marginBottom:12},plant:{backgroundColor:'#111e32',borderRadius:10,padding:15,marginBottom:9},plantName:{color:'#f0f4fa',fontWeight:'700',fontSize:14},id:{color:'#5ed5b4',fontSize:10,marginTop:8},note:{color:'#71829a',fontSize:11,marginVertical:25},error:{color:'#ffaaaa',marginTop:15}});
