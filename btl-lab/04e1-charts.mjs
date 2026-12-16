const el = id => document.getElementById(id)
const gainColors = [[.13, .25, .43], [.14, .47, .58], [.38, .69, .65], [.91, .95, .78]]
const errorColors = [[.16, .38, .69], [.54, .73, .89], [.97, .97, .94], [.94, .61, .43], [.68, .23, .16]]

function parseCsv(text) {
  const [head, ...lines] = text.trim().split(/\r?\n/)
  const keys = head.split(',')
  return lines.map(line => Object.fromEntries(line.split(',').map((value, i) => [keys[i], Number(value)])))
}

function bracket(axis, value) {
  const right = axis.findIndex(node => node > value)
  const i = right < 0 ? axis.length - 2 : Math.max(0, right - 1)
  return [i, Math.max(0, Math.min(1, (value - axis[i]) / (axis[i + 1] - axis[i])))]
}

function color(value, [min, max], colors) {
  const index = Math.max(0, Math.min(1, (value - min) / (max - min))) * (colors.length - 1)
  const low = Math.min(colors.length - 2, Math.floor(index))
  const f = index - low
  return colors[low].map((channel, i) => 255 * (channel + (colors[low + 1][i] - channel) * f))
}

// Each log-coordinate grid cell uses the same two triangles for the color and contours.
function background(width, height, x, y, z, range, colors) {
  const layer = document.createElement('canvas')
  layer.width = width
  layer.height = height
  const output = layer.getContext('2d')
  const image = output.createImageData(width, height)
  const columns = Array.from({length: width}, (_, p) => bracket(x, x[0] + p / (width - 1) * (x.at(-1) - x[0])))
  for (let p = 0; p < height; p++) {
    const [j, v] = bracket(y, y.at(-1) - p / (height - 1) * (y.at(-1) - y[0]))
    for (let q = 0; q < width; q++) {
      const [i, u] = columns[q]
      const a = z[j][i], b = z[j][i + 1], c = z[j + 1][i], d = z[j + 1][i + 1]
      const value = u >= v ? a + u * (b - a) + v * (d - b) : a + u * (d - c) + v * (c - a)
      const offset = 4 * (p * width + q)
      image.data.set(color(value, range, colors), offset)
      image.data[offset + 3] = 255
    }
  }
  output.putImageData(image, 0, 0)
  return layer
}

function isoline(triangle, level) {
  const crossings = []
  for (let i = 0; i < 3; i++) {
    const [x1, y1, z1] = triangle[i]
    const [x2, y2, z2] = triangle[(i + 1) % 3]
    if ((z1 >= level) === (z2 >= level)) continue
    const at = (level - z1) / (z2 - z1)
    crossings.push([x1 + at * (x2 - x1), y1 + at * (y2 - y1)])
  }
  return crossings
}

function drawContours(ctx, plot, triangles, levels, format) {
  ctx.font = '600 11px system-ui'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  const labels = []
  levels.forEach((level, i) => {
    const segments = triangles.map(triangle => isoline(triangle, level)).filter(segment => segment.length === 2)
    ctx.beginPath()
    for (const [[x1, y1], [x2, y2]] of segments) {
      ctx.moveTo(x1, y1)
      ctx.lineTo(x2, y2)
    }
    ctx.strokeStyle = 'rgba(255,255,255,.36)'
    ctx.lineWidth = 2.8
    ctx.stroke()
    ctx.strokeStyle = 'rgba(23, 52, 73, .72)'
    ctx.lineWidth = level === 0 ? 2 : 1.1
    ctx.stroke()
    const label = format(level)
    const width = ctx.measureText(label).width + 8
    const preferredY = plot.top + plot.height * (.3 + (i % 3) * .19)
    const candidates = segments.map(([[x1, y1], [x2, y2]]) => [(x1 + x2) / 2, (y1 + y2) / 2])
      .filter(([x, y]) => x - width / 2 >= plot.left && x + width / 2 <= plot.right &&
        y >= plot.top + 9 && y <= plot.bottom - 9 &&
        labels.every(([a, b, w]) => Math.abs(a - x) > (w + width) / 2 + 3 || Math.abs(b - y) > 15))
      .sort((a, b) => Math.abs(a[1] - preferredY) - Math.abs(b[1] - preferredY))
    if (!candidates.length) return
    const [x, y] = candidates[0]
    labels.push([x, y, width])
    ctx.fillStyle = 'rgba(255,255,255,.94)'
    ctx.fillRect(x - width / 2, y - 8, width, 16)
    ctx.fillStyle = '#173449'
    ctx.fillText(label, x, y)
  })
}

