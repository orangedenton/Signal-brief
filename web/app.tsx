import {createRoot} from 'react-dom/client'
import {useEffect,useState} from 'react'

// ===== Design tokens (dark fintech style) =====
const C={bg:'#0B0D12',card:'#151922',card2:'#1C2230',line:'#262D3A',ink:'#F4F6FA',sub:'#98A2B3',
 blue:'#3B82F6',green:'#20C77A',red:'#F25563',amber:'#F7B23B',grey:'#8A94A6'}
const HERO:any={green:{bg:'#15803D',label:'Go about your day'},gold:{bg:'#B45309',label:'Worth a look'},
 rust:{bg:'#C2353A',label:'Hold steady'},grey:{bg:'#4B5563',label:"Couldn't check"}}
const STATE:any={calm:{c:C.green,t:'Calm'},watch:{c:C.amber,t:'Watch'},stress:{c:C.red,t:'Warning'}}
const FONT="Inter,system-ui,-apple-system,sans-serif"
const pct=(x:number)=>(Math.abs(x)*100).toFixed(1)+'%'
const sgn=(x:number)=>(x>=0?'+':'−')+pct(x)
const gbp=(x:number)=>'£'+x.toLocaleString('en-GB',{minimumFractionDigits:2,maximumFractionDigits:2})
const dayWord=(d:string)=>new Date(d+'T12:00Z').toLocaleDateString('en-GB',{weekday:'long',timeZone:'UTC'})
const longDate=(d:string)=>new Date(d+'T12:00Z').toLocaleDateString('en-GB',{weekday:'short',day:'numeric',month:'short',timeZone:'UTC'})

// ===== Icons (stroke, 24px grid) =====
const P:any={
 home:['M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z'],
 market:['M22 12h-4l-3 9L9 3l-3 9H2'],
 events:['M3 6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z','M16 2v4M8 2v4M3 10h18'],
 wallet:['M20 7H5a2 2 0 0 1 0-4h13v4','M3 5v14a2 2 0 0 0 2 2h15V7','M16 14h.01'],
 check:['M20 6 9 17l-5-5'],
 shield:['M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z'],
 spark:['M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z'],
 clock:['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z','M12 7v5l3 2'],
 up:['M7 17 17 7','M9 7h8v8'], down:['M7 7l10 10','M17 9v8H9'],
 brief:['M2 9a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z','M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2'],
 bank:['M3 21h18','M5 21V10M9 21V10M15 21V10M19 21V10','M12 3 2 8h20z'],
 rocket:['M12 15l-3-3a22 22 0 0 1 9-9c0 3-1 7-6 12z','M5 15c-1.5 1.3-2 5-2 5s3.7-.5 5-2c.7-.8.7-2.1-.1-2.9a2.1 2.1 0 0 0-2.9-.1z'],
 doc:['M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z','M14 2v6h6'],
 alert:['M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z','M12 9v4M12 17h.01'],
 trend:['M3 17l6-6 4 4 8-8','M14 7h7v7'],
 fear:['M22 12h-4l-3 9L9 3l-3 9H2'],
 credit:['M2 7a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z','M2 10h20'],
 curve:['M19 5 5 19','M6.5 4a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z','M17.5 15a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z'],
 fx:['M17 7c0-4-7-4-7 1v4H7h7','M10 12v3c0 3-2 5-3 6h11'],
 breadth:['M3 3v18h18','M7 16V9M12 16V5M17 16v-6'],
 edit:['M12 20h9','M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z'],
 chev:['M9 18l6-6-6-6'],
 dice:['M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z','M8 8h.01M16 8h.01M12 12h.01M8 16h.01M16 16h.01'],
 flame:['M12 2c1 4 6 6 6 12a6 6 0 0 1-12 0c0-3 2-5 3-6 0 2 1 3 2 3 0-4-1-6 1-9z'],
 pill:['M10.5 20.5a5 5 0 0 1-7-7l10-10a5 5 0 0 1 7 7z','M8.5 8.5l7 7'],
}
function Icon({n,size=20,color='currentColor',sw=2}:{n:string,size?:number,color?:string,sw?:number}){
 return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{(P[n]||[]).map((d:string,i:number)=><path key={i} d={d}/>)}</svg>
}
function Badge({n,color,size=36}:{n:string,color:string,size?:number}){
 return <span style={{width:size,height:size,borderRadius:size/2,background:color+'22',display:'inline-flex',alignItems:'center',justifyContent:'center',flex:'none'}}><Icon n={n} color={color} size={size*.5}/></span>
}

