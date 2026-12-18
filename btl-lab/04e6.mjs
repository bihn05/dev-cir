const get = id => document.getElementById(id)
const parts = ['LN','LP','RN','RP']
const points = []
let rows

function draw() {
  rows = points[Number(get('case').value)]
  const maxI = Math.max(...rows.map(r => r[4]))
  const ymax = Math.ceil(maxI * 4 + .15) / 4
  get('charts').innerHTML = parts.map((name,j) => {
    const k=3+5*j
    const x = v => 55+40*Math.abs(v)
    const y = i => 242-192*Math.abs(i)/ymax
    const loc = r => x(r[k])+','+y(r[k+1])
    const peak = rows.reduce((a,b)=>a[k+4]>b[k+4]?a:b)
    const sign = j%2 ? '−' : ''
    const avg = rows.slice(0,-1).reduce((s,r)=>s+r[k+4],0)/512
    const level = ymax>=1.5 ? '<path stroke="#ce3928" stroke-dasharray="6 4" d="M55 '+y(1.5)+'h400"/>' : ''
    return `<section><strong>${name} · ${j%2?'SS8550':'SS8050'} · 平均 ${avg.toFixed(3)} W</strong>
    <svg viewBox="0 0 480 290" role="img" aria-label="${name} 输出管轨迹">
    <text x="10" y="21">|Ic| (A)</text>
    ${[0,1,2,3,4].map(n=>`<path stroke="#d8e1e3" d="M55 ${y(ymax*n/4)}h400"/>
    <text x="49" y="${y(ymax*n/4)+5}" text-anchor="end">${(ymax*n/4).toFixed(3)}</text>`).join('')}
    ${[0,2,4,6,8,10].map(v=>`<path stroke="#d8e1e3" d="M${x(v)} 50v192"/>
    <text x="${x(v)}" y="262" text-anchor="middle">${v}</text>`).join('')}
    <text x="227" y="284">|Vce| (V)</text>${level}
    <polyline points="${rows.map(loc).join(' ')}" fill="none" stroke="#006962" stroke-width="3"/>
    <circle cx="${x(peak[k])}" cy="${y(peak[k+1])}" r="7" fill="none" stroke="#de6212" stroke-width="3"/>
    <circle id="dot${j}" r="5" fill="#7b2ad2" stroke="white"/></svg>
    <div>峰耗散 ${peak[k+4].toFixed(3)} W · ${sign}${Math.abs(peak[k]).toFixed(3)} V · ${sign}${Math.abs(peak[k+1]).toFixed(3)} A</div>
    <div id="read${j}"></div></section>`
  }).join('')
  function update() {
    const r = rows[Number(get('phase').value)]
    get('time').textContent = r[2].toFixed(3)+' ms · '+(36*r[2]).toFixed(1)+'°'
    parts.forEach((name,j)=>{
      const k=3+5*j
      get('dot'+j).setAttribute('cx',55+40*Math.abs(r[k]))
      get('dot'+j).setAttribute('cy',242-192*Math.abs(r[k+1])/ymax)
      get('read'+j).textContent = '此刻 '+r[k].toFixed(3)+' V · '+r[k+1].toFixed(4)+' A · '+r[k+4].toFixed(4)+' W'
    })
  }
  get('phase').oninput=update
  update()
}

async function load() {
  const res = await fetch('/experiment04e6-cycle.csv')
  if (!res.ok) throw Error(res.status)
  for (const line of (await res.text()).trim().split('\n').slice(1)) {
    const r = line.split(',').map(Number)
    if (r[2]===0) {
      get('case').add(new Option(r[0]+' Ω · '+r[1]+' V',points.length))
      points.push([])
    }
    points.at(-1).push(r)
  }
  get('case').value='3'
  get('case').onchange=draw
  draw()
}
load().catch(e=>{get('charts').textContent='轨迹加载失败，请检查实验台 CSV 服务。'+e})
