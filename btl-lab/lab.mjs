import {meter} from './analysis.mjs'
const el = id => document.getElementById(id)
const num = id => el(id).valueAsNumber
const report = msg => el('status').textContent = msg
const param = el('param')
param.onchange = () => {
  const [a,b] = [[5,7],[.5,2],[10000,50000],[.6,.85]][param.selectedIndex]
  el('lo').value=a
  el('hi').value=b
}
param.onchange()
let api, cancel, stopped
async function load(query=''){
  const response=await fetch('/case'+query)
  if (!response.ok) throw Error('Check slider range')
  api.setSimRunning(false)
  await api.importCircuit(await response.text(),false)
  api.setSimRunning(false)
  const load=api.getElements()[5]
  if (load?.getType()!=='ResistorElm') throw Error('Expected resistor at element 5')
  return load
}
function measure(load,freqs,delay,span){
  return new Promise((resolve,reject)=>{
    let start,origin
    const sample=meter(freqs,span,6.8)
    const timer=setTimeout(()=>finish(null,Error('Simulation timed out')),120000)
    function finish(rows,error){
      api.ontimestep=null
      clearTimeout(timer)
      cancel=null
      api.setSimRunning(false)
      if(error) reject(error)
      else resolve(rows)
    }
    cancel=()=>finish(null,Error('Stopped'))
    api.ontimestep=()=>{
      try{
        const t=api.getTime()
        start ??= t
        if(t-start<delay) return
        origin ??= t
        const rows=sample(t-origin,load.getVoltageDiff())
        if(rows) finish(rows)
      }catch(e){finish(null,e)}
    }
    api.setSimRunning(true)
  })
}
el('stop').onclick=()=>{stopped=true;cancel?.()}
el('run').onclick=async()=>{
  const a=num('lo'),b=num('hi'),n=num('points'),delay=num('settle')/1000,span=num('span')/1000
  const freqs=[...new Set(el('freq').value.trim().split(/[,\s]+/).map(Number))]
  const group=param.selectedIndex
  const [min,max]=[[0,12],[.1,5],[1000,100000],[0,1.4]][group]
  if(![a,b].every(v=>v>=min&&v<=max)) return report('Range is '+min+' to '+max)
  if(!Number.isInteger(n)||n<1||n>1000||!(delay>=0&&span>0&&Number.isFinite(span+delay))) return report('Use 1–1000 points and valid times')
  if(!el('freq').value.trim()||freqs.some(f=>!(f>=0&&f<100000)||Math.abs(f*span-Math.round(f*span))>1e-7)||Math.abs(100*span-Math.round(100*span))>1e-7)
    return report('Use frequencies below 100 kHz and whole cycles of each tone and the 100 Hz input.')
  const label=param.selectedOptions[0].textContent
  const data=[[label,'Hz','Vrms','W','J','total_W','samples']]
  el('axis').textContent=label
  const body=document.querySelector('tbody')
  body.replaceChildren()
  el('csv').hidden=true
  stopped=false
  el('run').disabled=true
  el('stop').disabled=false
  try{
    for(let i=0;i<n;i++){
      const value=i===n-1&&n>1?b:a+(b-a)*i/Math.max(1,n-1)
      report('Point '+(i+1)+' / '+n+' · '+value.toPrecision(5))
      const loadResistor=await load('?'+group+'='+encodeURIComponent(value))
      if(stopped) throw Error('Stopped')
      const rows=await measure(loadResistor,freqs,delay,span)
      for(const row of rows){
        const tr=body.insertRow()
        data.push([value,...row])
        for(const x of data.at(-1)) tr.insertCell().textContent=Number(x.toPrecision(7))
      }
    }
    report('Complete · simulator paused at final point')
  }catch(e){report(e.message)}
  finally{
    el('run').disabled=false
    el('stop').disabled=true
    const csv=el('csv')
    if(csv.href) URL.revokeObjectURL(csv.href)
    csv.href=URL.createObjectURL(new Blob([data.map(row=>row.join(',')).join('\n')],{type:'text/csv'}))
    csv.hidden=data.length===1
  }
}
const frame=el('sim')
frame.src='/sim.html?running=false'
const poll=setInterval(async()=>{
  api=frame.contentWindow.CircuitJS1
  if(!api) return
  clearInterval(poll)
  try{
    await load()
    api.setSimRunning(true)
    report('Ready · 100 Hz input')
    el('run').disabled=false
  }catch(e){report(e.message)}
},150)
setTimeout(()=>{if(!api) report('CircuitJS1 API unavailable. Check browser console.')},30000)