// ===== Holdings: stored on this phone only =====
type Pos={symbol:string,name:string,units:any,role:'core'|'idea',manual?:any,ref?:number}
type Holdings={coreTarget:number,sleeveCap:number,positions:Pos[]}
const KEY='sb.holdings.v1'
const EMPTY:Holdings={coreTarget:.8,sleeveCap:.2,positions:[]}
const load=():Holdings=>{try{return JSON.parse(localStorage.getItem(KEY)||'null')||EMPTY}catch{return EMPTY}}
const save=(h:Holdings)=>{try{localStorage.setItem(KEY,JSON.stringify(h))}catch{}}
function fromHash(){
 const m=location.hash.match(/^#h=([A-Za-z0-9_-]+)$/)
 if(!m)return null
 try{const h=JSON.parse(decodeURIComponent(escape(atob(m[1].replace(/-/g,'+').replace(/_/g,'/')))));history.replaceState(null,'',location.pathname);if(Array.isArray(h?.positions))return h as Holdings}catch{}
 return null
}
const yahoo=(s:string)=>s==='VALL'?'VALL.L':s
function vtGbp(live:any,today:any){const fx=live?.quotes?.['GBPUSD=X']?.price||today?.gbpusd,vt=live?.quotes?.VT?.price||today?.closes_usd?.VT;return fx&&vt?vt/fx:null}
function value(p:Pos,live:any,today:any){
 const q=live?.quotes?.[yahoo(p.symbol)],fx=live?.quotes?.['GBPUSD=X']?.price||today?.gbpusd
 if(q&&q.price){const k=q.currency==='GBP'?1:fx?1/fx:null;if(k)return {v:p.units*q.price*k,chg:q.prev_close?q.price/q.prev_close-1:null,src:'Live'}}
 const c=today?.closes_usd?.[p.symbol]
 if(c&&fx)return {v:p.units*c/fx,chg:null,src:'Last close'}
 const now=vtGbp(live,today)
 if(p.role==='core'&&p.manual!=null&&p.ref&&now)return {v:Number(p.manual)*now/p.ref,chg:null,src:'Estimated'}
 return p.manual!=null?{v:Number(p.manual),chg:null,src:'As entered'}:{v:0,chg:null,src:'Needs a value: tap Edit holdings'}
}
function stamp(h:Holdings,live:any,today:any){const now=vtGbp(live,today);if(!now||!h.positions.some(p=>p.manual!=null&&!p.ref))return h;return {...h,positions:h.positions.map(p=>p.manual!=null&&!p.ref?{...p,ref:now}:p)}}
function portfolio(h:Holdings,live:any,today:any){
 const rows=h.positions.map(p=>({p,...value(p,live,today)}))
 const total=rows.reduce((a,r)=>a+r.v,0)
 const core=rows.filter(r=>r.p.role==='core').reduce((a,r)=>a+r.v,0)
 const cw=total?core/total:0,off=h.coreTarget-cw,ok=Math.abs(off)<=.05
 const day=rows.reduce((a,r)=>a+(r.chg!=null?r.v-r.v/(1+r.chg):0),0)
 return {rows,total,cw,ok,over:total>0&&1-cw>h.sleeveCap,day,
  action:ok?'Nothing due.':off>0?'Put your next top-ups into your core fund.':'Put your next top-ups into ideas or cash.'}
}
function personalise(today:any,h:Holdings){
 const mine=new Map(h.positions.filter(p=>p.role!=='core').map(p=>[p.symbol.toUpperCase(),p.name||p.symbol]))
 const own=(syms:any)=>(syms||[]).some((x:string)=>mine.has(String(x).toUpperCase()))
 const recent=(today?.recent||[]).map((c:any)=>own(c.symbols)?{...c,mine:true,for_you:'You own this. Results can move it a lot. Check the news before deciding anything.'}:c)
 const moves=(today?.happening||[]).map((i:any)=>{const s=i.facts?.sym;return s&&mine.has(String(s).toUpperCase())?{...i,mine:true,for_you:'You own this. Check the news before deciding anything.'}:i})
 const mineItems=[...moves.filter((i:any)=>i.mine),...recent.filter((c:any)=>c.mine)].slice(0,4)
 const worth=recent.filter((c:any)=>!c.mine).slice(0,3)
 const yours=(today?.earnings_calendar||[]).filter(([s]:[string,string])=>mine.has(s.toUpperCase())).map(([s,d]:[string,string])=>({
  kind:'earnings',mine:true,sym:s,date:d,headline:`${mine.get(s.toUpperCase())} reports results ${dayWord(d)}.`,detail:'Results days often bring bigger moves than usual.',
  for_you:'You own this. No action needed; just expect a bigger swing.'}))
 const ahead=[...yours,...(today?.ahead||[]).filter((c:any)=>!(c.kind==='earnings'&&own(c.symbols)&&c.symbols.length===1))]
  .sort((a:any,b:any)=>(a.date||'').localeCompare(b.date||''))
 return {mineItems,worth,ahead}
}

// ===== Building blocks =====
const card={background:C.card,borderRadius:20,padding:16}
function Section({title,children,right}:{title:string,children:any,right?:any}){
 return <section style={{marginTop:22}}>
  <div style={{display:'flex',justifyContent:'space-between',alignItems:'baseline',margin:'0 4px 10px'}}><h2 style={{margin:0,fontSize:17,fontWeight:700}}>{title}</h2>{right}</div>
  {children}
 </section>
}
function ForYou({text}:{text?:string}){
 if(!text)return null
 return <div style={{marginTop:8,padding:'8px 10px',borderRadius:12,background:C.card2,fontSize:13,lineHeight:1.4,color:C.ink}}><span style={{color:C.blue,fontWeight:600}}>For you · </span>{text}</div>
}
let openSheet:(x:any)=>void=()=>{}
function Row({icon,tone,title,detail,forYou,tag,extra,open}:{icon:string,tone:string,title:string,detail?:string,forYou?:string,tag?:string,extra?:any,open?:any}){
 const tap=open?{role:'button',tabIndex:0,onClick:()=>openSheet(open),onKeyDown:(e:any)=>{if(e.key==='Enter')openSheet(open)},'aria-label':`More about: ${title}`}:{}
 return <div className="row" {...tap} style={{display:'flex',gap:12,padding:'12px 0',cursor:open?'pointer':undefined}}>
  <Badge n={icon} color={tone}/>
  <div style={{flex:1,minWidth:0}}>
   <div style={{display:'flex',gap:8,alignItems:'baseline',justifyContent:'space-between'}}>
    <span style={{fontSize:15,fontWeight:600,lineHeight:1.3}}>{title}</span>
    {tag&&<span style={{fontSize:11,fontWeight:700,color:C.blue,background:C.blue+'22',borderRadius:99,padding:'2px 8px',flex:'none'}}>{tag}</span>}
   </div>
   {detail&&<div style={{fontSize:13,color:C.sub,lineHeight:1.4,marginTop:2}}>{detail}</div>}
   {extra}
   <ForYou text={forYou}/>
  </div>
  {open&&<span style={{alignSelf:'center',color:C.sub,flex:'none'}}><Icon n="chev" size={18}/></span>}
 </div>
}
function Spark({values,color,h=56}:{values:number[],color:string,h?:number}){
 if(!values||values.length<2)return null
 const w=320,lo=Math.min(...values),hi=Math.max(...values),y=(v:number)=>4+(hi-v)/((hi-lo)||1)*(h-8)
 const pts=values.map((v,i)=>`${(i/(values.length-1)*w).toFixed(1)},${y(v).toFixed(1)}`).join(' ')
 return <svg width="100%" height={h} viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none" role="img" aria-label="Global shares, last 3 months">
  <polyline fill="none" stroke={color} strokeWidth="2" strokeLinejoin="round" vectorEffect="non-scaling-stroke" points={pts}/>
 </svg>
}
const btn=(primary:boolean)=>({minHeight:48,padding:'0 18px',borderRadius:14,font:'inherit',fontSize:15,fontWeight:600,border:0,
 background:primary?C.blue:C.card2,color:C.ink,display:'inline-flex',alignItems:'center',justifyContent:'center',gap:8})
const kindIcon=(c:any)=>c.kind==='economy'?['bank',C.blue]:c.kind==='ipo'?['rocket',C.amber]:c.kind?.startsWith('earnings')||c.kind==='results'?['brief',C.blue]:['doc',C.sub]

// ===== Tabs =====
function Hero({d}:{d:any}){
 const call=HERO[d.call]?d.call:'grey',k=HERO[call],m=d.market||{}
 const icon={green:'check',gold:'spark',rust:'shield',grey:'clock'}[call] as string
 return <div style={{...card,background:k.bg,padding:20}}>
  <div style={{display:'flex',alignItems:'center',justifyContent:'space-between'}}>
   <span style={{display:'inline-flex',alignItems:'center',gap:10,fontSize:13,fontWeight:600}}>
    <span style={{width:36,height:36,borderRadius:18,background:'#ffffff',display:'inline-flex',alignItems:'center',justifyContent:'center'}}><Icon n={icon} color={k.bg} size={20} sw={2.6}/></span>
    Today's call
   </span>
   <span style={{fontSize:12,opacity:.85}}>{longDate(d.as_of_close)} close</span>
  </div>
  <div style={{fontSize:38,fontWeight:800,letterSpacing:'-0.02em',lineHeight:1.05,marginTop:16}}>{d.headline}</div>
  <div style={{fontSize:14.5,lineHeight:1.45,marginTop:8,opacity:.95}}>{d.summary}</div>
  {call==='rust'&&m.severity_percentile!=null&&<div style={{marginTop:14}}>
   <div style={{height:6,borderRadius:3,background:'#ffffff40'}}><div style={{width:Math.round(m.severity_percentile*100)+'%',height:6,borderRadius:3,background:'#fff'}}/></div>
   <div style={{display:'flex',justifyContent:'space-between',fontSize:11.5,marginTop:5,opacity:.85}}><span>Normal dip</span><span>Rare crash</span></div>
  </div>}
  {(call==='green'||call==='gold')&&<div style={{display:'flex',gap:4,marginTop:14}}>
   {['Sit tight','Worth a look','Strong case'].map((t,i)=><div key={t} style={{flex:1}}>
    <div style={{height:6,borderRadius:3,background:i===(call==='gold'?1:0)?'#fff':'#ffffff40'}}/>
    <div style={{fontSize:11,marginTop:5,opacity:i===(call==='gold'?1:0)?1:.7,textAlign:i===0?'left':i===2?'right':'center'}}>{t}</div></div>)}
  </div>}
 </div>
}

function Hint({children}:{children:any}){return <div style={{fontSize:12.5,color:C.sub,margin:'-4px 4px 10px',lineHeight:1.4}}>{children}</div>}

function TodayTab({d,live,pf,mineItems,worth,ahead,go}:{d:any,live:any,pf:any,mineItems:any[],worth:any[],ahead:any[],go:(t:string)=>void}){
 const q=live?.quotes?.VT,chg=q?.price&&q?.prev_close?q.price/q.prev_close-1:null
 const o=d.call==='gold'&&Array.isArray(d.opportunity?.names)?d.opportunity:null
 const wrap=(d.market_news||[]).filter((n:any)=>safe(n.url))
 return <>
  <Hero d={d}/>
  {d.shift&&<div style={{...card,marginTop:12,border:`1px solid ${C.red}`}}>
   <Row icon="alert" tone={C.red} title={d.shift.headline} detail={d.shift.detail} forYou={d.shift.for_you} open={{explain:'shift',item:d.shift}}/>
  </div>}
  {o&&<div style={{...card,marginTop:12,border:`1px solid ${C.amber}`}}>
   <Row icon="spark" tone={C.amber} title="Experiment picks are in" tag="Paper" detail={o.names.join(', ')}
    forYou="A stock-picking rule we're testing on paper. No real money until it proves itself." open={{explain:'experiment'}}/>
  </div>}
  <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:12,marginTop:12}}>
   <button onClick={()=>go('market')} style={{...card,border:0,color:C.ink,textAlign:'left',font:'inherit',cursor:'pointer'}}>
    <div style={{fontSize:12.5,color:C.sub}}>World shares today</div>
    <div style={{fontSize:22,fontWeight:700,marginTop:4,color:chg==null?C.ink:chg>=0?C.green:C.red}}>{chg==null?'Closed':sgn(chg)}</div>
    <div style={{fontSize:11.5,color:C.sub}}>{chg==null?'Live when markets open':'since yesterday\'s close'}</div>
   </button>
   <button onClick={()=>go('portfolio')} style={{...card,border:0,color:C.ink,textAlign:'left',font:'inherit',cursor:'pointer'}}>
    <div style={{fontSize:12.5,color:C.sub}}>Your money</div>
    <div style={{fontSize:22,fontWeight:700,marginTop:4}}>{pf.total?gbp(pf.total):'—'}</div>
    <div style={{fontSize:11.5,color:pf.day?pf.day>=0?C.green:C.red:C.sub}}>{pf.total?(pf.day?`${pf.day>=0?'+':'−'}${gbp(Math.abs(pf.day))} today`:pf.ok?'Plan on track':'Plan off target'):'Add your holdings'}</div>
   </button>
  </div>
  {wrap.length>0&&<Section title="Why markets moved">
   <Hint>Today's market stories, so the numbers make sense.</Hint>
   <div style={{...card,paddingTop:4,paddingBottom:4}}>
    {wrap.map((n:any,k:number)=><a key={k} className="row" href={n.url} target="_blank" rel="noreferrer" style={{display:'flex',gap:12,padding:'12px 0',color:C.ink,textDecoration:'none'}}>
     <Badge n="doc" color={C.sub}/><div style={{flex:1}}><div style={{fontSize:15,fontWeight:600,lineHeight:1.3}}>{n.headline}</div><div style={{fontSize:12.5,color:C.sub,marginTop:2}}>{n.detail} · Read the article</div></div></a>)}
   </div>
  </Section>}
  {mineItems.length>0&&<Section title="Your shares">
   <Hint>Only shown when something you own has a bigger day than usual or reports results.</Hint>
   <div style={{...card,paddingTop:4,paddingBottom:4}}>
    {mineItems.map((i:any,n:number)=>{const f=i.facts||{},isMove=f.kind==='move',[ic,tone]=isMove?[f.ret>0?'up':'down',f.ret>0?C.green:C.red]:kindIcon(i)
     const why=i.why&&safe(i.why.url)?<a href={i.why.url} target="_blank" rel="noreferrer" onClick={(e:any)=>e.stopPropagation()} style={{display:'block',marginTop:4,fontSize:13,color:C.blue}}>Why: {i.why.title}</a>:null
     return <div key={n} className="rowwrap"><Row icon={ic} tone={tone} title={i.headline} detail={i.detail} forYou={i.for_you} extra={why} open={{sym:f.sym||i.symbols?.[0],item:i,explain:i.kind}}/></div>})}
   </div>
  </Section>}
  {worth.length>0&&<Section title="Worth knowing">
   <Hint>Big company results and economic news from today that can move the whole market.</Hint>
   <div style={{...card,paddingTop:4,paddingBottom:4}}>
    {worth.map((c:any,n:number)=>{const [ic,tone]=kindIcon(c);return <div key={n} className="rowwrap"><Row icon={ic} tone={tone} title={c.headline} detail={c.detail} forYou={c.for_you} open={{sym:c.symbols?.[0],item:c,explain:c.kind}}/></div>})}
   </div>
  </Section>}
  {ahead.length>0&&<Section title="Coming up" right={<button onClick={()=>go('events')} style={{border:0,background:'none',color:C.blue,font:'inherit',fontSize:14,fontWeight:600,minHeight:44}}>All events</button>}>
   <div style={{...card,paddingTop:4,paddingBottom:4}}>
    {ahead.slice(0,2).map((c:any,n:number)=>{const [ic,tone]=kindIcon(c);return <div key={n} className="rowwrap"><Row icon={ic} tone={tone} title={c.headline} forYou={c.for_you} tag={c.mine?'Yours':undefined} open={{sym:c.sym||c.symbols?.[0],item:c,explain:c.kind}}/></div>})}
   </div>
  </Section>}
 </>
}