function draw(canvas, plot, grid, spec, selected, layer) {
  const {width, height, left, right, top, bottom, xAt, yAt} = plot
  const ctx = canvas.getContext('2d')
  const dpr = window.devicePixelRatio || 1
  canvas.width = Math.round(canvas.clientWidth * dpr)
  canvas.height = Math.round(canvas.clientHeight * dpr)
  ctx.scale(dpr, dpr)
  const {loads, amplitudes, z} = grid
  ctx.drawImage(layer, left, top)
  const triangles = []
  for (let j = 0; j < amplitudes.length - 1; j++) {
    const y1 = yAt(amplitudes[j]), y2 = yAt(amplitudes[j + 1])
    for (let i = 0; i < loads.length - 1; i++) {
      const x1 = xAt(loads[i]), x2 = xAt(loads[i + 1])
      const a = [x1, y1, z[j][i]], d = [x2, y2, z[j + 1][i + 1]]
      triangles.push([a, [x2, y1, z[j][i + 1]], d], [a, d, [x1, y2, z[j + 1][i]]])
    }
  }
  drawContours(ctx, plot, triangles, spec.levels, spec.format)
  for (const load of loads) {
    for (const amplitude of amplitudes) {
      ctx.beginPath()
      ctx.arc(xAt(load), yAt(amplitude), 1.65, 0, 2 * Math.PI)
      ctx.fillStyle = 'rgba(23, 52, 73, .65)'
      ctx.fill()
    }
  }
  if (selected) {
    ctx.beginPath()
    ctx.arc(xAt(loads[selected.i]), yAt(amplitudes[selected.j]), 4, 0, 2 * Math.PI)
    ctx.strokeStyle = '#173449'
    ctx.lineWidth = 3
    ctx.stroke()
    ctx.strokeStyle = 'white'
    ctx.lineWidth = 1.4
    ctx.stroke()
  }
  ctx.font = '11px system-ui'
  ctx.textBaseline = 'middle'
  ctx.fillStyle = '#173449'
  ctx.strokeStyle = '#52636a'
  ctx.lineWidth = 1
  ctx.strokeRect(left, top, width, height)
  ctx.textAlign = 'center'
  let last = -Infinity
  for (const load of loads) {
    const x = xAt(load)
    if (x - last < 30 || (load !== loads.at(-1) && right - x < 30)) continue
    ctx.fillText(load, x, bottom + 11)
    last = x
  }
  ctx.fillText('负载阻抗（Ω，对数轴）', (left + right) / 2, bottom + 31)
  ctx.textAlign = 'right'
  last = Infinity
  for (const amplitude of amplitudes) {
    const y = yAt(amplitude)
    if (last - y < 19 || (amplitude !== amplitudes.at(-1) && y - top < 19)) continue
    ctx.fillText(amplitude, left - 6, y)
    last = y
  }
  ctx.save()
  ctx.translate(10, (top + bottom) / 2)
  ctx.rotate(-Math.PI / 2)
  ctx.textAlign = 'center'
  ctx.fillText('单路输入（V 峰值，对数轴）', 0, 0)
  ctx.restore()
  const bar = ctx.createLinearGradient(left, 0, right, 0)
  spec.colors.forEach((rgb, i) => bar.addColorStop(i / (spec.colors.length - 1), `rgb(${rgb.map(c => 255 * c).join(',')})`))
  ctx.fillStyle = bar
  ctx.fillRect(left, bottom + 49, width, 8)
  ctx.fillStyle = '#173449'
  ctx.textAlign = 'left'
  ctx.fillText(spec.format(spec.range[0]), left, bottom + 69)
  ctx.textAlign = 'right'
  ctx.fillText(spec.format(spec.range[1]), right, bottom + 69)
}

