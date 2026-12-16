"""Matched BTL DC approximation and CircuitJS test fixtures."""
import csv
import math
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
VT, IS, BETA = .025865, 1e-16, 300
FEED = 24760
DIODE_IS, DIODE_N, DIODE_RS = 4.352e-9, 1.906, .6458

def fixture(resistance=1, feed=FEED, amplitude=0, *, amplitude_limit=2):
    if not 47 <= feed <= 100000 or not 0 <= amplitude <= amplitude_limit:
        raise ValueError("Feed resistance or amplitude outside experiment range")
    if not 1 <= resistance <= 22:
        raise ValueError('Emitter resistance must be in 1–22 Ω')
    root = ET.parse(ROOT/'btlamp.xml').getroot()
    elements = list(root)
    for i in (18,19):
        elements[i].attrib.update(fr='100',bias='6',maxv=str(amplitude if i == 18 else -amplitude))
    for transistor in root.findall('t'):
        for key in ('vBC','vBE'):
            transistor.attrib.pop(key,None)
    for adj in root.findall('adj'):
        root.remove(adj)
    removed = (20,31,32,37,38,39,40,41,42,43,44,45,46,48,50,51,52)
    for i, e in enumerate(elements[:58]):
        if i in removed:
            root.remove(e)
        else:
            x,y,u,v = map(int,e.get('x').split())
            def shift(h):
                return h + (96 if h>=352 else 48 if h==336 else 0)
            e.set('x',f'{x} {shift(y)} {u} {shift(v)}')
    # CircuitJS scope channels reference the original element order.
    for channel in root.findall('Scope/o'):
        index = int(channel.get('en'))
        channel.set('en', str(index - sum(i < index for i in removed)))
    for i in (3,4,8,9):
        elements[i].tag='r'
        elements[i].set('r',str(resistance))
    elements[55].set('x','176 384 208 576')
    elements[56].set('x','256 576 240 384')
    for x, base, diodes, feeds, collector in (
        (96,144,(37,38),(31,32),176),
        (320,272,(42,43),(45,46),240),
    ):
        elements[diodes[0]].set('x',f'{base} 304 {x} 304')
        elements[diodes[1]].set('x',f'{x} 464 {base} 464')
        elements[feeds[0]].set('x',f'{base} 240 {base} 304')
        elements[feeds[1]].set('x',f'{base} 464 {base} 528')
        for index in feeds:
            elements[index].set("r", str(feed))
        for index in (*diodes,*feeds):
            root.append(elements[index])
        if x==320:
            for y in (240,528):
                ET.SubElement(root,'w',x=f'{collector} {y} {base} {y}',f='0')
    return ET.tostring(root,encoding='utf-8')

def operating_point(resistance):
    """Solve the symmetric DC operating point per half bridge."""
    low, high = 0., 6 / FEED
    for _ in range(70):
        diode_current = (low + high) / 2
        bias = DIODE_N*VT*math.log1p(diode_current/DIODE_IS) + DIODE_RS*diode_current
        lo, hi = 0., bias
        for _ in range(60):
            vbe = (lo + hi) / 2
            collector = IS * math.expm1(vbe/VT)
            if vbe + resistance*collector*(1+1/BETA) > bias:
                hi = vbe
            else:
                lo = vbe
        feed = (6-bias)/FEED
        if diode_current + collector/BETA > feed:
            high = diode_current
        else:
            low = diode_current
    return bias, 24*collector, 24*feed, 24*(collector+feed)

if __name__=='__main__':
    (ROOT/'adjusted.xml').write_bytes(fixture())
    with (ROOT/'dc-estimates.csv').open('w') as out:
        writer=csv.writer(out)
        writer.writerow(['emitter_ohm','diode_forward_V','collector_W','bias_feed_W','total_12V_W'])
        for resistance in range(1,23):
            writer.writerow([resistance,*operating_point(resistance)])
