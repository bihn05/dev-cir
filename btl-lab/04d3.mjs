import {meter, relativeHarmonic} from './analysis.mjs'

const el = id => document.getElementById(id)
const report = text => { el('status').textContent = text }
const settle = .02
const duration = .02
const phaseSweep = document.body.hasAttribute('data-phase-sweep')
const suffix = phaseSweep ? 'plus' : ''
const tolerance = phaseSweep ? .000002 : .0002
const harmonics = Array.from({length: 11}, (_, order) => 100 * order)
const thresholds = [.01, .05]
const columns = [
  'load_ohm', 'target_output_Vrms', 'output_AC_Vrms', 'V1_Vrms', 'load_Irms_A', 'input_per_leg_peak_V',
  'H3_dBc', 'H5_dBc', 'THD_H2_H10_pct', 'voltage_gain_V_per_V',
  'base_spread_left_Vpp', 'base_spread_right_Vpp',
  'overlap_left_1pct_IQ_fraction', 'overlap_right_1pct_IQ_fraction',
  'overlap_left_5pct_IQ_fraction', 'overlap_right_5pct_IQ_fraction',
  'min_Ic_LN_A', 'min_Ic_LP_A', 'min_Ic_RN_A', 'min_Ic_RP_A',
]
const phaseColumns = ['timestep_us', ...columns,
  ...[3, 5].flatMap(order => [`H${order}_real_rel`, `H${order}_imag_rel`, `H${order}_phase_deg`])]
let api, cancelled, stopMeasurement

async function loadCircuit(resistance, drive, timestep) {
  api.setSimRunning(false)
  const response = await fetch(`/load04d3${suffix}?r=${resistance}&amplitude=${drive}&dt=${timestep}`)
  if (!response.ok) throw Error('无法加载 04D-3 电路')
  await api.importCircuit(await response.text(), false)
  api.setSimRunning(false)
  if (cancelled) throw Error('已停止')
  const elements = api.getElements().filter(elm => elm.getType() !== 'ScopeElm')
  // In LN, LP, RN, RP order, the 1 Ω emitter shunts and the 0.1 Ω power-base shunts.
  const output = elements[5]
  const emitters = [4, 3, 9, 8].map(index => elements[index])
  const bases = [72, 74, 76, 78].map(index => elements[index])
  const probes = elements.slice(-2)
  if ([output, ...emitters, ...bases].some(elm => elm?.getType() !== 'ResistorElm') ||
      probes.some(elm => elm?.getType() !== 'ProbeElm')) throw Error('电流或基极补偿探针与电路不匹配')
  return {output, emitters, bases, probes}
}

// Return the fraction of a linearly interpolated step in which both devices exceed their thresholds.
function overlap(previous, current, limits) {
  let start = 0
  let end = 1
  for (let i = 0; i < 2; i++) {
    const a = previous[i] - limits[i]
    const b = current[i] - limits[i]
    if (a < 0 && b < 0) return 0
    if (a < 0) start = Math.max(start, a / (a - b))
    if (b < 0) end = Math.min(end, a / (a - b))
  }
  return Math.max(0, end - start)
}

function measure({output, emitters, bases, probes}, iq) {
  return new Promise((resolve, reject) => {
    const integrate = meter(harmonics, duration, 1, {linearProjection: true, complexProjection: phaseSweep})
    const averages = [0, 0, 0, 0]
    const minimum = [Infinity, Infinity, Infinity, Infinity]
    const low = [Infinity, Infinity]
    const high = [-Infinity, -Infinity]
    const overlapTime = [0, 0, 0, 0]
    const limits = iq && thresholds.flatMap(threshold => [iq.slice(0, 2), iq.slice(2)]
      .map(pair => pair.map(current => threshold * current)))
    let start, origin, previous, lastTime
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
        if (!Number.isFinite(time) || time < lastTime) throw Error('无效的仿真时刻')
        if (time === lastTime) return
        lastTime = time
        progress = performance.now()
        start ??= time
        if (time - start < settle) return
        origin ??= time
        const elapsed = time - origin
        const voltage = output.getVoltageDiff()
        // |Ic| = |Ie| − |Ib| while the NPN and PNP are forward biased.
        const currents = emitters.map((elm, i) => Math.abs(elm.getCurrent()) - Math.abs(bases[i].getCurrent()))
        const spans = probes.map(probe => probe.getVoltageDiff())
        if (![voltage, ...currents, ...spans].every(Number.isFinite)) throw Error('无效的电压或电流')
        if (previous) {
          const dt = Math.min(elapsed, duration) - previous.elapsed
          const fraction = dt / (elapsed - previous.elapsed)
          const end = (value, before) => before + (value - before) * fraction
          currents.forEach((current, i) => {
            currents[i] = end(current, previous.currents[i])
            averages[i] += dt * (currents[i] + previous.currents[i]) / 2
          })
          spans.forEach((span, i) => { spans[i] = end(span, previous.spans[i]) })
          limits?.forEach((limit, i) => {
            const index = 2 * (i % 2)
            overlapTime[i] += dt * overlap(previous.currents.slice(index, index + 2),
              currents.slice(index, index + 2), limit)
          })
        }
        currents.forEach((current, i) => { minimum[i] = Math.min(minimum[i], current) })
        spans.forEach((span, i) => {
          low[i] = Math.min(low[i], span)
          high[i] = Math.max(high[i], span)
        })
        previous = {elapsed, currents, spans}
        const bins = integrate(elapsed, voltage)
        if (bins) {
          const dc = bins[0][1]
          const fundamental = bins[1][1]
          const rms = Math.sqrt(Math.max(0, bins[0][4] - dc ** 2))
          finish(null, {
            bins, rms, fundamental, minimum,
            meanCurrent: averages.map(value => value / duration),
            ripple: high.map((value, i) => value - low[i]),
            overlap: overlapTime.map(value => value / duration),
          })
        }
      } catch (error) {
        finish(error)
      }
    }
    api.setSimRunning(true)
  })
}

