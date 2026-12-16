"""Render the lab's Markdown notes and CSV results on request."""
import csv
from html import escape
import re
from urllib.parse import quote, urlsplit

RESULT_NAMES = {
    'experiment04e1-circuitjs.csv': '04E-1 · 差模电压增益等值线',
    'experiment04d3plus-circuitjs.csv': '04D-3+ : Harmonic Phase & Cancellation',
    'experiment04d3-circuitjs.csv': '04D-3 · 等电压多电流扫描',
    'experiment04d2-circuitjs.csv': '04D-2 · 幅值域失真辨识',
    'experiment04d1-circuitjs.csv': '04D-1 · 固定幅值带载失真',
    'experiment04c-circuitjs.csv': '04C · 功率效率',
    'experiment04b.csv': '04B · 输出阻抗评估',
    'experiment04a-circuitjs.csv': '04A · 静态负载调整率',
    'experiment03b-circuitjs.csv': '03B · 缓冲电路仿真',
    'experiment03-circuitjs.csv': '03 · CircuitJS 仿真',
    'experiment03.csv': '03 · 模型扫描',
    'dc-estimates.csv': '静态功耗 · 直流估算',
}
INLINE = re.compile(r'`([^`]+)`|\[([^\]]+)\]\(([^)]+)\)')


def inline(text):
    parts = []
    end = 0
    for match in INLINE.finditer(text):
        parts.append(escape(text[end:match.start()]))
        code, label, target = match.groups()
        if code is not None:
            parts.append(f'<code>{escape(code)}</code>')
        else:
            url = urlsplit(target)
            if url.scheme in ('http', 'https') or (not url.scheme and not url.netloc):
                destination = target
                if not url.scheme and url.path.endswith('.csv'):
                    destination = '/results/' + quote(url.path, safe='')
                parts.append(f'<a href="{escape(destination)}">{escape(label)}</a>')
            else:
                parts.append(escape(label))
        end = match.end()
    parts.append(escape(text[end:]))
    return ''.join(parts)


def table(headers, rows, cell):
    head = ''.join(f'<th scope="col">{cell(value)}</th>' for value in headers)
    body = ''.join('<tr>' + ''.join(f'<td>{cell(value)}</td>' for value in row) + '</tr>'
                   for row in rows)
    return (f'<div class="table-scroll" tabindex="0"><table><thead><tr>{head}</tr>'
            f'</thead><tbody>{body}</tbody></table></div>')


def notes(text):
    html = []
    for block in re.split(r'\n\s*\n', text.strip()):
        lines = block.splitlines()
        if len(lines) >= 2 and all(line.startswith('|') for line in lines):
            rows = [[value.strip() for value in line.strip('|').split('|')] for line in lines]
            html.append(table(rows[0], rows[2:], inline))
            continue
        if block.startswith('# '):
            html.append(f'<h2>{inline(block[2:])}</h2>')
        elif block.startswith('## '):
            html.append(f'<h2>{inline(block[3:])}</h2>')
        else:
            html.append(f'<p>{inline(" ".join(lines))}</p>')
    return ''.join(html)


def csv_files(root):
    return {file.name: file for file in sorted(root.glob('*.csv'))
            if file.is_file() and file.resolve().parent == root and not file.name.startswith('.')}


def home(root):
    template = (root / 'index.html').read_text(encoding='utf-8')
    dashboards = {'experiment04d3plus-circuitjs.csv': '/04d3plus.html', 'experiment04e1-circuitjs.csv': '/04e1.html'}
    links = []
    for name in csv_files(root):
        title = escape(RESULT_NAMES.get(name, name))
        destination = dashboards.get(name, f'/results/{quote(name, safe="")}')
        links.append(f'<li><a href="{destination}">{title}</a></li>')
    progress = notes((root / '工作进度.md').read_text(encoding='utf-8'))
    return template.replace('{{results}}', ''.join(links)).replace('{{progress}}', progress)


