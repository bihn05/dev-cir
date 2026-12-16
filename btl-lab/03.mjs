import {meter} from './analysis.mjs'
const el=id=>document.getElementById(id)
const report=s=>el('status').textContent=s
const buffered=document.body.hasAttribute('data-buffered')
let api, stopped, cancel
async function load(feed, amplitude){
  api.setSimRunning(false)
  const response=await fetch((buffered?'/bias03b':'/bias03')+'?feed='+feed+'&amplitude='+amplitude)
  if(!response.ok) throw Error('Cannot load circuit')
  await api.importCircuit(await response.text(),false)
  api.setSimRunning(false)
  const elements=api.getElements()
  const rail=elements[0]
  if(rail?.getType()!=='RailElm') throw Error('Expected 12 V rail at index 0')
  const sensors=buffered?elements.slice(-8):[]
  if(buffered && (sensors.length!==8 || sensors.some(sensor=>sensor.getType()!=='ResistorElm')))
    throw Error('Expected eight base current sense resistors')
  return {rail, output:elements[5], sensors}
}
function measure({rail,output,sensors}, driven){
  return new Promise((resolve,reject)=>{
    let start, origin, sum=0,previous=0
    const baseCharge=[0,0]
    const window=.1
    const harmonics=meter(Array.from({length:10},(_,i)=>100*(i+1)),window,6.8)
    let lastProgress=performance.now()
    const watchdog=setInterval(()=>{
      if(performance.now()-lastProgress>=30000) finish(Error('No simulation progress'))
    },1000)
    function finish(error, result){
      clearInterval(watchdog)
      api.ontimestep=null
      api.setSimRunning(false)
      cancel=null
      if(error) reject(error)
      else resolve(result)
    }
    cancel=()=>finish(Error('Stopped'))
    api.ontimestep=()=>{
      try{
        const t=api.getTime()
        start??=t
        const elapsed=t-start
        const current=rail.getCurrent()
        if(!Number.isFinite(current)||elapsed<previous) throw Error('Invalid current or time')
        if(elapsed>previous) lastProgress=performance.now()
        sum+=current*Math.max(0,Math.min(elapsed,.02)-Math.max(previous,.01))
        const delta=elapsed-previous
        previous=elapsed
        if(!driven && elapsed>=.02) finish(null,12*Math.abs(sum)/.01)
        if(driven && elapsed>=.02){
          origin??=t
          const dt=Math.max(0,Math.min(t-origin,window)-Math.max(t-delta-origin,0))
          if(dt) sensors.forEach((sensor,i)=>{
            const current=Math.abs(sensor.getCurrent())
            if(!Number.isFinite(current)) throw Error('Invalid base current')
            baseCharge[i%2]+=current*dt
          })
          const rows=harmonics(t-origin,output.getVoltageDiff())
          if(rows){
            const fundamental=rows[0][1]
            if(!(fundamental>0)) throw Error('No output fundamental')
            const baseMicroamps=buffered?baseCharge.map(charge=>1e6*charge/(4*window)):[]
            finish(null,[100*Math.hypot(...rows.slice(1).map(row=>row[1]))/fundamental,
              fundamental,...baseMicroamps])
          }
        }
      }catch(e){finish(e)}
    }
    api.setSimRunning(true)
  })
}
el('stop').onclick=()=>{stopped=true;cancel?.()}
el('run').onclick=async()=>{
  stopped=false
  el('run').disabled=true
  el('stop').disabled=false
  const link=el('csv')
  link.hidden=true
  const body=document.querySelector('tbody')
  body.replaceChildren()
  const amplitude=el('amplitude').valueAsNumber
  const header=['feed_ohm','input_peak_V','idle_W','THD_H2_H10_pct','load_H1_Vrms']
  if(buffered) header.push('driver_base_uA','power_base_uA')
  const data=[header.join(',')]
  try{
    if(!(amplitude>0 && amplitude<=2)) throw Error('Enter a peak amplitude above 0 and at most 2 V')
    const feeds=[47,68,100,150,220,330,470,680,1000,1500,2200,3300,4700,6800,10000,15000,24760,47000,100000]
    if(el('feed').value){
      const feed=el('feed').valueAsNumber
      if(!(feed>=47 && feed<=100000)) throw Error('Enter a feed resistance from 47 to 100000 Ω')
      feeds.splice(0,feeds.length,feed)
    }
    for(const feed of feeds){
      report(feed+' Ω · measuring idle power and distortion')
      const idleCircuit=await load(feed,0)
      if(stopped) throw Error('Stopped')
      const watts=await measure(idleCircuit,false)
      const drivenCircuit=await load(feed,amplitude)
      if(stopped) throw Error('Stopped')
      const [thd,rms,...baseCurrents]=await measure(drivenCircuit,true)
      data.push([feed,amplitude,watts,thd,rms,...baseCurrents].join(','))
      const tr=body.insertRow()
      for(const value of [feed,watts*1000,thd,rms,...baseCurrents]) tr.insertCell().textContent=value.toPrecision(5)
    }
    report('Sweep complete')
  }catch(e){report(e.message)}
  finally{
    if(link.href) URL.revokeObjectURL(link.href)
    link.href=URL.createObjectURL(new Blob([data.join('\n')],{type:'text/csv'}))
    link.hidden=data.length<2
    el('run').disabled=false
    el('stop').disabled=true
  }
}
el('sim').src='/sim.html?running=false'
const poll=setInterval(async()=>{
  api=el('sim').contentWindow.CircuitJS1
  if(!api)return
  clearInterval(poll)
  try{
    const feed=Number(el('feed').defaultValue)
    await load(feed,0)
    api.setSimRunning(true)
    report(`Ready · ${feed} Ω feed resistors`)
    el('run').disabled=false
  }catch(e){report(e.message)}
},150)
setTimeout(()=>{if(!api)report('CircuitJS API unavailable')},30000)