function figure(container, spec, loads, amplitudes, points) {
  const figure = document.createElement('figure')
  const caption = document.createElement('figcaption')
  caption.textContent = spec.title
  const canvas = document.createElement('canvas')
  canvas.tabIndex = 0
  canvas.setAttribute('aria-label', `${spec.title}。方向键选择测点。`)
  const readout = document.createElement('output')
  readout.textContent = '移动指针或使用方向键读取测点。'
  figure.append(caption, canvas, readout)
  container.append(figure)
  const z = amplitudes.map(amplitude => loads.map(load => spec.value(points.get(`${load},${amplitude}`))))
  let plot, selected, layer
  function paint() {
    const left = 57, top = 14
    const width = canvas.clientWidth - left - 20, height = canvas.clientHeight - top - 84
    if (width < 2 || height < 2) return
    if (width !== plot?.width || height !== plot?.height) {
      layer = background(width, height, loads.map(Math.log10), amplitudes.map(Math.log10), z, spec.range, spec.colors)
    }
    const at = (value, values) => Math.log10(value / values[0]) / Math.log10(values.at(-1) / values[0])
    plot = {left, top, width, height, right: left + width, bottom: top + height,
      xAt: value => left + width * at(value, loads), yAt: value => top + height * (1 - at(value, amplitudes))}
    draw(canvas, plot, {loads, amplitudes, z}, spec, selected, layer)
  }
  function select(i, j) {
    i = Math.max(0, Math.min(loads.length - 1, i))
    j = Math.max(0, Math.min(amplitudes.length - 1, j))
    if (selected?.i === i && selected?.j === j) return
    selected = {i, j}
    readout.textContent = `${loads[i]} Ω · ${amplitudes[j]} V 峰值 · ${spec.format(z[j][i], 3)}`
    paint()
  }
  const closest = (nodes, map, pos) => nodes.reduce((best, value, i) =>
    Math.abs(map(value) - pos) < Math.abs(map(nodes[best]) - pos) ? i : best, 0)
  canvas.addEventListener('pointermove', ({offsetX, offsetY}) => {
    if (!plot || offsetX < plot.left || offsetX > plot.right || offsetY < plot.top || offsetY > plot.bottom) return
    select(closest(loads, plot.xAt, offsetX), closest(amplitudes, plot.yAt, offsetY))
  })
  canvas.addEventListener('keydown', event => {
    const direction = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowDown: [0, -1], ArrowUp: [0, 1]}[event.key]
    if (!direction) return
    event.preventDefault()
    select((selected?.i ?? 0) + direction[0], (selected?.j ?? 0) + direction[1])
  })
  new ResizeObserver(paint).observe(canvas)
}

function minimaxResistance(points) {
  // With relative error <= e, each point gives an interval of feasible series resistances.
  const bounds = e => [Math.max(0, ...points.map(p => p.load_ohm * (1 / (p.measured * (1 + e)) - 1))),
    Math.min(...points.map(p => p.load_ohm * (1 / (p.measured * (1 - e)) - 1)))]
  let low = 0, high = 1
  for (let iteration = 0; iteration < 48; iteration++) {
    const middle = (low + high) / 2
    const [min, max] = bounds(middle)
    if (min <= max) high = middle
    else low = middle
  }
  return {resistance: bounds(high)[0], error: high}
}

