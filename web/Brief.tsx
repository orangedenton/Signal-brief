// @ts-nocheck
// Signal Brief daily screen. Renders the payload written by engine/nightly.py
// (GET /api/today). Every block is either the call or the reason for it.
import {useEffect,useState} from 'react'

export const C={ground:'#2B1D1A',deep:'#231816',line:'#4A3530',ink:'#F2E6D3',quiet:'#BFA98F',soft:'#E8D9C3',
 green:'#8FA67A',gold:'#D9A441',rust:'#E07A52',grey:'#9A8E84'}
const CARD={green:{bg:C.green,sub:'#263020',track:'#B3C4A1'},gold:{bg:C.gold,sub:'#4A3218',track:'#B98A33'},
 rust:{bg:C.rust,sub:'#3A1A0E',track:'#C9643F'},grey:{bg:'#B8ADA3',sub:'#3B3430',track:'#D2C9C1'}}
export const FONT="'Bricolage Grotesque',system-ui,sans-serif"
export const pct=x=>(Math.abs(x)*100).toFixed(1)+'%'
const longDate=d=>new Date(d+'T12:00Z').toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long',timeZone:'UTC'})
const shortDate=d=>new Date(d+'T12:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',timeZone:'UTC'})

function StateIcon({call}){
 const fg=CARD[call].bg
 return <svg width="44" height="44" viewBox="0 0 44 44" fill="none" role="img" aria-label={{green:'All calm',gold:'Opportunity',rust:'Market under stress',grey:'Not checked'}[call]}>
  <circle cx="22" cy="22" r="20" fill={C.ground}/>
  {call==='green'&&<path d="M13 22.5l6 6 12-13" stroke={fg} strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round"/>}
  {call==='gold'&&<path d="M22 9c1.2 7.2 5.8 11.8 13 13-7.2 1.2-11.8 5.8-13 13-1.2-7.2-5.8-11.8-13-13 7.2-1.2 11.8-5.8 13-13z" fill={fg}/>}
  {call==='rust'&&<><path d="M22 11l9 3.5v7c0 5.5-3.8 9.8-9 11.5-5.2-1.7-9-6-9-11.5v-7L22 11z" stroke={fg} strokeWidth="2.6" strokeLinejoin="round"/><path d="M22 17v6.5" stroke={fg} strokeWidth="2.6" strokeLinecap="round"/><circle cx="22" cy="27.5" r="1.6" fill={fg}/></>}
  {call==='grey'&&<><circle cx="22" cy="22" r="8" stroke={fg} strokeWidth="2.6"/><path d="M22 18v4.5l3 2" stroke={fg} strokeWidth="2.6" strokeLinecap="round"/></>}
 </svg>
}

function Scale({call,severity}){
 const k=CARD[call]
 if(call==='rust')return <div style={{display:'flex',flexDirection:'column',gap:6}}>
  <div style={{height:8,borderRadius:4,background:k.track}}><div style={{width:Math.round((severity??.5)*100)+'%',height:8,borderRadius:4,background:C.ground}}/></div>
  <div style={{display:'flex',justifyContent:'space-between',fontSize:11,fontWeight:600,color:k.sub}}><span>Normal dip</span><span>Rare crash</span></div>
 </div>
 if(call==='grey')return null
 const on=call==='gold'?1:0
 return <div style={{display:'flex',flexDirection:'column',gap:6}}>
  <div style={{display:'flex',gap:4}}>{[0,1,2].map(i=><div key={i} style={{flex:1,height:8,borderRadius:4,background:i===on?C.ground:k.track}}/>)}</div>
  <div style={{display:'flex',fontSize:11,fontWeight:600,color:k.sub}}><span style={{flex:1}}>Sit tight</span><span style={{flex:1,textAlign:'center'}}>Worth a look</span><span style={{flex:1,textAlign:'right'}}>Strong case</span></div>
 </div>
}

function Spark({values,color}){
 if(!values||values.length<2)return null
 const w=350,h=56,lo=Math.min(...values),hi=Math.max(...values),y=v=>4+(hi-v)/((hi-lo)||1)*48
 const pts=values.map((v,i)=>`${(i/(values.length-1)*342).toFixed(1)},${y(v).toFixed(1)}`).join(' ')
 return <svg width="100%" height={h} viewBox={`0 0 ${w} ${h}`} role="img" aria-label="Global shares over the last 3 months">
  <line x1="0" y1={y(values[0])} x2={w} y2={y(values[0])} stroke={C.line} strokeDasharray="3 4"/>
  <polyline fill="none" stroke={color} strokeWidth="2.2" strokeLinejoin="round" strokeLinecap="round" points={pts}/>
  <circle cx="342" cy={y(values.at(-1))} r="4" fill={color}/>
 </svg>
}

function marketLine(m){
 if(m.state==='stressed')return m.return_5d<0?'The market is falling sharply.':'The market is under stress.'
 if(m.state==='calm')return 'The market is calm and rising.'
 return m.above_200d?'The market is rising, with normal swings.':'The market is drifting lower.'
}
const swing=p=>p==null?['Swings','not enough history']:p<.5?['Small swings','quieter than usual']:p<.9?['Normal swings','a typical stretch']:['Big swings','busier than usual']

export function RowIcon({item}){
 const f=item.facts||{},up=f.ret>0,col=f.kind==='market'||(f.kind==='move'&&!up)?C.rust:f.kind==='move'?C.green:C.quiet
 return <svg width="26" height="26" viewBox="0 0 26 26" fill="none" aria-hidden="true"><circle cx="13" cy="13" r="12" stroke={col} strokeWidth="1.5"/>
  {f.kind==='results'?<><path d="M9 7h6l3 3v9H9z" stroke={col} strokeWidth="1.5" strokeLinejoin="round"/><path d="M11 13h5M11 16h5" stroke={col} strokeWidth="1.5" strokeLinecap="round"/></>
  :up?<path d="M13 18V8M9 12l4-4 4 4" stroke={col} strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
  :<path d="M13 8v10M9 14l4 4 4-4" stroke={col} strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>}
 </svg>
}

export function BriefView({d,liveSlot=null,planSlot=null,radarSlot=null,aheadSlot=null,shiftSlot=null,itemsOverride=null}){
 const call=CARD[d?.call]?d.call:'grey'
 const k=CARD[call],m=d?.market||{},o=call==='gold'&&Array.isArray(d?.opportunity?.names)?d.opportunity:null,[s1,s2]=swing(m.swing_percentile)
 const items=itemsOverride||(Array.isArray(d?.happening)?d.happening:[])
 const wrap={maxWidth:430,margin:'0 auto',minHeight:'100vh',boxSizing:'border-box',padding:'20px 20px 28px',background:C.ground,color:C.ink,fontFamily:FONT,display:'flex',flexDirection:'column'}
 const h2={margin:0,fontSize:16,fontWeight:700}
 return <main style={wrap}>
  <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',minHeight:32}}>
   <div style={{fontSize:15,fontWeight:600}}>{d?.as_of_close?longDate(d.as_of_close):'Today'}</div>
   <div style={{fontSize:12,fontWeight:600,color:C.quiet,border:`1px solid ${C.line}`,padding:'4px 10px',borderRadius:99}}>{d?.as_of_close?shortDate(d.as_of_close)+' close':'No close'}</div>
  </div>

  {liveSlot}
  <section style={{marginTop:14,background:k.bg,color:C.ground,borderRadius:22,padding:20,display:'flex',flexDirection:'column',gap:10}}>
   <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',fontSize:13,fontWeight:600,color:k.sub}}><StateIcon call={call}/><span>Today's call</span></div>
   <h1 style={{margin:0,fontSize:46,lineHeight:.95,fontWeight:800,letterSpacing:'-0.02em'}}>{d.headline}</h1>
   <p style={{margin:0,fontSize:14,lineHeight:1.4,color:k.sub,fontWeight:500}}>{d.summary}</p>
   <Scale call={call} severity={m.severity_percentile}/>
  </section>

  {shiftSlot}
  {o&&<section style={{marginTop:14,border:`1.5px solid ${C.gold}`,borderRadius:18,padding:16,display:'flex',flexDirection:'column',gap:10}}>
   <div style={{display:'flex',justifyContent:'space-between',alignItems:'flex-start',gap:10}}>
    <div><div style={{fontSize:20,fontWeight:800}}>Quarterly momentum picks</div><div style={{fontSize:13,color:C.quiet}}>{o.names.length} shares with the strongest past year</div></div>
    <span style={{fontSize:12,fontWeight:600,color:C.gold,border:`1px solid ${C.gold}`,borderRadius:99,padding:'4px 10px',whiteSpace:'nowrap'}}>Paper trial</span>
   </div>
   <div style={{fontSize:13.5,lineHeight:1.5,color:C.soft}}>{o.names.join(', ')}</div>
   <p style={{margin:0,fontSize:13.5,lineHeight:1.4,color:C.soft}}>This rule hasn't beaten the fund in a forward test yet. The app follows it on paper for 12 quarters before it can be called a strong case.</p>
   {o.sleeve_over_cap&&<p style={{margin:0,fontSize:13,color:C.quiet}}>Your ideas are already over 20% of your money, so this stays paper only.</p>}
  </section>}

  {call!=='grey'&&<section style={{marginTop:22,display:'flex',flexDirection:'column',gap:8}}>
   <h2 style={{...h2,fontSize:20}}>{marketLine(m)}</h2>
   <Spark values={m.spark_gbp} color={call==='rust'?C.rust:C.ink}/>
   <div style={{display:'grid',gridTemplateColumns:'1fr 1fr 1fr',gap:8}}>
    <div><div style={{fontSize:14,fontWeight:700}}>{m.return_5d==null?'—':(m.return_5d<0?'−':'+')+pct(m.return_5d)}</div><div style={{fontSize:11.5,color:C.quiet}}>last 5 days</div></div>
    <div><div style={{fontSize:14,fontWeight:700}}>{s1}</div><div style={{fontSize:11.5,color:C.quiet}}>{s2}</div></div>
    <div><div style={{fontSize:14,fontWeight:700}}>{m.breadth!=null?Math.round(m.breadth*100)+'% of shares':'—'}</div><div style={{fontSize:11.5,color:C.quiet}}>in an uptrend</div></div>
   </div>
  </section>}

  {call!=='grey'&&items.length>0&&<section style={{marginTop:22,display:'flex',flexDirection:'column'}}>
   <h2 style={{...h2,margin:'0 0 6px'}}>What's happening</h2>
   {items.map((i,n)=>{
    const href=typeof i.facts?.url==='string'&&/^https:\/\/www\.sec\.gov\//.test(i.facts.url)?i.facts.url:null,Tag=href?'a':'div'
    return <Tag key={n} {...(href?{href,target:'_blank',rel:'noreferrer'}:{})} style={{display:'flex',alignItems:'center',gap:12,padding:'9px 0',borderTop:`1px solid ${C.line}`,textDecoration:'none',color:C.ink}}>
     <RowIcon item={i}/>
     <div style={{flex:1,display:'flex',flexDirection:'column',gap:1}}><span style={{fontSize:14,fontWeight:600}}>{i.headline}</span><span style={{fontSize:12.5,color:C.quiet}}>{i.detail}</span>{i.why&&/^https:\/\/www\.nasdaq\.com\/articles\//.test(i.why.url)&&<a href={i.why.url} target="_blank" rel="noreferrer" style={{fontSize:12.5,color:C.soft,textDecoration:'underline'}}>Why: {i.why.title} ({i.why.publisher||'Nasdaq'})</a>}{i.for_you&&<span style={{fontSize:12.5,color:C.soft}}><b style={{fontWeight:600}}>For you:</b> {i.for_you}</span>}</div>
    </Tag>})}
  </section>}

  {radarSlot}
  {aheadSlot}
  {planSlot}

  <div style={{fontSize:11,color:C.quiet,marginTop:'auto',paddingTop:18,lineHeight:1.4}}>Information, not personal advice. Past results do not predict future returns.{d.paper_trial?.status==='running'?` Paper trial: £${d.paper_trial.value} vs fund £${d.paper_trial.fund}.`:' Paper trial starts January 2027.'}</div>
 </main>
}

