import {meter} from './analysis.mjs'

const el = id => document.getElementById(id)
const report = text => { el('status').textContent = text }
const settle = .02
const duration = .02
const columns = ['load_ohm', 'input_peak_per_leg_V', 'load_voltage_100Hz_Vrms', 'load_current_100Hz_Arms', 'G_d']
let api, cancelled, stopMeasurement

async function measure(load, amplitude) {
  api.setSimRunning(false)
  const response = await fetch(`/load04e1?r=${load}&amplitude=${amplitude}`)
  if (!response.ok) throw Error('无法加载 04E-1 电路')
  await api.importCircuit(await response.text(), false)
  api.setSimRunning(false)
  if (cancelled) throw Error('已停止')
  const output = api.getElements()[5]
  const open = load === 'open'
  if (output?.getType() !== (open ? 'ProbeElm' : 'ResistorElm')) throw Error('负载元件与扫描点不匹配')
  const project = meter([100], duration, 1, {linearProjection: true})
  const projectCurrent = open ? null : meter([100], duration, 1, {linearProjection: true})
  return new Promise((resolve, reject) => {
    let start, origin, previous
    let progress = performance.now()
    const watchdog = setInterval(() => {
      if (performance.now() - progress > 30000) finish(Error('仿真时间停止推进'))
    }, 1000)
    function finish(error, result) {
      clearInterval(watchdog)
      api.ontimestep = null
      api.setSimRunning(false)
      stopMeasurement = null
      if (error) reject(error)
      else resolve(result)
    }
    stopMeasurement = () => finish(Error('已停止'))
    api.ontimestep = () => {
      try {
        const time = api.getTime()
        if (!Number.isFinite(time) || time < previous) throw Error('无效的仿真时刻')
        if (time === previous) return
        previous = time
        progress = performance.now()
        start ??= time
        if (time - start < settle) return
        origin ??= time
        const elapsed = time - origin
        const voltage = project(elapsed, output.getVoltageDiff())
        const current = projectCurrent?.(elapsed, output.getCurrent())
        if (voltage) finish(null, [voltage[0][1], current?.[0][1] ?? 0])
      } catch (error) {
        finish(error)
      }
    }
    api.setSimRunning(true)
  })
}

function download(id, text, mime, visible) {
  const link = el(id)
  if (link.href) URL.revokeObjectURL(link.href)
  link.href = URL.createObjectURL(new Blob([text], {type: mime}))
  link.hidden = !visible
}

el('run').onclick = async () => {
  cancelled = false
  el('run').disabled = true
  el('stop').disabled = false
  el('csv').hidden = el('reference').hidden = true
  const rows = [columns.join(',')]
  const reference = {open_circuit: []}
  try {
    const response = await fetch('/points04e1')
    if (!response.ok) throw Error('无法读取 04E-1 扫描点')
    const {loads, amplitudes, rout_ohm} = await response.json()
    reference.rout_ohm = rout_ohm
    for (const amplitude of amplitudes) {
      report(`${amplitude} V 峰值 · 测量开路`)
      const [openVoltage] = await measure('open', amplitude)
      if (!(openVoltage > 0)) throw Error('开路基波必须大于零')
      reference.open_circuit.push([amplitude, openVoltage])
      for (const load of loads) {
        report(`${amplitude} V 峰值 · 测量 ${load} Ω`)
        const [voltage, current] = await measure(load, amplitude)
        if (!(voltage > 0 && current > 0)) throw Error('负载基波必须大于零')
        const gain = voltage / (voltage + current * rout_ohm)
        rows.push([load, amplitude, voltage, current, gain].join(','))
      }
    }
    report(`扫描完成 · ${rows.length - 1} 个负载点与 ${reference.open_circuit.length} 个开路参考`)
  } catch (error) {
    report(error.message)
  } finally {
    download('csv', rows.join('\n') + '\n', 'text/csv', rows.length > 1)
    download('reference', JSON.stringify(reference, null, 2) + '\n', 'application/json', reference.open_circuit.length > 0)
    el('stop').disabled = true
    el('run').disabled = false
  }
}
el('stop').onclick = () => { cancelled = true; stopMeasurement?.() }

function startSimulator() {
  el('sim').src = '/sim.html?running=false'
  const poll = setInterval(() => {
    api = el('sim').contentWindow.CircuitJS1
    if (!api) return
    clearInterval(poll)
    clearTimeout(timeout)
    report('就绪')
    el('run').disabled = false
  }, 150)
  const timeout = setTimeout(() => {
    clearInterval(poll)
    report('CircuitJS 未能启动')
  }, 30000)
}
if (el('rerun').open) startSimulator()
else el('rerun').addEventListener('toggle', startSimulator, {once: true})