async function tune(resistance, target, guess, iq, timestep) {
  let low = {drive: 0, rms: 0}
  let high
  let drive = Math.min(guess, 4)
  for (let step = 0; step < (phaseSweep ? 18 : 14); step++) {
    report(`${timestep} µs · ${resistance} Ω · ${target.toFixed(1)} V RMS · 校准 ${step + 1}`)
    const data = await measure(await loadCircuit(resistance, drive, timestep), iq)
    const output = phaseSweep ? data.fundamental : data.rms
    if (Math.abs(output / target - 1) <= tolerance) return {...data, drive}
    if (output < target) low = {drive, rms: output}
    else high = {drive, rms: output}
    if (high) {
      const weight = (target - low.rms) / (high.rms - low.rms)
      const bounded = Math.max(.02, Math.min(.98, weight))
      drive = low.drive + bounded * (high.drive - low.drive)
    } else {
      if (drive === 4) break
      drive = Math.min(4, drive * Math.max(phaseSweep ? 1.000002 : 1.02, target / output))
    }
  }
  throw Error(`${resistance} Ω · ${target.toFixed(1)} V RMS 未在容差内收敛`)
}

el('run').onclick = async () => {
  cancelled = false
  const button = el('run')
  const stop = el('stop')
  const link = el('csv')
  button.disabled = true
  stop.disabled = false
  link.hidden = true
  const rows = [(phaseSweep ? phaseColumns : columns).join(',')]
  try {
    const response = await fetch(`/points04d3${suffix}`)
    if (!response.ok) throw Error('无法加载扫描点')
    const config = await response.json()
    const points = phaseSweep ? config.points : config
    const timesteps = phaseSweep ? config.timesteps_us : [20]
    report('正在测量无信号 I_Q')
    const {meanCurrent: iq} = await measure(await loadCircuit(22, 0, timesteps[0]))
    if (iq.some(current => !(current > 0))) throw Error('输出管没有稳定的正静态电流')
    el('iq').textContent = `I_Q（左 NPN / 左 PNP / 右 NPN / 右 PNP）= ${iq.map(i => (i * 1000).toFixed(6)).join(' / ')} mA`
    const previousDrives = new Map()
    for (const timestep of timesteps) {
      const guesses = new Map()
      for (const [resistance, target] of points) {
        const key = `${resistance},${target}`
        const guess = previousDrives.get(key) ?? guesses.get(target) ?? target
        const data = await tune(resistance, target, guess, iq, timestep)
        guesses.set(target, data.drive)
        previousDrives.set(key, data.drive)
        const {rms, fundamental, drive, bins, ripple, overlap: fractions, minimum} = data
        const harmonic = order => 20 * Math.log10(bins[order][1] / fundamental)
        const thd = 100 * Math.hypot(...bins.slice(2).map(bin => bin[1])) / fundamental
        const row = [resistance, target, rms, fundamental, rms / resistance, drive,
          harmonic(3), harmonic(5), thd, fundamental / (Math.SQRT2 * drive),
          ...ripple, ...fractions, ...minimum]
        if (phaseSweep) {
          row.unshift(timestep)
          for (const order of [3, 5]) {
            const [real, imag] = relativeHarmonic(bins, order)
            row.push(real, imag, Math.atan2(imag, real) * 180 / Math.PI)
          }
        }
        rows.push(row.join(','))
      }
    }
    report(`扫描完成 · ${points.length * timesteps.length} 点`)
  } catch (error) {
    report(error.message)
  } finally {
    if (link.href) URL.revokeObjectURL(link.href)
    link.href = URL.createObjectURL(new Blob([rows.join('\n') + '\n'], {type: 'text/csv'}))
    link.hidden = rows.length < 2
    stop.disabled = true
    button.disabled = false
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
const simulator = el('rerun')
if (simulator && !simulator.open) simulator.addEventListener('toggle', startSimulator, {once: true})
else startSimulator()
