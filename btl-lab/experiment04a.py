"""Fixed-drive load sweep for the buffered BTL amplifier."""
import xml.etree.ElementTree as ET

from experiment03b import buffered_fixture

# Preferred nominal values per decade, including the requested 2 Ω and 6.8 Ω.
DECADE = (1, 1.5, 2, 2.2, 3.3, 4.7, 6.8, 8.2)
LOADS = [round(value * decade, 3) for decade in (1, 10, 100) for value in DECADE] + [1000]
DISTORTION_AMPLITUDES = (0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.8, 1.227, 1.5, 2, 3, 4)
DISTORTION_LOADS = (3.3, 6.8, 150)


def load_fixture(resistance, amplitude=1.227, *, amplitude_limit=2):
    if resistance is not None and not 1 <= resistance <= 1000:
        raise ValueError('Load resistance must be in 1–1000 Ω')
    root = ET.fromstring(buffered_fixture(feed=150, amplitude=amplitude, amplitude_limit=amplitude_limit))
    # 500 samples per 100 Hz cycle at the maximum timestep.
    root.set('ts', '0.00002')
    root.set('ic', '40')
    # The existing differential output voltmeter otherwise loads the output by 10 MΩ.
    output_probe = root.find("p[@x='208 576 256 576']")
    output_probe.set('re', '0')
    load = root[5]
    if resistance is None:
        # An ideal probe preserves both terminals without stamping a conductance.
        coordinates = load.get('x')
        load.tag = 'p'
        load.attrib.clear()
        load.attrib.update(x=coordinates, f='3', me='0', sc='0', re='0')
        channel = root.find("Scope/o[@en='5']")
        for trace in channel.findall("p[@v='3']"):
            channel.remove(trace)
    else:
        load.set('r', str(resistance))
    return ET.tostring(root, encoding='utf-8')
