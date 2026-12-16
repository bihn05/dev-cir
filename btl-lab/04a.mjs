import {meter} from './analysis.mjs'

const el = id => document.getElementById(id)
const report = message => { el('status').textContent = message }
const efficiency = document.body.hasAttribute('data-efficiency')
const distortionMode = document.body.getAttribute('data-distortion')
const distortion = distortionMode !== null
const amplitudeSweep = distortionMode === 'amplitude'
const amplitudes = [1.227, .5, .1]
const featureLoads = [1, 3.3, 6.8, 8.2, 22, 150, 'open']
const supplyVolts = 12
const settle = .02
const windowSeconds = .02
let api, loads, sweep, stopped, cancel

async function load(resistance, amplitude = amplitudes[0]) {
  api.setSimRunning(false)
  const endpoint = amplitudeSweep ? '/load04d2' : distortion ? '/load04d1' : '/load04a'
  const response = await fetch(endpoint + '?r=' + resistance + '&amplitude=' + amplitude)
  if (!response.ok) throw Error('无法加载电路')
  await api.importCircuit(await response.text(), false)
  api.setSimRunning(false)
  const elements = api.getElements()
  const output = elements[5]
  const rail = elements[0]
  if (efficiency && rail?.getType() !== 'RailElm') throw Error('未找到 12 V 电源')
  const expected = resistance === 'open' ? 'ProbeElm' : 'ResistorElm'
  if (output?.getType() !== expected) throw Error('负载元件与扫描点不匹配')
  return {output, rail}
}

function measure({output, rail}, resistance) {
  return new Promise((resolve, reject) => {
    // A unit resistance makes the meter's total-power value equal mean-square voltage.
    const frequencies = distortion ? Array.from({length: 10}, (_, i) => 100 * (i + 1)) : [100]
    const integrate = meter(frequencies, windowSeconds, 1, {linearProjection: true})
    let origin, start, last, previousVoltage, peak = 0
    let previousCurrent, charge = 0
    let lastProgress = performance.now()
    const watchdog = setInterval(() => {
      if (performance.now() - lastProgress >= 30000) finish(Error('仿真时间停止推进'))
    }, 1000)

    function finish(error, values) {
      clearInterval(watchdog)
      api.ontimestep = null
      api.setSimRunning(false)
      cancel = null
      if (error) reject(error)
      else resolve(values)
    }

    cancel = () => finish(Error('已停止'))
    api.ontimestep = () => {
      try {
        const t = api.getTime()
        start ??= t
        if (!Number.isFinite(t) || t < (last ?? start)) throw Error('无效的仿真时刻')
        if (last === undefined || t > last) lastProgress = performance.now()
        last = t
        if (t - start < settle) return
        origin ??= t
        const elapsed = t - origin
        const voltage = output.getVoltageDiff()
        if (!Number.isFinite(voltage)) throw Error('无效的负载电压')
        let sample = voltage
        if (elapsed > windowSeconds) {
          const fraction = (windowSeconds - previousVoltage.time) / (elapsed - previousVoltage.time)
          sample = previousVoltage.value + fraction * (voltage - previousVoltage.value)
        }
        peak = Math.max(peak, Math.abs(sample))
        if (efficiency) {
          const current = rail.getCurrent()
          if (!Number.isFinite(current)) throw Error('无效的电源电流')
          if (previousVoltage && elapsed > previousVoltage.time) {
            const dt = Math.min(elapsed, windowSeconds) - previousVoltage.time
            const endCurrent = previousCurrent + (current - previousCurrent) *
              dt / (elapsed - previousVoltage.time)
            charge += dt * (previousCurrent + endCurrent) / 2
          }
          previousCurrent = current
        }
        previousVoltage = {time: elapsed, value: voltage}
        const result = integrate(elapsed, voltage)
        if (result) {
          const [, fundamental, , , meanSquare] = result[0]
          if (distortion) {
            if (!(fundamental > 0)) throw Error('基波为零，无法归一化')
            const harmonicDbc = order => 20 * Math.log10(result[order - 1][1] / fundamental)
            const thd = 100 * Math.hypot(...result.slice(1).map(bin => bin[1])) / fundamental
            finish(null, [fundamental, 0, harmonicDbc(2), harmonicDbc(3), harmonicDbc(5), thd])
            return
          }
          const rms = Math.sqrt(meanSquare)
          const isOpen = resistance === 'open'
          const values = [fundamental, rms, isOpen ? 0 : peak / resistance]
          if (efficiency) {
            const loadPower = isOpen ? 0 : meanSquare / resistance
            // RailElm reports delivered current as positive.
            const supplyPower = supplyVolts * charge / windowSeconds
            if (!(supplyPower > 0)) throw Error('12 V 电源平均供电功率应大于零')
            values.push(loadPower, supplyPower, loadPower / supplyPower)
          }
          finish(null, values)
        }
      } catch (error) {
        finish(error)
      }
    }
    api.setSimRunning(true)
  })
}