def detail(title, body):
    title = escape(title)
    return (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title} · BTL 实验台</title><link rel="stylesheet" href="/overview.css">'
            f'</head><body><main><header><a href="/">返回实验台</a><h1>{title}</h1></header>'
            f'<article>{body}</article></main></body></html>')


def results(root, name):
    file = csv_files(root).get(name)
    if file is None:
        raise FileNotFoundError
    amplitude_sweep = name == 'experiment04d2-circuitjs.csv'
    minima = {}
    with file.open(encoding='utf-8-sig', newline='') as stream:
        rows = csv.reader(stream)
        headers = next(rows, [])
        if amplitude_sweep:
            points = list(rows)
            for values in points:
                point = dict(zip(headers, values))
                resistance = float(point['load_ohm'])
                amplitude = float(point['input_peak_V'])
                thd = float(point['THD_H2_H10_pct'])
                if thd < minima.get(resistance, (float('inf'), 0))[0]:
                    minima[resistance] = (thd, amplitude)
            rows = iter(points)
        load_sweep = 'load_ohm' in headers
        if load_sweep:
            index = headers.index('load_ohm')
            rows = ([*row[:index], '开路（∞）', *row[index+1:]]
                    if row[index:index+1] == ['open'] else row for row in rows)
        data = table(headers, rows, escape) if headers else '<p>暂无数据。</p>'
    download = f'<p><a href="/{quote(name, safe="")}" download>下载 CSV</a></p>'
    if name == 'experiment04e1-circuitjs.csv':
        return detail(RESULT_NAMES[name], download + '<p><a href="/04e1.html">打开增益和预测误差等值线</a></p>' + data)
    if name == 'experiment04d3plus-circuitjs.csv':
        return detail(RESULT_NAMES[name], download + '<p><a href="/04d3plus.html">打开相位和收敛图</a></p>' + data)
    if name == 'experiment04d3-circuitjs.csv':
        return detail(RESULT_NAMES[name], download +
                      '<p><a href="/04d3plus.html#d3-original">在网页查看 D3-01 至 D3-06</a> · '
                      '<a href="/04d3.html">重新扫描</a></p>'
                      '<p>依照负载从小到大排列。每只输出管的静态集电极电流约 23.803 mA。'
                      'D3-03 将三档输出电压的 THD 放在同一对数电流轴上。</p>' + data)
    note = ''
    if 'Rout_open_ohm' in headers:
        note = ('<p>从 04A 的 100 Hz 基波计算。以实测开路为主参考，'
                '1 kΩ 参考用于比较近似误差。</p><p><a href="/experiment04b.png">打开独立图</a></p>')
    elif amplitude_sweep:
        items = ''.join(f'<li>{resistance:g} Ω · {amplitude:g} V 峰值 · THD {thd:.5g}%</li>'
                        for resistance, (thd, amplitude) in sorted(minima.items()))
        note = ('<h2>各负载已扫点中的最低 THD</h2>'
                f'<ul>{items}</ul><p>输入幅值采用对数轴，各色曲线对应不同负载。'
                'THD 图的空心标记为该负载的最低测点。</p>')
    elif 'H3_dBc' in headers:
        note = ('<p>各测点以自身 100 Hz 基波为 0 dBc，THD 包含二至十次谐波。'
                '开路单独列在表里，曲线采用对数负载轴。对称仿真的 H₂ 接近数值残差。</p>')
    elif 'efficiency' in headers:
        note = ('<p>η 以 12 V 电源平均输入功率为分母，CSV 中存为比值，图中显示为百分比。'
                '开路单独列在表里。</p>')
    elif load_sweep:
        note = '<p>开路用于归一化 Kₗ，单独列在表里。曲线只标有限负载。</p>'
    chart_mode = ' data-amplitude-sweep' if amplitude_sweep else ''
    content = (f'{download}{note}<div class="result-layout"><div>{data}</div>'
               f'<section class="result-charts" aria-label="结果折线图"{chart_mode} hidden></section></div>'
               '<script type="module" src="/result-charts.mjs"></script>')
    return detail(RESULT_NAMES.get(name, name), content)
