const colors = ['#006962', '#97510a', '#5451a3']
const feedCharts = [
  {title: '静态功耗（W）', fields: [['idle_W', '零交流驱动']]},
  {title: '总谐波失真（%）', fields: [['THD_H2_H10_pct']], group: 'input_peak_V'},
  {title: '负载基波（V RMS）', fields: [['load_H1_Vrms']], group: 'input_peak_V'},
  {title: '缓冲管平均基极电流（µA）', fields: [['driver_base_uA']], group: 'input_peak_V'},
  {title: '功率管平均基极电流（µA）', fields: [['power_base_uA']], group: 'input_peak_V'},
]
const emitterCharts = [
  {title: '12 V 静态功耗（mW）', fields: [
    ['total_12V_W', '总功耗'], ['collector_W', '集电极'], ['bias_feed_W', '偏置支路'],
  ], scale: 1000},
  {title: '二极管正向压降（V）', fields: [['diode_forward_V', '1N4148']]},
]

const distortionCharts = [
  {title: '负载基波 V₁（V RMS）', fields: [['V1_Vrms']], group: 'input_peak_V'},
  {title: '二次谐波 H₂（dBc）', fields: [['H2_dBc']], group: 'input_peak_V'},
  {title: '三次谐波 H₃（dBc）', fields: [['H3_dBc']], group: 'input_peak_V'},
  {title: '五次谐波 H₅（dBc）', fields: [['H5_dBc']], group: 'input_peak_V'},
  {title: '总谐波失真 H₂–H₁₀（%）', fields: [['THD_H2_H10_pct']], group: 'input_peak_V'},
]
const amplitudeDistortionCharts = distortionCharts.map(spec => ({
  ...spec, group: 'load_ohm', groupUnit: 'Ω',
  markMinimum: spec.fields[0][0] === 'THD_H2_H10_pct',
}))
const efficiencyCharts = [
  {title: '平均功率（W）', fields: [['load_W', '负载 Pₗ'], ['supply_12V_W', '12 V 电源 Pᴅᴄ']]},
  {title: '功率效率 η（%）', fields: [['efficiency', 'η']], scale: 100},
]
const outputResistanceCharts = [
  {title: '等效输出阻抗（Ω）', fields: [
    ['Rout_open_ohm', '以实测开路为参考'], ['Rout_1k_ohm', '以 1 kΩ 为参考'],
  ]},
]
const loadCharts = [
  {title: '输出电压（V RMS）', fields: [['V1_Vrms', '基波 V₁'], ['output_Vrms', '总有效值']]},
  {title: '负载峰值电流（A）', fields: [['load_Ipk_A', 'Iₚₖ']]},
  {title: '电压保持率 Kₗ（%）', fields: [['voltage_retention', 'Kₗ']], scale: 100},
]

function seriesFor(spec, rows, xKey) {
  const series = new Map()
  for (const row of rows) {
    const x = row[xKey]
    if (!Number.isFinite(x) || x <= 0) continue
    for (const [key, label] of spec.fields) {
      const y = row[key]
      const group = row[spec.group]
      if (!Number.isFinite(y) || (spec.group && !Number.isFinite(group))) continue
      const name = spec.group ? `${group} ${spec.groupUnit ?? 'V 峰值'}` : label
      if (!series.has(name)) series.set(name, new Map())
      const values = series.get(name)
      if (!values.has(x)) values.set(x, y * (spec.scale ?? 1))
    }
  }
  return [...series].map(([name, values], index) => ({
    name, color: colors[index % colors.length],
    points: [...values].sort(([a], [b]) => a - b),
    markMinimum: spec.markMinimum,
  }))
}

