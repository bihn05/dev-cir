import {addChart} from './result-charts.mjs'

const byId = id => document.getElementById(id)
const voltages = [.1, .5, 1]
const orders = [3, 5]
const colors = ['#1266a8', '#a8441d', '#00765c']
const loadAxis = {label: '负载电阻（Ω）'}
const byVoltage = (rows, voltage) => rows.filter(row => row.target_output_Vrms === voltage)
const volts = voltage => `${voltage.toFixed(1)} V RMS`
const coefficient = (row, order) => [row[`H${order}_real_rel`], row[`H${order}_imag_rel`]]
const ppm = 1e6

async function readCsv(path) {
  const response = await fetch(path)
  if (!response.ok) throw Error('无法读取已保存的扫描数据')
  const [header, ...lines] = (await response.text()).trim().split(/\r?\n/)
  const columns = header.split(',')
  return lines.map(line => Object.fromEntries(line.split(',').map((value, i) => [columns[i], Number(value)])))
}

function line(rows, name, color, x, y, marks) {
  const entries = rows.map(row => ({row, point: [x(row), y(row)]}))
    .filter(({point}) => point.every(Number.isFinite)).sort((a, b) => a.point[0] - b.point[0])
  return {name, color, points: entries.map(({point}) => point),
    marks: marks ? entries.filter(({row}) => marks(row)).map(({point}) => point) : []}
}

function renderOriginal(rows) {
  const metrics = [
    ['D3-01 · H₃（dBc）', row => row.H3_dBc],
    ['D3-02 · H₅（dBc）', row => row.H5_dBc],
    ['D3-03 · THD H₂–H₁₀（%）', row => row.THD_H2_H10_pct, true, true],
    ['D3-04 · 差分电压增益（dB）', row => 20 * Math.log10(row.voltage_gain_V_per_V)],
    ['D3-05 · 平均基极间补偿电压波动（mVpp）',
      row => 500 * (row.base_spread_left_Vpp + row.base_spread_right_Vpp), false, true],
  ]
  const range = byId('original-range')
  const threshold = byId('overlap-threshold')
  const container = byId('original-charts')
  let disconnect = []
  function update() {
    disconnect.forEach(fn => fn())
    container.replaceChildren()
    const visible = range.value === 'all' ? rows : rows.filter(row => 1000 * row.load_Irms_A <= Number(range.value))
    const limit = threshold.value
    const overlap = [`D3-06 · 平均同时导通比例（%，${limit}% I_Q 门槛）`,
      row => 50 * (row[`overlap_left_${limit}pct_IQ_fraction`] + row[`overlap_right_${limit}pct_IQ_fraction`]), false, true]
    disconnect = [...metrics, overlap].map(([title, y, logX, logY]) => {
      const axis = {label: `负载电流（mA RMS${logX ? '，对数轴' : ''}）`, log: logX}
      const series = voltages.map((voltage, i) => line(byVoltage(visible, voltage), volts(voltage), colors[i],
        row => 1000 * row.load_Irms_A, y, row => row.load_ohm === 22))
      return addChart(container, title, series, axis, logY)
    })
  }
  range.onchange = update
  threshold.onchange = update
  update()
}

function renderTable(rows) {
  const fields = [
    ['步长（µs）', 'timestep_us'], ['负载（Ω）', 'load_ohm'], ['基波（V RMS）', 'V1_Vrms', v => v.toFixed(7)],
    ...orders.flatMap(order => [[`H${order} 实部（ppm）`, `H${order}_real_rel`, v => (v * ppm).toPrecision(6)],
      [`H${order} 虚部（ppm）`, `H${order}_imag_rel`, v => (v * ppm).toPrecision(6)],
      [`H${order} 相位（°）`, `H${order}_phase_deg`, v => v.toFixed(4)]])]
  const wrapper = document.createElement('div')
  wrapper.className = 'table-scroll'
  wrapper.tabIndex = 0
  const table = document.createElement('table')
  const head = table.createTHead().insertRow()
  for (const [label] of fields) {
    const th = document.createElement('th')
    th.scope = 'col'
    th.textContent = label
    head.append(th)
  }
  const body = table.createTBody()
  for (const row of rows) {
    const tr = body.insertRow()
    for (const [, key, format = String] of fields) tr.insertCell().textContent = format(row[key])
  }
  wrapper.append(table)
  const details = byId('coefficients')
  details.querySelector('.table-scroll')?.remove()
  details.append(wrapper)
}

function renderPhase(rows) {
  const steps = [...new Set(rows.map(row => row.timestep_us))].sort((a, b) => b - a)
  const finest = steps.at(-1)
  const reference = rows.filter(row => row.timestep_us === finest)
  for (const order of orders) {
    const series = voltages.map((voltage, i) => ({...line(byVoltage(reference, voltage), volts(voltage), colors[i],
      row => row.load_ohm, row => row[`H${order}_dBc`]), markMinimum: true}))
    addChart(byId('phase-charts'), `H${order} 幅度（dBc，${finest} µs），空心环标出已扫最小值`, series, loadAxis)
  }
  let disconnect = []
  function update() {
    disconnect.forEach(fn => fn())
    disconnect = []
    const voltage = Number(byId('phase-target').value)
    const selected = byVoltage(rows, voltage)
    const current = byVoltage(reference, voltage)
    const detail = byId('phase-detail')
    const convergence = byId('convergence-charts')
    detail.replaceChildren()
    convergence.replaceChildren()
    const resistance = row => row.load_ohm
    const at = new Map(selected.map(row => [`${row.timestep_us},${row.load_ohm}`, row]))
    for (const order of orders) {
      const components = ['实部', '虚部'].map((label, i) => line(current, label, colors[i], resistance,
        row => ppm * coefficient(row, order)[i]))
      disconnect.push(addChart(detail, `H${order} 有符号分量（ppm，${finest} µs）`, components, loadAxis))
      const phases = [{...line(current, '相对基波', colors[0], resistance, row => row[`H${order}_phase_deg`]),
        breakJump: 180}]
      disconnect.push(addChart(detail, `H${order} 相对相位（°，−180 至 180）`, phases, loadAxis))
      const differences = steps.slice(1).map((finer, i) => {
        const coarse = steps[i]
        return line(current, `${coarse} → ${finer} µs`, colors[i % colors.length], resistance, row => {
          const a = coefficient(at.get(`${coarse},${row.load_ohm}`), order)
          const b = coefficient(at.get(`${finer},${row.load_ohm}`), order)
          return ppm * Math.hypot(a[0] - b[0], a[1] - b[1])
        })
      })
      const positive = differences.every(series => series.points.every(([, value]) => value > 0))
      disconnect.push(addChart(convergence, `H${order} 相邻步长复系数差 |ΔC|（ppm）`, differences, loadAxis, positive))
    }
    renderTable(selected)
  }
  byId('phase-target').onchange = update
  update()
}

const datasets = await Promise.allSettled([
  readCsv('/experiment04d3plus-circuitjs.csv').then(renderPhase),
  readCsv('/experiment04d3-circuitjs.csv').then(renderOriginal),
])
if (datasets.some(result => result.status === 'rejected')) {
  byId('chart-status').textContent = '有些图表无法读取，请检查扫描 CSV。'
  for (const result of datasets) if (result.status === 'rejected') console.error(result.reason)
}