const GAUGE:any={trend:['Trend','Are prices heading up or down?'],fear:['Fear','How nervous are investors?'],credit:['Borrowing stress','Are lenders getting worried?'],
 curve:['Recession signal','What interest rates say about the economy'],fx:['Pound vs dollar','How currency changes your £ values'],breadth:['Breadth','How many shares are rising?']}
function MarketTab({d}:{d:any}){
 const m=d.market||{},cards=d.radar||[],movers=d.movers||[]
 const [open,setOpen]=useState<string|null>(cards.find((c:any)=>c.state==='stress')?.key||null)
 const line=m.state==='stressed'?(m.return_5d<0?'Falling sharply':'Under stress'):m.state==='calm'?'Calm and rising':m.above_200d?'Rising, normal swings':'Drifting lower'
 const sw=m.swing_percentile==null?'—':m.swing_percentile<.5?'Smaller than usual':m.swing_percentile<.9?'Normal':'Bigger than usual'
 const sp=m.spark_gbp||[],ch3=sp.length>1?sp[sp.length-1]/sp[0]-1:null
 const sel=cards.find((c:any)=>c.key===open)
 const icons:any={trend:'trend',fear:'fear',credit:'credit',curve:'curve',fx:'fx',breadth:'breadth'}
 return <>
  <div style={card}>
   <div style={{fontSize:12.5,color:C.sub}}>World shares (global index fund, in £)</div>
   <div style={{fontSize:24,fontWeight:700,marginTop:2}}>{line}</div>
   <div style={{marginTop:10}}><Spark values={sp} color={d.call==='rust'?C.red:C.green}/></div>
   <div style={{display:'flex',justifyContent:'space-between',fontSize:11.5,color:C.sub}}><span>3 months ago</span><span>{ch3!=null?`${sgn(ch3)} over 3 months`:''}</span><span>Last close</span></div>
   <div style={{display:'grid',gridTemplateColumns:'repeat(3,minmax(0,1fr))',gap:8,marginTop:12}}>
    {[['Last 5 days',m.return_5d==null?'—':sgn(m.return_5d)],['Daily swings',sw],['Shares rising',m.breadth==null?'—':Math.round(m.breadth*100)+'%']].map(([a,b])=>
     <div key={a} style={{background:C.card2,borderRadius:12,padding:'8px 10px'}}><div style={{fontSize:11.5,color:C.sub}}>{a}</div><div style={{fontSize:14.5,fontWeight:700,lineHeight:1.25}}>{b}</div></div>)}
   </div>
  </div>
  {d.shift&&<div style={{...card,marginTop:12,border:`1px solid ${C.red}`}}><Row icon="alert" tone={C.red} title={d.shift.headline} detail={d.shift.detail} forYou={d.shift.for_you} open={{explain:'shift',item:d.shift}}/></div>}
  {cards.length>0&&<Section title="Warning lights" right={<span style={{fontSize:13,color:C.sub}}>{cards.filter((c:any)=>c.state!=='calm').length} of {cards.length} lit</span>}>
   <Hint>Six gauges professionals watch. Green is calm, amber means watch, red is a warning. Tap one to see what it means for you.</Hint>
   <div style={{display:'grid',gridTemplateColumns:'repeat(2,minmax(0,1fr))',gap:10}}>
    {cards.map((c:any)=>{const s=STATE[c.state],g=GAUGE[c.key]||[c.name,''];return <button key={c.key} onClick={()=>setOpen(open===c.key?null:c.key)} aria-pressed={open===c.key}
     style={{...card,padding:12,border:`1.5px solid ${open===c.key?s.c:'transparent'}`,color:C.ink,font:'inherit',textAlign:'left',display:'flex',gap:10,alignItems:'flex-start',cursor:'pointer'}}>
     <Badge n={icons[c.key]||'market'} color={s.c} size={32}/>
     <span style={{display:'flex',flexDirection:'column',gap:2,minWidth:0}}><span style={{fontSize:13.5,fontWeight:700}}>{g[0]}</span><span style={{fontSize:11.5,color:C.sub,lineHeight:1.3}}>{g[1]}</span><span style={{fontSize:11.5,fontWeight:700,color:s.c}}>{s.t}</span></span>
    </button>})}
   </div>
   {sel&&<div style={{...card,marginTop:10}}>
    <div style={{fontSize:12,fontWeight:700,color:STATE[sel.state].c}}>{(GAUGE[sel.key]||[sel.name])[0]} · {STATE[sel.state].t}</div>
    <div style={{fontSize:16,fontWeight:600,marginTop:4,lineHeight:1.3}}>{sel.headline}</div>
    <div style={{fontSize:13,color:C.sub,marginTop:4,lineHeight:1.4}}>{sel.detail}</div>
    <ForYou text={sel.for_you}/>
    {sel.base_rate&&<div style={{fontSize:12,color:C.sub,marginTop:8,lineHeight:1.4}}>History: {sel.base_rate}</div>}
    <button onClick={()=>openSheet({explain:sel.key,item:sel})} style={{...btn(false),marginTop:10,width:'100%'}}>What is this gauge?</button>
   </div>}
  </Section>}
  {movers.length>0&&<Section title="Biggest movers today">
   <Hint>Large US companies that moved most today. Context only: tap one to see what it does and why it moved.</Hint>
   <div style={{...card,paddingTop:4,paddingBottom:4}}>
    {movers.map((i:any,n:number)=>{const f=i.facts||{};return <div key={n} className="rowwrap"><Row icon={f.ret>0?'up':'down'} tone={f.ret>0?C.green:C.red} title={i.headline} detail={(d.profiles||{})[f.sym]?.official_industry||i.detail} open={{sym:f.sym,item:i,explain:'mover'}}/></div>})}
   </div>
  </Section>}
 </>
}