function draw(canvas, series, axis, logY = false) {
  const width = canvas.clientWidth
  const height = canvas.clientHeight
  if (!width || !height) return
  const ratio = window.devicePixelRatio || 1
  canvas.width = Math.round(width * ratio)
  canvas.height = Math.round(height * ratio)
  const ctx = canvas.getContext('2d')
  ctx.scale(ratio, ratio)
  ctx.font = '11px system-ui'
  const points = series.flatMap(line => line.points)
  const xValues = [...new Set(points.map(([x]) => x))].sort((a, b) => a - b)
  const xMin = xValues[0]
  const xMax = xValues.at(-1)
  const yValues = points.map(([, y]) => y)
  const dataMin = Math.min(...yValues)
  const dataMax = Math.max(...yValues)
  const useLogY = logY && dataMin > 0
  const scaleY = useLogY ? Math.log10 : value => value
  const min = scaleY(dataMin)
  const max = scaleY(dataMax)
  const yPadding = (max - min || Math.abs(max) || 1) * .08
  const yMin = useLogY || dataMin < 0 ? min - yPadding : Math.max(0, min - yPadding)
  const yMax = max + yPadding
  const format = value => Number(value.toPrecision(4)).toString()
  const decades = useLogY ? Math.max(0, Math.floor(yMax) - Math.ceil(yMin) + 1) : 0
  const yTicks = decades >= 2 && decades <= 8
    ? Array.from({length: decades}, (_, i) => Math.ceil(yMin) + i)
    : Array.from({length: 5}, (_, i) => yMin + (yMax - yMin) * i / 4)
  const tickLabel = value => format(useLogY ? 10 ** value : value)
  const left = Math.max(...yTicks.map(value => ctx.measureText(tickLabel(value)).width)) + 12
  const right = width - 22
  const top = 12
  const bottom = height - 38
  const transform = axis.log ? Math.log10 : value => value
  const xAt = x => xMin === xMax ? (left + right) / 2
    : left + (right - left) * (transform(x) - transform(xMin)) / (transform(xMax) - transform(xMin))
  const scaledYAt = y => bottom - (bottom - top) * (y - yMin) / (yMax - yMin)
  const yAt = y => scaledYAt(scaleY(y))

  ctx.lineWidth = 1
  ctx.strokeStyle = '#d5e1e2'
  ctx.fillStyle = '#415d6c'
  ctx.textAlign = 'right'
  ctx.textBaseline = 'middle'
  for (const value of yTicks) {
    const y = scaledYAt(value)
    ctx.beginPath()
    ctx.moveTo(left, y)
    ctx.lineTo(right, y)
    ctx.stroke()
    ctx.fillText(tickLabel(value), left - 6, y)
  }
  if (!useLogY && yMin < 0 && yMax > 0) {
    ctx.strokeStyle = '#91a4ad'
    ctx.beginPath()
    ctx.moveTo(left, yAt(0))
    ctx.lineTo(right, yAt(0))
    ctx.stroke()
  }
  ctx.textAlign = 'center'
  let last = -Infinity
  for (const value of xValues) {
    const x = xAt(value)
    if (x - last < 46 || (value !== xMax && xAt(xMax) - x < 46)) continue
    ctx.fillText(format(value), x, bottom + 12)
    last = x
  }
  ctx.fillText(axis.label, (left + right) / 2, height - 8)
  for (const line of series) {
    ctx.strokeStyle = line.color
    ctx.fillStyle = line.color
    ctx.lineWidth = 2
    ctx.beginPath()
    line.points.forEach(([x, y], index) => {
      const continuous = index && (!line.breakJump || Math.abs(y - line.points[index - 1][1]) <= line.breakJump)
      if (continuous) ctx.lineTo(xAt(x), yAt(y))
      else ctx.moveTo(xAt(x), yAt(y))
    })
    ctx.stroke()
    for (const [x, y] of line.points) {
      ctx.beginPath()
      ctx.arc(xAt(x), yAt(y), 2.5, 0, 2 * Math.PI)
      ctx.fill()
    }
    const marked = line.markMinimum
      ? [line.points.reduce((lowest, point) => point[1] < lowest[1] ? point : lowest)]
      : line.marks ?? []
    for (const [x, y] of marked) {
      ctx.beginPath()
      ctx.arc(xAt(x), yAt(y), 5, 0, 2 * Math.PI)
      ctx.fillStyle = '#fff'
      ctx.fill()
      ctx.stroke()
    }
  }
}

export function addChart(container, title, series, axis, logY = false) {
  const figure = document.createElement('figure')
  const caption = document.createElement('figcaption')
  caption.textContent = title + (logY ? ' · 对数纵轴' : '')
  const canvas = document.createElement('canvas')
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', `${title}随${axis.label}变化。数值见同页表格或原始数据。`)
  figure.append(caption, canvas)
  if (series.length > 1) {
    const legend = document.createElement('ul')
    legend.className = 'chart-legend'
    for (const line of series) {
      const item = document.createElement('li')
      const swatch = document.createElement('span')
      swatch.style.backgroundColor = line.color
      item.append(swatch, line.name)
      legend.append(item)
    }
    figure.append(legend)
  }
  container.append(figure)
  const observer = new ResizeObserver(() => draw(canvas, series, axis, logY))
  observer.observe(canvas)
  return () => observer.disconnect()
}

const table = document.querySelector('.result-layout table')
const container = document.querySelector('.result-charts')
if (table && container) {
  const headers = Array.from(table.tHead.rows[0].cells, cell => cell.textContent)
  const rows = Array.from(table.tBodies[0].rows, row =>
    Object.fromEntries(Array.from(row.cells, (cell, i) => [
      headers[i], cell.textContent.trim() ? Number(cell.textContent) : NaN,
    ])))
  const loadAxis = {label: '负载电阻（Ω，对数轴）', log: true}
  const activeLoadCharts = headers.includes('H3_dBc') ? distortionCharts
    : headers.includes('efficiency') ? efficiencyCharts
    : headers.includes('Rout_open_ohm') ? outputResistanceCharts : loadCharts
  const amplitudeSweep = container.hasAttribute('data-amplitude-sweep')
  const configurations = [
    ['input_peak_V', {label: '每路输入峰值（V，对数轴）', log: true}, amplitudeDistortionCharts, amplitudeSweep],
    ['load_ohm', loadAxis, activeLoadCharts],
    ['feed_ohm', {label: '每只馈电电阻（Ω，对数轴）', log: true}, feedCharts],
    ['emitter_ohm', {label: '每只发射极电阻（Ω）'}, emitterCharts],
  ]
  const configuration = configurations.find(([key, , , enabled = true]) => enabled && headers.includes(key))
  if (configuration) {
    const [xKey, axis, specs] = configuration
    for (const spec of specs) {
      const series = seriesFor(spec, rows, xKey)
      if (!series.length) continue
      const logY = spec.markMinimum && series.every(line => line.points.every(([, y]) => y > 0))
      addChart(container, spec.title, series, axis, logY)
    }
    container.hidden = !container.children.length
  }
}
