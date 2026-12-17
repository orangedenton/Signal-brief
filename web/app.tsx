import {createRoot} from 'react-dom/client'
import {useEffect,useState} from 'react'
import {BriefView,C,FONT,pct} from './Brief'

// Holdings live only on this phone (localStorage). The site never receives them.
type Pos={symbol:string,name:string,units:any,role:'core'|'idea',manual?:any,ref?:number}
type Holdings={coreTarget:number,sleeveCap:number,positions:Pos[]}
const KEY='sb.holdings.v1'
const EMPTY:Holdings={coreTarget:.8,sleeveCap:.2,positions:[]}
const load=():Holdings=>{try{return JSON.parse(localStorage.getItem(KEY)||'null')||EMPTY}catch{return EMPTY}}
const save=(h:Holdings)=>{try{localStorage.setItem(KEY,JSON.stringify(h))}catch{}}

// One-time setup link: #h=<base64url JSON>. Read, stored on the phone, then removed from the address.
function fromHash(){
 const m=location.hash.match(/^#h=([A-Za-z0-9_-]+)$/)
 if(!m)return null
 try{
  const h=JSON.parse(decodeURIComponent(escape(atob(m[1].replace(/-/g,'+').replace(/_/g,'/')))))
  history.replaceState(null,'',location.pathname)
  if(Array.isArray(h?.positions))return h as Holdings
 }catch{}
 return null
}

const gbp=(x:number)=>'£'+x.toLocaleString('en-GB',{minimumFractionDigits:2,maximumFractionDigits:2})
const yahoo=(s:string)=>s==='VALL'?'VALL.L':s

// Global index in GBP right now (live if available, else last close).
function vtGbp(live:any,today:any){
 const fx=live?.quotes?.['GBPUSD=X']?.price||today?.gbpusd
 const vt=live?.quotes?.VT?.price||today?.closes_usd?.VT
 return fx&&vt?vt/fx:null
}

function value(p:Pos,live:any,today:any){
 const q=live?.quotes?.[yahoo(p.symbol)]
 const fx=live?.quotes?.['GBPUSD=X']?.price||today?.gbpusd
 if(q&&q.price){
  const k=q.currency==='GBP'?1:fx?1/fx:null
  if(k)return {v:p.units*q.price*k,chg:q.prev_close?q.price/q.prev_close-1:null,src:'live'}
 }
 const c=today?.closes_usd?.[p.symbol]
 if(c&&fx)return {v:p.units*c/fx,chg:null,src:'close'}
 // A core fund with no price feed moves with the global index from when its value was entered.
 const now=vtGbp(live,today)
 if(p.role==='core'&&p.manual!=null&&p.ref&&now)return {v:Number(p.manual)*now/p.ref,chg:null,src:'estimated'}
 return {v:Number(p.manual??0),chg:null,src:'manual'}
}

// Stamp the index level on any entered value that doesn't have one yet.
function stamp(h:Holdings,live:any,today:any){
 const now=vtGbp(live,today)
 if(!now||!h.positions.some(p=>p.manual!=null&&!p.ref))return h
 return {...h,positions:h.positions.map(p=>p.manual!=null&&!p.ref?{...p,ref:now}:p)}
}

function Plan({h,live,today,onEdit}:{h:Holdings,live:any,today:any,onEdit:()=>void}){
 if(!h.positions.length)return <section style={{marginTop:18,display:'flex',flexDirection:'column',gap:10}}>
  <h2 style={{margin:0,fontSize:16,fontWeight:700}}>Add your holdings to see your plan.</h2>
  <button onClick={onEdit} style={btn(true)}>Add holdings</button>
 </section>
 const rows=h.positions.map(p=>({p,...value(p,live,today)}))
 const total=rows.reduce((a,r)=>a+r.v,0)||1
 const core=rows.filter(r=>r.p.role==='core').reduce((a,r)=>a+r.v,0)
 const cw=core/total,off=h.coreTarget-cw,ok=Math.abs(off)<=.05
 const action=ok?'Nothing due.':off>0?'Put your next top-ups into your core fund.':'Put your next top-ups into ideas or cash.'
 const over=1-cw>h.sleeveCap
 return <section style={{marginTop:18,display:'flex',flexDirection:'column',gap:8}}>
  <div style={{display:'flex',justifyContent:'space-between',alignItems:'baseline'}}>
   <h2 style={{margin:0,fontSize:16,fontWeight:700}}>{ok?'Your plan is on track.':'Your plan is off target.'}</h2>
   <span style={{fontSize:13,fontWeight:600,color:ok?C.green:C.ink}}>{gbp(total)}</span>
  </div>
  <div style={{position:'relative',height:6,borderRadius:3,background:C.line}}>
   <div style={{width:Math.min(100,Math.round(cw*100))+'%',height:6,borderRadius:3,background:C.green}}/>
   <div style={{position:'absolute',left:Math.round(h.coreTarget*100)+'%',top:-4,width:2,height:14,background:C.ink}}/>
  </div>
  <div style={{fontSize:12.5,color:C.quiet,lineHeight:1.4}}>Core fund is {Math.round(cw*100)}% of your money, target {Math.round(h.coreTarget*100)}%. {action}{over?` New ideas paused: single shares are over ${Math.round(h.sleeveCap*100)}%.`:''}</div>
  <div style={{display:'flex',flexDirection:'column',marginTop:4}}>
   {rows.map(r=><div key={r.p.symbol} style={{display:'flex',justifyContent:'space-between',padding:'7px 0',borderTop:`1px solid ${C.line}`,fontSize:13.5}}>
    <span>{r.p.name}</span>
    <span style={{display:'flex',gap:10}}>
     {r.chg!=null&&<span style={{color:r.chg>=0?C.green:C.rust}}>{r.chg>=0?'+':'−'}{pct(r.chg)}</span>}
     {r.src==='manual'&&<span style={{color:C.quiet}}>as entered</span>}{r.src==='estimated'&&<span style={{color:C.quiet}}>estimated</span>}
     <span style={{fontWeight:600}}>{gbp(r.v)}</span>
    </span>
   </div>)}
  </div>
  <button onClick={onEdit} style={{...btn(false),alignSelf:'flex-start'}}>Edit holdings</button>
 </section>
}

const btn=(primary:boolean)=>({minHeight:44,padding:'0 16px',borderRadius:12,font:'inherit',fontSize:15,fontWeight:600,
 border:primary?'0':`1.5px solid ${C.line}`,background:primary?C.gold:'none',color:primary?C.ground:C.ink})
const field={minHeight:44,fontSize:16,borderRadius:10,border:`1px solid ${C.line}`,background:C.deep,color:C.ink,padding:'0 10px',font:'inherit',width:'100%',boxSizing:'border-box' as const}

function Editor({h,onDone}:{h:Holdings,onDone:(h:Holdings|null)=>void}){
 const [rows,setRows]=useState<Pos[]>(h.positions.length?h.positions:[{symbol:'VALL',name:'Vanguard FTSE Global All Cap',units:0,role:'core'}])
 const set=(i:number,k:keyof Pos,v:any)=>setRows(rows.map((r,n)=>n===i?{...r,[k]:v}:r))
 return <main style={{maxWidth:430,margin:'0 auto',minHeight:'100vh',padding:20,boxSizing:'border-box',background:C.ground,color:C.ink,fontFamily:FONT,display:'flex',flexDirection:'column',gap:14}}>
  <h1 style={{margin:0,fontSize:28,fontWeight:800}}>Your holdings</h1>
  <p style={{margin:0,fontSize:13.5,color:C.quiet,lineHeight:1.4}}>Saved on this phone only. Units are the number of shares your broker shows. "Value" is only used if the app has no price for that share.</p>
  {rows.map((r,i)=><fieldset key={i} style={{border:`1px solid ${C.line}`,borderRadius:14,padding:12,display:'grid',gridTemplateColumns:'1fr 1fr',gap:8,margin:0}}>
   <label style={{fontSize:12,color:C.quiet}}>Ticker<input id={'sym'+i} style={field} value={r.symbol} onChange={e=>set(i,'symbol',e.target.value.toUpperCase().trim())}/></label>
   <label style={{fontSize:12,color:C.quiet}}>Name<input id={'name'+i} style={field} value={r.name} onChange={e=>set(i,'name',e.target.value)}/></label>
   <label style={{fontSize:12,color:C.quiet}}>Units<input id={'units'+i} style={field} inputMode="decimal" value={String(r.units)} onChange={e=>set(i,'units',e.target.value)}/></label>
   <label style={{fontSize:12,color:C.quiet}}>Value £ (fallback)<input id={'man'+i} style={field} inputMode="decimal" value={r.manual==null?'':String(r.manual)} onChange={e=>set(i,'manual',e.target.value===''?undefined:e.target.value)}/></label>
   <label style={{fontSize:12,color:C.quiet,gridColumn:'1 / -1',display:'flex',alignItems:'center',gap:8}}><input id={'core'+i} type="checkbox" checked={r.role==='core'} onChange={e=>set(i,'role',e.target.checked?'core':'idea')} style={{width:22,height:22}}/>This is my core fund</label>
   <button onClick={()=>setRows(rows.filter((_,n)=>n!==i))} style={{...btn(false),gridColumn:'1 / -1'}}>Remove</button>
  </fieldset>)}
  <button onClick={()=>setRows([...rows,{symbol:'',name:'',units:0,role:'idea'}])} style={btn(false)}>Add a holding</button>
  <div style={{display:'flex',gap:10}}>
   <button onClick={()=>onDone({...h,positions:rows.filter(r=>r.symbol).map(r=>{const old=h.positions.find(o=>o.symbol===r.symbol);const m=r.manual==null||r.manual===''?undefined:Number(r.manual)||0;return {...r,units:Number(r.units)||0,manual:m,ref:old&&Number(old.manual)===m?old.ref:undefined}})})} style={{...btn(true),flex:2}}>Save</button>
   <button onClick={()=>onDone(null)} style={{...btn(false),flex:1}}>Cancel</button>
  </div>
 </main>
}

function LiveStrip({live}:{live:any}){
 const q=live?.quotes?.VT
 if(!q?.price||!q.prev_close)return null
 const chg=q.price/q.prev_close-1,t=live.updated?new Date(live.updated).toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/London'}):''
 return <div style={{marginTop:10,display:'flex',alignItems:'center',gap:8,fontSize:12.5,color:C.quiet}}>
  <span aria-hidden="true" style={{width:8,height:8,borderRadius:4,background:chg>=0?C.green:C.rust}}/>
  <span>Global shares {chg>=0?'+':'−'}{pct(chg)} since last close · updated {t}. Today's call is made at the close.</span>
 </div>
}

function App(){
 const [today,setToday]=useState<any>(null),[live,setLive]=useState<any>(null),[err,setErr]=useState(false)
 const [h,setH]=useState<Holdings>(()=>{const x=fromHash();if(x){save(x);return x}return load()})
 const [editing,setEditing]=useState(false)
 useEffect(()=>{
  const get=(f:string)=>fetch(f+'?t='+Date.now(),{cache:'no-store'}).then(r=>r.ok?r.json():null)
  const tick=()=>{get('today.json').then(x=>x?setToday(x):setErr(true)).catch(()=>setErr(true));get('live.json').then(setLive).catch(()=>{})}
  tick()
  const id=setInterval(()=>{if(document.visibilityState==='visible')tick()},120000)
  document.addEventListener('visibilitychange',tick)
  return ()=>{clearInterval(id);document.removeEventListener('visibilitychange',tick)}
 },[])
 useEffect(()=>{if(!today)return;const x=stamp(h,live,today);if(x!==h){save(x);setH(x)}},[today,live,h])
 if(editing)return <Editor h={h} onDone={x=>{if(x){save(x);setH(x)}setEditing(false)}}/>
 if(!today)return <main style={{minHeight:'100vh',background:C.ground,color:C.ink,fontFamily:FONT,padding:24}}>{err?"Today's call isn't ready yet. It appears after the first evening run.":'Loading…'}</main>
 return <BriefView d={today} liveSlot={<LiveStrip live={live}/>} planSlot={<Plan h={h} live={live} today={today} onEdit={()=>setEditing(true)}/>}/>
}

document.body.style.margin='0'
document.body.style.background=C.ground
createRoot(document.getElementById('root')!).render(<App/>)
