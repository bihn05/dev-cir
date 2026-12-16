"""Render the six 04D-3 figures as a vector PDF (requires ReportLab)."""

import csv
from math import ceil, floor, log10
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.charts.axes import LogXValueAxis, LogYValueAxis
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Circle, Drawing, Group, Line, Rect, String
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib.colors import HexColor, white
from reportlab.pdfgen.canvas import Canvas


ROOT = Path(__file__).resolve().parent
INK = HexColor('#142637')
MUTED = HexColor('#46576a')
GRID = HexColor('#dce4eb')
COLORS = tuple(map(HexColor, ('#1266a8', '#aa411b', '#00785e')))
TARGETS = (.1, .5, 1.)


def overlap_pct(row, threshold):
    return 50 * sum(row[f'overlap_{side}_{threshold}pct_IQ_fraction'] for side in ('left', 'right'))


PANELS = (
    ('Third harmonic', 'H3 (dBc)', lambda r: r['H3_dBc'], False, False),
    ('Fifth harmonic', 'H5 (dBc)', lambda r: r['H5_dBc'], False, False),
    ('Total harmonic distortion', 'THD H2–H10 (%)', lambda r: r['THD_H2_H10_pct'], True, True),
    ('Differential voltage gain', 'Voltage gain (dB)', lambda r: 20 * log10(r['voltage_gain_V_per_V']), False, False),
    ('Output-transistor base bias spread', 'Mean base-to-base ripple (mVpp)',
     lambda r: 500 * (r['base_spread_left_Vpp'] + r['base_spread_right_Vpp']), False, True),
    ('Simultaneous conduction', 'Mean bridge-leg overlap (%)',
     lambda r: overlap_pct(r, 1), False, True),
)


def series(rows, metric):
    return [sorted((1000 * row['load_Irms_A'], metric(row), row['load_ohm'])
                   for row in rows if row['target_output_Vrms'] == target) for target in TARGETS]


def add_plot(drawing, groups, bounds, label, log_x, log_y, x_limit=None):
    chart = LinePlot()
    chart.x, chart.y, chart.width, chart.height = bounds
    data = [[(x, y, load) for x, y, load in group if x_limit is None or x <= x_limit] for group in groups]
    chart.data = [[(x, y) for x, y, _ in group] for group in data]
    chart.gridFirst = 1
    if log_x:
        chart.xValueAxis = LogXValueAxis()
    else:
        chart.xValueAxis.valueMin = 0
        chart.xValueAxis.valueMax = x_limit or 550
    if log_y:
        chart.yValueAxis = LogYValueAxis()
        values = [y for group in data for _, y, _ in group]
        chart.yValueAxis.valueMin = 10 ** floor(log10(min(values)))
        chart.yValueAxis.valueMax = max(max(values) * 1.12, 10 ** ceil(log10(max(values))))
        if min(values) == max(values):
            chart.yValueAxis.valueMin = min(chart.yValueAxis.valueMin, min(values) / 1.12)
    else:
        chart.yValueAxis.avoidBoundSpace = 10
    for axis in (chart.xValueAxis, chart.yValueAxis):
        axis.labels.fontName = 'Helvetica'
        axis.labels.fontSize = 8
        axis.labels.fillColor = MUTED
        axis.strokeColor = MUTED
        axis.visibleGrid = True
        axis.gridStrokeColor = GRID
        axis.gridStrokeWidth = .5
    if log_x:
        chart.xValueAxis.labelTextFormat = lambda value: f'{value:g}'
    if log_y:
        chart.yValueAxis.labelTextFormat = lambda value: f'{value:g}'
    for i, color in enumerate(COLORS):
        chart.lines[i].strokeColor = color
        chart.lines[i].strokeWidth = 1.65
        marker = makeMarker(('FilledCircle', 'FilledSquare', 'FilledDiamond')[i])
        marker.size = 4.5
        marker.fillColor = marker.strokeColor = color
        chart.lines[i].symbol = marker

    def mark_22_ohms(_chart, x_scale, y_scale):
        marks = Group()
        for group, color in zip(data, COLORS):
            for x, y, load in group:
                if load == 22:
                    marks.add(Circle(x_scale(x), y_scale(y), 5.5, fillColor=None, strokeColor=color))
        return marks

    chart.annotations.append(mark_22_ohms)
    drawing.add(chart)
    x, y, width, height = bounds
    drawing.add(String(x, y + height + 12, label, fontName='Helvetica-Bold', fontSize=10, fillColor=INK))
    x_label = 'Load current IL (mA RMS)' + (' · log scale' if log_x else '')
    drawing.add(String(x + width / 2, y - 29, x_label, textAnchor='middle',
                       fontName='Helvetica', fontSize=10, fillColor=INK))


def main():
    with (ROOT / 'experiment04d3-circuitjs.csv').open(newline='') as stream:
        rows = [{key: float(value) for key, value in row.items()} for row in csv.DictReader(stream)]
    pdf = Canvas(str(ROOT / 'experiment04d3.pdf'), pagesize=(760, 705), invariant=1)
    pdf.setTitle('04D-3 | Equal-output voltage current sweep')
    for i, (title, label, metric, log_x, log_y) in enumerate(PANELS, 1):
        groups = series(rows, metric)
        if log_y and any(y <= 0 for group in groups for _, y, _ in group):
            raise ValueError(f'{title} contains a nonpositive value on a logarithmic axis')
        page = Drawing(760, 705)
        page.add(Rect(0, 0, 760, 705, fillColor=white, strokeColor=None))
        page.add(String(55, 669, f'D3-{i:02d}', fontSize=11, fontName='Helvetica-Bold', fillColor=MUTED))
        page.add(String(55, 634, title, fontSize=26, fontName='Helvetica-Bold', fillColor=INK))
        for j, (target, color) in enumerate(zip(TARGETS, COLORS)):
            x = 55 + 153 * j
            page.add(Line(x, 608, x + 22, 608, strokeColor=color, strokeWidth=2))
            page.add(String(x + 29, 604, f'{target:.1f} V RMS output', fontName='Helvetica', fontSize=10, fillColor=INK))
        page.add(Circle(536, 608, 5, fillColor=None, strokeColor=MUTED))
        page.add(String(550, 604, '22 ohm', fontName='Helvetica', fontSize=10, fillColor=INK))
        label += ' · log scale' if log_y else ''
        if log_x:
            add_plot(page, groups, (93, 138, 615, 415), label, log_x, log_y)
        elif i == 6:
            stricter = series(rows, lambda row: overlap_pct(row, 5))
            add_plot(page, groups, (93, 352, 615, 201), 'Overlap at 1% of idle current (%) · log scale', False, True)
            add_plot(page, stricter, (93, 75, 615, 176), 'Overlap at 5% of idle current (%) · log scale', False, True)
        else:
            add_plot(page, groups, (93, 352, 615, 201), label, log_x, log_y)
            page.add(String(93, 286, 'Detail through 80 mA · includes 15, 22 and 33 ohm',
                            fontName='Helvetica', fontSize=11, fillColor=MUTED))
            add_plot(page, groups, (93, 75, 615, 176), label, log_x, log_y, x_limit=80)
        if i == 6:
            page.add(String(55, 20, 'A leg overlaps when both transistors exceed their individual current thresholds.',
                            fontName='Helvetica', fontSize=9, fillColor=MUTED))
        renderPDF.draw(page, pdf, 0, 0)
        pdf.showPage()
    pdf.save()


if __name__ == '__main__':
    main()