el('stop').onclick = () => { stopped = true; cancel?.() }
el('run').onclick = async () => {
  stopped = false
  const button = el('run')
  const stop = el('stop')
  const link = el('csv')
  const body = document.querySelector('tbody')
  button.disabled = true
  stop.disabled = false
  link.hidden = true
  body.replaceChildren()
  const rows = [distortion ? 'input_peak_V,load_ohm,V1_Vrms,H1_dBc,H2_dBc,H3_dBc,H5_dBc,THD_H2_H10_pct'
    : efficiency ? 'load_ohm,V1_Vrms,output_Vrms,load_Ipk_A,load_W,supply_12V_W,efficiency'
    : 'load_ohm,V1_Vrms,output_Vrms,load_Ipk_A,voltage_retention']
  const points = amplitudeSweep
    ? sweep.loads.flatMap(resistance => sweep.amplitudes.map(amplitude => ({resistance, amplitude})))
    : distortion ? amplitudes.flatMap(amplitude => featureLoads.map(resistance => ({resistance, amplitude})))
    : ['open', ...loads].map(resistance => ({resistance}))
  const minima = new Map()
  if (amplitudeSweep) el('minima').replaceChildren()
  let openFundamental
  try {
    for (const {resistance, amplitude} of points) {
      const label = resistance === 'open' ? '开路' : resistance + ' Ω'
      report('正在测量 ' + (distortion ? amplitude + ' V · ' : '') + label)
      const circuit = await load(resistance, amplitude)
      if (stopped) throw Error('已停止')
      const values = await measure(circuit, resistance)
      if (!efficiency && !distortion) {
        const [fundamental] = values
        if (resistance === 'open') {
          if (!(fundamental > 0)) throw Error('开路基波为零')
          openFundamental = fundamental
        }
        values.push(fundamental / openFundamental)
      }
      const keys = distortion ? [amplitude, resistance] : [resistance]
      rows.push([...keys, ...values].join(','))
      const row = body.insertRow()
      if (distortion) row.insertCell().textContent = amplitude
      row.insertCell().textContent = label
      const displayed = efficiency ? [values[3], values[4], values[5] * 100] : values
      for (const value of displayed) row.insertCell().textContent = value.toPrecision(6)
      if (amplitudeSweep && values[5] < (minima.get(resistance)?.thd ?? Infinity)) {
        minima.set(resistance, {amplitude, thd: values[5]})
      }
    }
    if (amplitudeSweep) {
      for (const [resistance, {amplitude, thd}] of minima) {
        const item = document.createElement('li')
        item.textContent = `${resistance} Ω · ${amplitude} V 峰值 · THD ${thd.toPrecision(5)}%`
        el('minima').append(item)
      }
    }
    report('扫描完成')
  } catch (error) {
    report(error.message)
  } finally {
    if (link.href) URL.revokeObjectURL(link.href)
    link.href = URL.createObjectURL(new Blob([rows.join('\n')], {type: 'text/csv'}))
    link.hidden = rows.length < 2
    stop.disabled = true
    button.disabled = false
  }
}

el('sim').src = '/sim.html?running=false'
const poll = setInterval(async () => {
  api = el('sim').contentWindow.CircuitJS1
  if (!api) return
  clearInterval(poll)
  clearTimeout(initTimeout)
  try {
    if (amplitudeSweep) {
      const response = await fetch('/points04d2')
      if (!response.ok) throw Error('无法加载幅值扫描点')
      sweep = await response.json()
    } else if (!distortion) {
      const response = await fetch('/loads04a')
      if (!response.ok) throw Error('无法加载负载列表')
      loads = await response.json()
    }
    await load(6.8)
    api.setSimRunning(true)
    report('就绪 · 6.8 Ω 基准')
    el('run').disabled = false
  } catch (error) {
    report(error.message)
  }
}, 150)
const initTimeout = setTimeout(() => {
  clearInterval(poll)
  report('CircuitJS 未能启动')
}, 30000)