function EventsTab({d,ahead}:{d:any,ahead:any[]}){
 const groups:any={}
 for(const c of ahead){const k=c.date||'Later';(groups[k]=groups[k]||[]).push(c)}
 const recent=d.recent||[]
 return <>
  <div style={{fontSize:13.5,color:C.sub,lineHeight:1.45,margin:'4px 4px 0'}}>Things that could move your money over the next week: results from the biggest companies and from shares you own, key economic news, and big new listings. Tap any item for more.</div>
  {recent.length>0&&<Section title="Just happened"><div style={{...card,paddingTop:4,paddingBottom:4}}>
   {recent.map((c:any,n:number)=>{const [ic,tone]=kindIcon(c);return <Row key={n} icon={ic} tone={tone} title={c.headline} detail={c.detail} forYou={c.for_you} tag={c.mine?'Yours':undefined} open={{sym:c.sym||c.symbols?.[0],item:c,explain:c.kind}}/>})}
  </div></Section>}
  {Object.keys(groups).sort().map(k=><Section key={k} title={k==='Later'?k:dayWord(k)} right={k!=='Later'&&<span style={{fontSize:13,color:C.sub}}>{longDate(k)}</span>}>
   <div style={{...card,paddingTop:4,paddingBottom:4}}>
    {groups[k].map((c:any,n:number)=>{const [ic,tone]=kindIcon(c);return <Row key={n} icon={ic} tone={tone} title={c.headline} detail={c.detail} forYou={c.for_you} tag={c.mine?'Yours':undefined} open={{sym:c.sym||c.symbols?.[0],item:c,explain:c.kind}}/>})}
   </div>
  </Section>)}
  {!recent.length&&!ahead.length&&<div style={{...card,color:C.sub,fontSize:14}}>No big events in the next five days.</div>}
 </>
}

function PortfolioTab({h,pf,d,onEdit}:{h:Holdings,pf:any,d:any,onEdit:()=>void}){
 if(!h.positions.length)return <div style={card}><div style={{fontSize:18,fontWeight:700}}>Add your holdings</div>
  <div style={{fontSize:13.5,color:C.sub,margin:'6px 0 14px'}}>They're saved on this phone only.</div><button onClick={onEdit} style={btn(true)}>Add holdings</button></div>
 const t=d.paper_trial
 return <>
  <div style={card}>
   <div style={{fontSize:12.5,color:C.sub}}>Total value</div>
   <div style={{fontSize:34,fontWeight:800,letterSpacing:'-0.02em',marginTop:2}}>{gbp(pf.total)}</div>
   {pf.day!==0&&<div style={{fontSize:14,fontWeight:600,color:pf.day>=0?C.green:C.red,marginTop:2}}>{pf.day>=0?'+':'−'}{gbp(Math.abs(pf.day))} today</div>}
  </div>
  <Section title={pf.ok?'Plan on track':'Plan off target'}>
   <div style={card}>
    <div style={{display:'flex',height:12,borderRadius:6,overflow:'hidden',background:C.card2,position:'relative'}}>
     <div style={{width:Math.round(pf.cw*100)+'%',background:C.blue}}/><div style={{flex:1,background:C.amber}}/>
     <div style={{position:'absolute',left:`calc(${Math.round(h.coreTarget*100)}% - 1px)`,top:-3,width:2,height:18,background:C.ink}}/>
    </div>
    <div style={{display:'flex',justifyContent:'space-between',fontSize:12.5,marginTop:8}}>
     <span><span style={{color:C.blue}}>●</span> Core fund {Math.round(pf.cw*100)}%</span>
     <span style={{color:C.sub}}>Target {Math.round(h.coreTarget*100)}%</span>
     <span><span style={{color:C.amber}}>●</span> Ideas {Math.round((1-pf.cw)*100)}%</span>
    </div>
    <ForYou text={pf.action+(pf.over?` New ideas paused: single shares are over ${Math.round(h.sleeveCap*100)}%.`:'')}/>
   </div>
  </Section>
  <Section title="Holdings">
   <div style={{...card,paddingTop:4,paddingBottom:4}}>
    {pf.rows.map((r:any)=><div key={r.p.symbol} className="row" role="button" tabIndex={0} onClick={()=>openSheet({sym:r.p.symbol})} style={{display:'flex',alignItems:'center',gap:12,padding:'12px 0',cursor:'pointer'}}>
     <span style={{width:40,height:40,borderRadius:20,background:r.p.role==='core'?C.blue+'33':C.amber+'2a',color:r.p.role==='core'?C.blue:C.amber,display:'inline-flex',alignItems:'center',justifyContent:'center',fontWeight:700,fontSize:13,flex:'none'}}>{(r.p.symbol||'?').slice(0,4)}</span>
     <div style={{flex:1,minWidth:0}}><div style={{fontSize:15,fontWeight:600,whiteSpace:'nowrap',overflow:'hidden',textOverflow:'ellipsis'}}>{r.p.name||r.p.symbol}</div><div style={{fontSize:12,color:C.sub}}>{r.p.role==='core'?'Core fund':'Idea'} · {r.src}</div></div>
     <div style={{textAlign:'right'}}><div style={{fontSize:15,fontWeight:600}}>{gbp(r.v)}</div>{r.chg!=null&&<div style={{fontSize:12.5,fontWeight:600,color:r.chg>=0?C.green:C.red}}>{sgn(r.chg)}</div>}</div>
    </div>)}
   </div>
   <button onClick={onEdit} style={{...btn(false),marginTop:12,width:'100%'}}><Icon n="edit" size={18}/>Edit holdings</button>
  </Section>
  <Section title="The experiment">
   <div style={card}><Row icon="spark" tone={C.amber} title={t?.status==='running'?`Paper result: £${t.value} vs £${t.fund} in your core fund`:'Starts January 2027'}
    detail="A simple stock-picking rule, tested on paper against your core fund." forYou="No real money. It has to beat the fund for 12 quarters before the app treats it as a real idea." open={{explain:'experiment'}}/></div>
  </Section>
 </>
}


