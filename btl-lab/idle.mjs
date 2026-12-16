const el=id=>document.getElementById(id)
const report=s=>el('status').textContent=s
let api, stopped, cancel
async function load(resistance){
  api.setSimRunning(false)
  const response=await fetch('/idle?re='+resistance)
  if(!response.ok) throw Error('Cannot load circuit')
  await api.importCircuit(await response.text(),false)
  api.setSimRunning(false)
  const rail=api.getElements()[0]
  if(rail?.getType()!=='RailElm') throw Error('Expected 12 V rail at index 0')
  return rail
}
function measure(rail){
  return new Promise((resolve,reject)=>{
    let start, sum=0,previous=0
    const timeout=setTimeout(()=>finish(Error('No simulation progress')),30000)
    function finish(error){
      clearTimeout(timeout)
      api.ontimestep=null
      api.setSimRunning(false)
      cancel=null
      if(error) reject(error)
      else resolve(12*Math.abs(sum)/.01)
    }
    cancel=()=>finish(Error('Stopped'))
    api.ontimestep=()=>{
      try{
        const t=api.getTime()
        start??=t
        const elapsed=t-start
        const current=rail.getCurrent()
        if(!Number.isFinite(current)||elapsed<previous) throw Error('Invalid current or time')
        sum+=current*Math.max(0,Math.min(elapsed,.02)-Math.max(previous,.01))
        previous=elapsed
        if(elapsed>=.02) finish()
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
  const data=['emitter_ohm,total_12V_W']
  try{
    for(let resistance=1;resistance<=22;resistance++){
      report(resistance+' Ω per emitter')
      const rail=await load(resistance)
      if(stopped) throw Error('Stopped')
      const watts=await measure(rail)
      data.push([resistance,watts].join(','))
      const tr=body.insertRow()
      tr.insertCell().textContent=resistance
      tr.insertCell().textContent=(watts*1000).toPrecision(9)
    }
    report('Complete · simulator paused at 22 Ω')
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
    await load(1)
    api.setSimRunning(true)
    report('Diode bias · 1 Ω per emitter')
    el('run').disabled=false
  }catch(e){report(e.message)}
},150)
setTimeout(()=>{if(!api)report('CircuitJS API unavailable')},30000)
