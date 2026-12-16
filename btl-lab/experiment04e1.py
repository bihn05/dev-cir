"""Configured load and drive grid for the 100 Hz Thévenin-model check."""

import xml.etree.ElementTree as ET

from experiment04a import load_fixture


LOADS = (1, 2.2, 3.3, 4.7, 6.8, 8.2, 15, 22, 33, 47, 100, 150)
AMPLITUDES = (0.02, 0.05, 0.1, 0.2, 0.5, 0.8, 1, 1.227, 1.5, 2, 3, 4)
ROUT_OHM = 3.24  # Independent 04B light-load reference at 100 Hz.


def fixture(load, amplitude):
    if (load is not None and load not in LOADS) or amplitude not in AMPLITUDES:
        raise ValueError('Expected a configured 04E-1 load and drive amplitude')
    root = ET.fromstring(load_fixture(load, amplitude, amplitude_limit=4))
    root.set('ic', '800')  # Execution speed only; retain the 20 µs numerical step.
    return ET.tostring(root, encoding='utf-8')
