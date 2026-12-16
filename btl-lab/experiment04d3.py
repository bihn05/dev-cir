"""04D-2 circuit with voltage probes for the output-stage bias spread."""

import xml.etree.ElementTree as ET

from experiment04a import load_fixture


POINTS = tuple((load, target)
               for load in (1, 2.2, 3.3, 4.7, 6.8, 8.2, 15, 22, 33, 47, 150)
               for target in (0.1, 0.5, 1.0)
               if target != 1.0 or load > 2.2)
PHASE_POINTS = tuple((load, target)
                     for load in (15, 18, 20, 21, 22, 23, 24, 27, 33)
                     for target in (0.1, 0.5, 1.0))
TIMESTEPS_US = (20, 10, 5, 2.5)


def fixture(load, amplitude, *, phase=False, timestep_us=20):
    if load not in {resistance for resistance, _ in (PHASE_POINTS if phase else POINTS)}:
        raise ValueError('Expected a configured load')
    if timestep_us not in (TIMESTEPS_US if phase else (20,)):
        raise ValueError('Expected a configured timestep')
    root = ET.fromstring(load_fixture(load, amplitude, amplitude_limit=4))
    root.set('ts', str(timestep_us / 1_000_000))
    # Control execution speed independently of the numerical timestep.
    root.set('ic', '800')
    for x in (144, 272):
        ET.SubElement(root, 'p', x=f'{x} 304 {x} 464', f='3', me='0', sc='0', re='0')
    return ET.tostring(root, encoding='utf-8')