function summarize(container, points, reference) {
  const worst = points.reduce((a, b) => Math.abs(a.error) > Math.abs(b.error) ? a : b)
  const rms = Math.sqrt(points.reduce((acc, p) => acc + p.error ** 2, 0) / points.length)
  const {resistance, error} = minimaxResistance(points)
  const range = points.map(p => p.load_ohm * (1 / p.measured - 1))
  const light = Math.max(...points.filter(p => p.load_ohm >= 22).map(p => Math.abs(p.error)))
  const linearSource = Math.max(...points.filter(p => p.load_ohm >= 22).map(p =>
    Math.abs(100 * (Math.SQRT2 * .97 * p.input_peak_per_leg_V * p.G_d / p.load_voltage_100Hz_Vrms - 1))))
  const heading = document.createElement('h2')
  heading.textContent = '固定输出电阻的预测误差'
  const text = [
    `取 04B 轻载参考 Rₒᵤₜ = ${reference.rout_ohm} Ω。对纯电阻负载，G_d = R_L/(R_L + Rₒᵤₜ)，因此模型等值线只随负载变化。另测 12 个开路基波，用 Vₒ꜀ × G_d 预测负载基波。`,
    `固定电阻的全表 RMS 相对误差为 ${rms.toFixed(2)}%，最大绝对误差 ${Math.abs(worst.error).toFixed(2)}%（${worst.load_ohm} Ω、${worst.input_peak_per_leg_V} V 峰值）。22–150 Ω 的已测点最大误差为 ${light.toFixed(2)}%。在该组负载下，进一步把开路源近似为差模输入基波 RMS 的 0.97 倍，最大误差为 ${linearSource.toFixed(2)}%。`,
    `由各实测点反算的 Rₒᵤₜ 范围为 ${Math.min(...range).toFixed(3)}–${Math.max(...range).toFixed(3)} Ω。即使用整张表优化一个常数，使最大绝对误差最小，Rₒᵤₜ = ${resistance.toFixed(3)} Ω 时仍有 ${(100 * error).toFixed(2)}% 的最大误差。`,
  ]
  container.append(heading, ...text.map(value => {
    const p = document.createElement('p')
    p.textContent = value
    return p
  }))
}

try {
  const [data, settings] = await Promise.all(['/experiment04e1-circuitjs.csv', '/experiment04e1-reference.json'].map(async path => {
    const response = await fetch(path)
    if (!response.ok) throw Error('无法读取已保存的扫描数据')
    return response
  }))
  const rows = parseCsv(await data.text())
  const reference = await settings.json()
  const open = new Map(reference.open_circuit)
  const points = new Map()
  for (const row of rows) {
    const measured = row.load_voltage_100Hz_Vrms / open.get(row.input_peak_per_leg_V)
    const error = 100 * (row.G_d / measured - 1)
    points.set(`${row.load_ohm},${row.input_peak_per_leg_V}`, {...row, measured, error})
  }
  const samples = [...points.values()]
  const loads = [...new Set(samples.map(p => p.load_ohm))].sort((a, b) => a - b)
  const amplitudes = [...new Set(samples.map(p => p.input_peak_per_leg_V))].sort((a, b) => a - b)
  if (loads.length < 2 || amplitudes.length < 2 || loads.length * amplitudes.length !== samples.length ||
      samples.some(p => !Number.isFinite(p.error))) throw Error('扫描表或开路参考不完整')
  summarize(el('findings'), samples, reference)
  const format = (value, digits = 0) => `${value.toFixed(digits)}%`
  const gain = {range: [20, 100], levels: [25, 40, 55, 70, 80, 90, 95], colors: gainColors, format}
  const limit = Math.ceil(Math.max(...samples.map(p => Math.abs(p.error))) / 5) * 5 || 5
  const plots = [
    {...gain, title: '固定 Rₒᵤₜ 的 G_d（%）', value: p => 100 * p.G_d},
    {...gain, title: '实测传递比 V_L / Vₒ꜀（%）', value: p => 100 * p.measured},
    {range: [-limit, limit], levels: [-20, -15, -10, -5, -2, 0, 2, 5, 10, 15, 20], colors: errorColors,
      title: '固定 Rₒᵤₜ 的相对预测误差（%）', value: p => p.error, format},
  ]
  plots.forEach(spec => figure(el('contours'), spec, loads, amplitudes, points))
} catch (error) {
  el('chart-status').textContent = error.message
  console.error(error)
}
