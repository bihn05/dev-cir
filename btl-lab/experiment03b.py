"""CircuitJS fixture for a complementary emitter-follower driver on each BTL leg."""
import xml.etree.ElementTree as ET

from quiescent import fixture


def buffered_fixture(feed=100, amplitude=0, *, amplitude_limit=2):
    root = ET.fromstring(fixture(feed=feed, amplitude=amplitude, amplitude_limit=amplitude_limit))
    power_transistors = root.findall('t')
    # Leave the power stage and scope references in place.
    def move(x):
        return x - 96 if x <= 144 else x + 96 if x >= 272 else x

    for element in root:
        if element in power_transistors or element.tag == 'Scope':
            continue
        x1, y1, x2, y2 = map(int, element.get('x').split())

        element.set('x', f'{move(x1)} {y1} {move(x2)} {y2}')

    # Each buffer adds one VBE, so each bias arm gets a second series diode.
    for diode in root.findall('d'):
        x1, y1, x2, y2 = map(int, diode.get('x').split())
        midpoint = (x1 + x2) // 2
        diode.set('x', f'{x1} {y1} {midpoint} {y1}')
        ET.SubElement(root, 'd', x=f'{midpoint} {y1} {x2} {y2}', mo='1N4148', f='0')

    def wire(x1, y1, x2, y2):
        ET.SubElement(root, 'w', x=f'{x1} {y1} {x2} {y2}', f='0')

    sense_paths = []
    for bias, direction, power_base in ((48, 1, 144), (368, -1, 272)):
        driver_base = bias + 16 * direction
        driver_x = bias + 48 * direction
        sense_x = bias + 64 * direction
        for y, polarity, rail in ((304, 1, 240), (464, -1, 528)):
            ET.SubElement(root, 't', x=f'{driver_base} {y} {driver_x} {y}',
                          f='0', pn=str(polarity), be='100', mo='spice-default')
            collector = y - 16 * polarity
            emitter = y + 16 * polarity
            # Split the rail segment at the driver's collector connection.
            rail_end = 176 if direction == 1 else 240
            endpoints = {f'{bias} {rail} {rail_end} {rail}', f'{rail_end} {rail} {bias} {rail}'}
            segment = next(element for element in root.findall('w') if element.get('x') in endpoints)
            segment.set('x', f'{bias} {rail} {driver_x} {rail}')
            wire(driver_x, rail, rail_end, rail)
            wire(driver_x, collector, driver_x, rail)
            wire(driver_x, emitter, sense_x, emitter)
            wire(sense_x, emitter, sense_x, y)
            sense_paths.extend(((bias, y, driver_base, '1'), (sense_x, y, power_base, '0.1')))

    # The final eight elements alternate buffer-base and power-base current sense.
    for x1, y, x2, resistance in sense_paths:
        ET.SubElement(root, 'r', x=f'{x1} {y} {x2} {y}', f='0', r=resistance)
    return ET.tostring(root, encoding='utf-8')