// ===== Wild card: fun-money bets, tracked honestly =====
const WKEY='sb.wild.v1'
type Bet={symbol:string,name:string,stake:number,entry:number,date:string,kind:string}
const loadW=()=>{try{return JSON.parse(localStorage.getItem(WKEY)||'null')||{budget:20,stake:10,bets:[]}}catch{return {budget:20,stake:10,bets:[]}}}
const saveW=(w:any)=>{try{localStorage.setItem(WKEY,JSON.stringify(w))}catch{}}
const KIND:any={rocket:['flame','Rocket',C.amber],washout:['down','Bounce bet',C.blue],fda:['pill','FDA decision','#A78BFA'],ipo:['rocket','New listing',C.green]}
function WildTab({d}:{d:any}){
 const [w,setW]=useState<any>(loadW)
 const [confirm,setConfirm]=useState<string|null>(null),[ok,setOk]=useState(false)
 const wild=d.wild||{},ideas=wild.ideas||[],prices=wild.prices||{}
 const month=new Date().toISOString().slice(0,7)
 const used=w.bets.filter((b:Bet)=>b.date.slice(0,7)===month).reduce((a:number,b:Bet)=>a+b.stake,0)
 const left=Math.max(0,w.budget-used)
 const upd=(x:any)=>{setW(x);saveW(x)}
 const place=(i:any)=>{upd({...w,bets:[...w.bets,{symbol:i.symbol,name:i.name,stake:Math.min(w.stake,left),entry:i.price,date:new Date().toISOString().slice(0,10),kind:i.kind}]});setConfirm(null);setOk(false)}
 return <>
  <div style={{...card,background:'linear-gradient(135deg,#2A1F4A,#151922)'}}>
   <div style={{display:'flex',alignItems:'center',gap:10}}><Badge n="dice" color="#A78BFA"/><span style={{fontSize:20,fontWeight:800}}>Wild card</span></div>
   <div style={{fontSize:14,lineHeight:1.45,marginTop:10}}>Small bets with fun money, kept apart from your plan. Expect to lose most of them; one double can pay for several losses.</div>
   <div style={{marginTop:14}}>
    <div style={{display:'flex',justifyContent:'space-between',fontSize:13}}><span>This month</span><span style={{fontWeight:700}}>£{left} of £{w.budget} left</span></div>
    <div style={{height:8,borderRadius:4,background:'#ffffff1f',marginTop:6}}><div style={{width:Math.round(100*left/(w.budget||1))+'%',height:8,borderRadius:4,background:'#A78BFA'}}/></div>
   </div>
  </div>
  <div style={{...card,marginTop:12}}>
   <div style={{fontSize:12.5,color:C.sub}}>Odds so far</div>
   <div style={{fontSize:14.5,lineHeight:1.45,marginTop:4}}>{wild.odds?.text||'Tracking starts with the first evening run.'}</div>
   <div style={{fontSize:12,color:C.sub,lineHeight:1.45,marginTop:8}}>Research: shares with lottery-like jumps have earned about 1% a month less than others on average, because people overpay for the chance of a big win.</div>
  </div>
  <Section title="Tonight's wild cards">
   {!ideas.length&&<div style={{...card,color:C.sub,fontSize:14}}>Nothing unusual enough tonight.</div>}
   {ideas.map((i:any)=>{const [ic,label,col]=KIND[i.kind]||['dice','Idea',C.sub];return <div key={i.symbol} style={{...card,marginBottom:12}}>
    <div style={{display:'flex',alignItems:'center',justifyContent:'space-between'}}>
     <span style={{display:'inline-flex',alignItems:'center',gap:8,fontSize:12,fontWeight:700,color:col}}><Badge n={ic} color={col} size={28}/>{label}</span>
     <span style={{fontSize:12,color:C.sub}}>{i.symbol} · ${i.price?.toFixed(2)}</span>
    </div>
    <div style={{fontSize:16,fontWeight:600,marginTop:10,lineHeight:1.3}}>{i.headline}</div>
    <div style={{fontSize:13,color:C.sub,marginTop:4,lineHeight:1.4}}>{i.detail}</div>
    {i.source&&/^https:\/\/www\.sec\.gov\//.test(i.source)&&<a href={i.source} target="_blank" rel="noreferrer" style={{display:'inline-block',marginTop:6,fontSize:13,color:C.blue}}>Source: company filing</a>}
    <div style={{marginTop:8,padding:'8px 10px',borderRadius:12,background:C.red+'1a',fontSize:13,lineHeight:1.4}}><span style={{color:C.red,fontWeight:600}}>Risk · </span>{i.risk}</div>
    <ForYou text={`If you bet £${Math.min(w.stake,left)||w.stake}, you could lose all of it. The app tracks this idea on paper either way: sell at double, otherwise after 20 trading days.`}/>
    <button onClick={()=>openSheet({sym:i.symbol,item:{headline:i.headline,detail:i.detail,for_you:i.risk},explain:i.kind})} style={{...btn(true),width:'100%',marginTop:10,background:'#7C3AED'}}>The pitch and the evidence</button>
    {confirm===i.symbol?<div style={{marginTop:10}}>
      <label style={{display:'flex',gap:10,alignItems:'center',fontSize:13.5,minHeight:44}}><input type="checkbox" checked={ok} onChange={e=>setOk(e.target.checked)} style={{width:22,height:22,accentColor:'#A78BFA'}}/>I can afford to lose £{Math.min(w.stake,left)}.</label>
      <div style={{display:'flex',gap:8}}><button disabled={!ok} onClick={()=>place(i)} style={{...btn(true),flex:2,background:ok?'#7C3AED':C.card2,opacity:ok?1:.6}}>I placed it in my broker</button><button onClick={()=>{setConfirm(null);setOk(false)}} style={{...btn(false),flex:1}}>Cancel</button></div>
     </div>:<button disabled={left<1} onClick={()=>setConfirm(i.symbol)} style={{...btn(false),width:'100%',marginTop:10,opacity:left<1?.5:1}}>{left<1?'Monthly budget used':'Track my bet'}</button>}
   </div>})}
  </Section>
  {w.bets.length>0&&<Section title="My wild bets">
   <div style={{...card,paddingTop:4,paddingBottom:4}}>
    {w.bets.slice().reverse().map((b:Bet,n:number)=>{const p=prices[b.symbol],r=p?p/b.entry-1:null;return <div key={n} className="row" style={{display:'flex',alignItems:'center',gap:12,padding:'12px 0'}}>
     <div style={{flex:1,minWidth:0}}><div style={{fontSize:15,fontWeight:600}}>{b.name||b.symbol}</div><div style={{fontSize:12,color:C.sub}}>£{b.stake} on {longDate(b.date)}</div></div>
     <div style={{textAlign:'right'}}><div style={{fontSize:15,fontWeight:600}}>{r==null?'—':gbp(b.stake*(1+r))}</div>{r!=null&&<div style={{fontSize:12.5,fontWeight:600,color:r>=0?C.green:C.red}}>{sgn(r)}</div>}</div>
     <button aria-label={`Remove ${b.symbol}`} onClick={()=>upd({...w,bets:w.bets.filter((_:any,k:number)=>k!==w.bets.length-1-n)})} style={{border:0,background:'none',color:C.sub,minWidth:44,minHeight:44,fontSize:20}}>×</button>
    </div>})}
   </div>
  </Section>}
  {(wild.track||[]).length>0&&<Section title="Paper record">
   <div style={{...card,paddingTop:4,paddingBottom:4}}>
    {wild.track.slice().reverse().slice(0,10).map((t:any,n:number)=>{const r=t.closed?t.result:t.last/t.entry-1;return <div key={n} className="row" style={{display:'flex',justifyContent:'space-between',padding:'10px 0',fontSize:13.5}}>
     <span>{t.symbol} <span style={{color:C.sub}}>· {(KIND[t.kind]||[])[1]||t.kind} · {longDate(t.opened)}</span></span>
     <span style={{fontWeight:600,color:r>=0?C.green:C.red}}>{t.how==='doubled'?'Doubled':sgn(r)}{t.closed?'':' (open)'}</span>
    </div>})}
   </div>
  </Section>}
 </>
}


// ===== Tap for more: a sheet for any company or any idea =====
const EXPLAIN:any={
 trend:['Trend','Whether global shares are above their average price of the last 200 trading days. Professionals use it to tell an uptrend from a downtrend.','Below the line, falls tend to last longer, but most dips recover. It is a reason for caution, not for selling.'],
 fear:['Fear (VIX)','The VIX measures how big the swings in US shares are expected to be over the next month. Above 30 means investors are frightened.','Fear spikes have usually been followed by better-than-normal returns over the next year, because people sell at low prices.'],
 credit:['Credit stress','The extra interest that riskier companies pay to borrow, compared with the US government. When lenders get nervous, it rises.','A fast rise can signal trouble in the economy. Over the next year, returns afterwards were usually fine.'],
 curve:['Yield curve','The gap between 10-year and 2-year US government interest rates. When short rates are higher, the curve is "inverted".','Inversions came before most US recessions, but often a year or more early. Poor for timing.'],
 fx:['The pound','How many dollars one pound buys. Most of your shares are priced in dollars.','When the pound rises, your US shares are worth fewer pounds, even if they didn\'t move in dollars.'],
 breadth:['Breadth','How many of the 500 large US companies are above their own 50-day average.','Narrow markets rely on a few winners. Broad sell-offs hit almost everything.'],
 shift:['Market shift','Several warning gauges turned at once: trend, fear, credit stress or breadth.','In the past these moments rewarded people who kept investing, though some got worse first.'],
 economy:['Economic release','Official figures such as inflation, jobs and interest-rate decisions.','A surprise against what economists expected is what moves markets.'],
 earnings:['Company results','Every three months, listed companies report sales and profit against what analysts expected.','Shares often move much more than usual on results day.'],
 earnings_out:['Company results','Every three months, listed companies report sales and profit against what analysts expected.','Shares often move much more than usual on results day.'],
 ipo:['New listing','A company selling shares on the stock market for the first time.','Prices swing hard for months, and many end their first year below the offer price.'],
 rocket:['Rocket','A small company whose shares jumped 20% or more in a day on heavy trading.','On average, shares like this do worse afterwards. Sometimes a run continues, especially when short sellers are forced to buy back.'],
 washout:['Bounce bet','A small company whose shares fell 30% or more in a day.','Some recover part of the fall within weeks; many keep falling.'],
 mover:['Biggest movers','The large US companies whose shares moved most today, up or down.','You don\'t need to act on these. They help you understand the day, and sometimes a mover becomes an idea worth reading about.'],
 experiment:['The experiment','A simple stock-picking rule (buy the 10 large companies whose shares rose most over the past year, every three months) that the app tests on paper against your core fund.','No real money is involved. After 12 quarters, if it has clearly beaten the fund after costs, it can be shown as a stronger idea. If not, it gets dropped.'],
 news:['Market story','A news article explaining why shares moved today.','Background only. Your plan doesn\'t change.'],
 fda:['FDA decision','The date by which the US drug regulator must approve or reject a medicine (the "PDUFA date").','Small drug companies can double or halve on the decision. Shares often rise before the date and fall after it.'],
}
const money=(x:number)=>x>=1e9?`$${(x/1e9).toFixed(1)}bn`:x>=1e6?`$${(x/1e6).toFixed(0)}m`:`$${Math.round(x)}`
const safe=(u:any)=>typeof u==='string'&&/^https:\/\//.test(u)
function Sheet({x,d,onClose}:{x:any,d:any,onClose:()=>void}){
 const p=x.sym?(d.profiles||{})[x.sym]:null,it=x.item,ex=EXPLAIN[x.explain]
 const head=(t:string)=><div style={{fontSize:13,fontWeight:700,color:C.sub,margin:'18px 4px 8px'}}>{t}</div>
 const f=p?.financials||{},a=p?.analysts,price=p?.price
 const stats:any[]=[]
 if(p?.cap)stats.push(['Company size',money(p.cap)])
 if(price)stats.push(['Price',`$${Number(price).toFixed(2)}`])
 if(a&&price)stats.push(['Analysts\' target',`$${a.target.toFixed(2)} (${sgn(a.target/price-1)})`])
 if(f.revenue)stats.push(['Yearly sales',money(f.revenue)+(f.revenue_growth!=null?` (${sgn(f.revenue_growth)})`:'')])
 if(f.net_income!=null)stats.push([f.net_income>=0?'Profit':'Loss',money(Math.abs(f.net_income))])
 if(f.runway_years!=null)stats.push(['Cash lasts',`~${f.runway_years} years`])
 return <div role="dialog" aria-modal="true" style={{position:'fixed',inset:0,background:C.bg,zIndex:50,overflowY:'auto',WebkitOverflowScrolling:'touch'}}>
  <div style={{maxWidth:480,margin:'0 auto',padding:'calc(12px + env(safe-area-inset-top)) 16px calc(110px + env(safe-area-inset-bottom))',color:C.ink,fontFamily:FONT}}>
   <div style={{padding:'6px 0',display:'flex',alignItems:'center',justifyContent:'space-between'}}>
    <button onClick={onClose} style={{...btn(false),minHeight:44,padding:'0 16px'}}><span style={{display:'inline-flex',transform:'rotate(180deg)'}}><Icon n="chev" size={18} sw={2.4}/></span>Back</button>
    {p&&<span style={{fontSize:12,color:C.sub}}>{[x.sym,p.sector].filter(Boolean).join(' · ')}</span>}
   </div>
   <h1 style={{fontSize:24,fontWeight:800,margin:'12px 4px 4px',lineHeight:1.2}}>{p?.name||it?.headline||ex?.[0]||x.sym}</h1>
   {it&&<div style={{...card,marginTop:12}}>
    <div style={{fontSize:12.5,color:C.sub}}>Why it's here</div>
    <div style={{fontSize:15.5,fontWeight:600,marginTop:4,lineHeight:1.35}}>{it.headline}</div>
    {it.detail&&<div style={{fontSize:13.5,color:C.sub,marginTop:4,lineHeight:1.45}}>{it.detail}</div>}
    <ForYou text={it.for_you}/>
   </div>}
   {(p?.about||p?.official_industry||p?.ai?.what)&&<>{head('What it does')}<div style={{...card,fontSize:14.5,lineHeight:1.5}}>
    {p.ai?.what&&<div style={{fontSize:15.5,fontWeight:600,marginBottom:8}}>{p.ai.what}</div>}
    {p.official_industry&&<div style={{fontSize:12.5,color:C.sub,marginBottom:6}}>Official industry: {p.official_industry}</div>}
    <div style={{color:p.ai?.what?C.sub:C.ink,fontSize:p.ai?.what?13.5:14.5}}>{p.about}</div></div></>}
   {stats.length>0&&<>{head('The numbers')}<div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:10}}>
    {stats.map(([k,v])=><div key={k} style={{...card,padding:12}}><div style={{fontSize:11.5,color:C.sub}}>{k}</div><div style={{fontSize:16,fontWeight:700,marginTop:2}}>{v}</div></div>)}
   </div>
   {p.high52&&p.low52&&price&&<div style={{...card,marginTop:10,padding:12}}>
    <div style={{fontSize:11.5,color:C.sub}}>52-week range</div>
    <div style={{position:'relative',height:6,borderRadius:3,background:C.card2,margin:'10px 0 6px'}}><div style={{position:'absolute',left:`calc(${Math.max(0,Math.min(100,(price-p.low52)/((p.high52-p.low52)||1)*100))}% - 6px)`,top:-3,width:12,height:12,borderRadius:6,background:C.blue}}/></div>
    <div style={{display:'flex',justifyContent:'space-between',fontSize:12,color:C.sub}}><span>${p.low52}</span><span>${p.high52}</span></div>
   </div>}</>}
   {p?.ai&&<>{head('The pitch')}<div style={card}>
    <span style={{fontSize:12,fontWeight:700,color:p.ai.verdict==='Avoid'?C.red:p.ai.verdict==='Pure gamble'?C.amber:C.green,background:'#ffffff10',borderRadius:99,padding:'3px 10px'}}>{p.ai.verdict}</span>
    {p.ai.pitch&&<p style={{fontSize:14.5,lineHeight:1.5,margin:'10px 0 0'}}>{p.ai.pitch}</p>}
    {p.ai.upside&&<p style={{fontSize:14,lineHeight:1.5,margin:'8px 0 0'}}><b>Upside: </b>{p.ai.upside}</p>}
    {(p.ai.risks||[]).length>0&&<div style={{marginTop:8}}><b style={{fontSize:14}}>Risks</b><ul style={{margin:'4px 0 0',paddingLeft:18,fontSize:14,lineHeight:1.5}}>{p.ai.risks.map((r:string,k:number)=><li key={k}>{r}</li>)}</ul></div>}
    {p.ai.evidence&&<p style={{fontSize:14,lineHeight:1.5,margin:'8px 0 0'}}><b>Evidence: </b>{p.ai.evidence}</p>}
    <div style={{marginTop:8,display:'flex',flexDirection:'column',gap:4}}>{(p.ai.sources||[]).filter(safe).map((u:string)=><a key={u} href={u} target="_blank" rel="noreferrer" style={{fontSize:12.5,color:C.blue,overflowWrap:'anywhere'}}>{u.replace(/^https:\/\/(www\.)?/,'').slice(0,60)}</a>)}</div>
    <div style={{fontSize:11.5,color:C.sub,marginTop:8,lineHeight:1.4}}>{p.ai.by}{p.ai.confidence?` Confidence: ${p.ai.confidence}.`:''}</div>
   </div></>}
   {p?.case&&(p.case.for.length>0||p.case.against.length>0)&&<>{head('The case for and against (from the numbers)')}<div style={card}>
    {p.case.for.map((t:string,k:number)=><div key={'f'+k} style={{display:'flex',gap:8,fontSize:14,lineHeight:1.45,marginTop:k?8:0}}><span style={{color:C.green}}><Icon n="up" size={16}/></span>{t}</div>)}
    {p.case.against.map((t:string,k:number)=><div key={'a'+k} style={{display:'flex',gap:8,fontSize:14,lineHeight:1.45,marginTop:8}}><span style={{color:C.red}}><Icon n="down" size={16}/></span>{t}</div>)}
   </div></>}
   {p?.trial?.quotes?.length>0&&<>{head('What the company says about its trials')}<div style={card}>
    {p.trial.quotes.map((q:string,k:number)=><blockquote key={k} style={{margin:k?'10px 0 0':0,paddingLeft:10,borderLeft:`3px solid ${C.line}`,fontSize:13.5,lineHeight:1.5,color:C.ink}}>{q}</blockquote>)}
    {safe(p.trial.source)&&<a href={p.trial.source} target="_blank" rel="noreferrer" style={{display:'inline-block',marginTop:8,fontSize:13,color:C.blue}}>Source: the company's SEC filing</a>}
    <div style={{fontSize:12,color:C.sub,marginTop:6}}>Companies describe their own results in the best light. Independent reviews may differ.</div>
   </div></>}
   {p&&!p.ai&&x.explain&&['rocket','washout','fda','ipo'].includes(x.explain)&&<div style={{...card,marginTop:12,fontSize:13,color:C.sub,lineHeight:1.45}}>No written pitch yet: the AI write-up isn't switched on. The case for and against below comes straight from the numbers.</div>}
   {ex&&<>{head(`About: ${ex[0].toLowerCase()}`)}<div style={card}>
    <div style={{fontSize:14.5,lineHeight:1.5}}>{ex[1]}</div>
    <div style={{fontSize:14,lineHeight:1.5,color:C.sub,marginTop:8}}>{ex[2]}</div>
    {it?.base_rate&&<div style={{fontSize:12.5,color:C.sub,marginTop:8,lineHeight:1.45}}>History: {it.base_rate}</div>}
   </div></>}
   {(p?.news||[]).length>0&&<>{head('Latest news')}<div style={{...card,paddingTop:4,paddingBottom:4}}>
    {p.news.filter((n:any)=>safe(n.url)).map((n:any,k:number)=><a key={k} className="row" href={n.url} target="_blank" rel="noreferrer" style={{display:'block',padding:'10px 0',color:C.ink,textDecoration:'none'}}>
     <div style={{fontSize:14,fontWeight:600,lineHeight:1.35}}>{n.title}</div><div style={{fontSize:12,color:C.sub,marginTop:2}}>{[n.publisher,n.date].filter(Boolean).join(' · ')}</div></a>)}
   </div></>}
   {p&&safe(p.website)&&<a href={p.website} target="_blank" rel="noreferrer" style={{display:'inline-block',margin:'14px 4px',fontSize:13,color:C.blue}}>Company website</a>}
   {x.sym&&!p&&<div style={{...card,marginTop:12,fontSize:13.5,color:C.sub}}>No fact sheet for {x.sym} tonight. It appears after the next evening run.</div>}
  </div>
  <button onClick={onClose} aria-label="Close and go back" style={{position:'fixed',left:'50%',transform:'translateX(-50%)',bottom:'calc(20px + env(safe-area-inset-bottom))',zIndex:51,
   minHeight:52,padding:'0 28px',borderRadius:26,border:0,background:C.blue,color:'#fff',font:'inherit',fontSize:16,fontWeight:700,boxShadow:'0 6px 20px rgba(0,0,0,.45)'}}>Close</button>
 </div>
}

// ===== Holdings editor =====
const field={minHeight:48,fontSize:16,borderRadius:12,border:`1px solid ${C.line}`,background:C.card2,color:C.ink,padding:'0 12px',font:'inherit',width:'100%',boxSizing:'border-box' as const,marginTop:4}
function Editor({h,onDone}:{h:Holdings,onDone:(h:Holdings|null)=>void}){
 const [rows,setRows]=useState<Pos[]>(h.positions.length?h.positions:[{symbol:'VALL',name:'Vanguard FTSE Global All Cap',units:0,role:'core'}])
 const set=(i:number,k:keyof Pos,v:any)=>setRows(rows.map((r,n)=>n===i?{...r,[k]:v}:r))
 return <main style={{maxWidth:480,margin:'0 auto',minHeight:'100vh',padding:'20px 16px 40px',boxSizing:'border-box',background:C.bg,color:C.ink,fontFamily:FONT}}>
  <h1 style={{margin:0,fontSize:26,fontWeight:800}}>Your holdings</h1>
  <p style={{fontSize:13.5,color:C.sub,lineHeight:1.45}}>Saved on this phone only. Units are the number of shares your broker shows. Value is only used when the app has no price.</p>
  {rows.map((r,i)=><div key={i} style={{...card,marginTop:12,display:'grid',gridTemplateColumns:'1fr 1fr',gap:10}}>
   <label style={{fontSize:12,color:C.sub}}>Ticker<input id={'sym'+i} style={field} value={r.symbol} onChange={e=>set(i,'symbol',e.target.value.toUpperCase().trim())}/></label>
   <label style={{fontSize:12,color:C.sub}}>Name<input id={'name'+i} style={field} value={r.name} onChange={e=>set(i,'name',e.target.value)}/></label>
   <label style={{fontSize:12,color:C.sub}}>Units<input id={'units'+i} style={field} inputMode="decimal" value={String(r.units)} onChange={e=>set(i,'units',e.target.value)}/></label>
   <label style={{fontSize:12,color:C.sub}}>Value £ (fallback)<input id={'man'+i} style={field} inputMode="decimal" value={r.manual==null?'':String(r.manual)} onChange={e=>set(i,'manual',e.target.value===''?undefined:e.target.value)}/></label>
   <label style={{fontSize:13,gridColumn:'1 / -1',display:'flex',alignItems:'center',gap:10,minHeight:44}}><input id={'core'+i} type="checkbox" checked={r.role==='core'} onChange={e=>set(i,'role',e.target.checked?'core':'idea')} style={{width:22,height:22,accentColor:C.blue}}/>This is my core fund</label>
   <button onClick={()=>setRows(rows.filter((_,n)=>n!==i))} style={{...btn(false),gridColumn:'1 / -1',color:C.red}}>Remove</button>
  </div>)}
  <button onClick={()=>setRows([...rows,{symbol:'',name:'',units:0,role:'idea'}])} style={{...btn(false),width:'100%',marginTop:12}}>Add a holding</button>
  <div style={{display:'flex',gap:10,marginTop:16}}>
   <button onClick={()=>onDone({...h,positions:rows.filter(r=>r.symbol).map(r=>{const old=h.positions.find(o=>o.symbol===r.symbol);const m=r.manual==null||r.manual===''?undefined:Number(r.manual)||0;return {...r,units:Number(r.units)||0,manual:m,ref:old&&Number(old.manual)===m?old.ref:undefined}})})} style={{...btn(true),flex:2}}>Save</button>
   <button onClick={()=>onDone(null)} style={{...btn(false),flex:1}}>Cancel</button>
  </div>
 </main>
}

// ===== App shell with bottom tabs =====
const TABS=[['today','Today','home'],['market','Market','market'],['events','Events','events'],['wild','Wild card','dice'],['portfolio','Portfolio','wallet']]
function App(){
 const [today,setToday]=useState<any>(null),[live,setLive]=useState<any>(null),[err,setErr]=useState(false)
 const [h,setH]=useState<Holdings>(()=>{const x=fromHash();if(x){save(x);return x}return load()})
 const [editing,setEditing]=useState(false)
 const [sheet,setSheet]=useState<any>(null)
 openSheet=(x:any)=>{try{history.pushState({sheet:1},'')}catch{};setSheet(x);window.scrollTo(0,0)}
 const closeSheet=()=>{if(history.state&&history.state.sheet){history.back()}else setSheet(null)}
 useEffect(()=>{const f=()=>setSheet(null);window.addEventListener('popstate',f);return ()=>window.removeEventListener('popstate',f)},[])
 const [tab,setTab]=useState<string>(()=>{const t=location.hash.slice(1);return TABS.some(x=>x[0]===t)?t:'today'})
 const go=(t:string)=>{setTab(t);try{history.replaceState(null,'','#'+t)}catch{};window.scrollTo(0,0)}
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
 if(sheet&&today)return <Sheet x={sheet} d={today} onClose={closeSheet}/>
 const shell={maxWidth:480,margin:'0 auto',minHeight:'100vh',boxSizing:'border-box' as const,padding:'12px 16px calc(96px + env(safe-area-inset-bottom))',background:C.bg,color:C.ink,fontFamily:FONT}
 if(!today)return <main style={shell}><div style={{...card,marginTop:20,color:C.sub}}>{err?"Today's call isn't ready yet. It appears after the evening run.":'Loading…'}</div></main>
 const pf=portfolio(h,live,today),p=personalise(today,h)
 const age=(Date.now()-Date.parse(today.as_of_close+'T21:00:00Z'))/864e5
 const stale=age>(new Date().getUTCDay()===1?3.6:1.6)
 const t=live?.updated?new Date(live.updated).toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/London'}):null
 return <main style={shell}>
  <header style={{display:'flex',alignItems:'center',justifyContent:'space-between',minHeight:44}}>
   <span style={{display:'inline-flex',alignItems:'center',gap:8,fontWeight:800,fontSize:18}}><span style={{width:28,height:28,borderRadius:8,background:C.blue,display:'inline-flex',alignItems:'center',justifyContent:'center'}}><Icon n="spark" size={16} color="#fff" sw={2.4}/></span>Signal Brief</span>
   {t&&<span style={{fontSize:12,color:C.sub,display:'inline-flex',alignItems:'center',gap:6}}><span style={{width:7,height:7,borderRadius:4,background:C.green}}/>Prices updated {t}</span>}
  </header>
  {stale&&<div role="status" style={{...card,marginTop:8,padding:12,fontSize:13,color:C.amber}}>Latest update is from {longDate(today.as_of_close)}. Prices may be out of date.</div>}
  <div style={{marginTop:10}}>
   {tab==='today'&&<TodayTab d={today} live={live} pf={pf} mineItems={p.mineItems} worth={p.worth} ahead={p.ahead} go={go}/>}
   {tab==='market'&&<MarketTab d={today}/>}
   {tab==='events'&&<EventsTab d={today} ahead={p.ahead}/>}
   {tab==='wild'&&<WildTab d={today}/>}
   {tab==='portfolio'&&<PortfolioTab h={h} pf={pf} d={today} onEdit={()=>setEditing(true)}/>}
  </div>
  <p style={{fontSize:11.5,color:C.sub,lineHeight:1.45,margin:'24px 4px 0'}}>Information, not personal advice. Past results don't predict future returns. Prices are delayed.</p>
  <nav style={{position:'fixed',left:0,right:0,bottom:0,background:'rgba(11,13,18,.94)',backdropFilter:'blur(12px)',WebkitBackdropFilter:'blur(12px)',borderTop:`1px solid ${C.line}`,paddingBottom:'env(safe-area-inset-bottom)'}}>
   <div style={{maxWidth:480,margin:'0 auto',display:'grid',gridTemplateColumns:'repeat(5,1fr)'}}>
    {TABS.map(([k,label,ic])=><button key={k} onClick={()=>go(k)} aria-current={tab===k?'page':undefined}
     style={{minHeight:60,border:0,background:'none',color:tab===k?(k==='wild'?'#A78BFA':C.blue):C.sub,font:'inherit',fontSize:11,fontWeight:600,display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',gap:4,cursor:'pointer'}}>
     <Icon n={ic} size={22}/>{label}</button>)}
   </div>
  </nav>
 </main>
}

document.body.style.margin='0'
document.body.style.background=C.bg
createRoot(document.getElementById('root')!).render(<App/>)
