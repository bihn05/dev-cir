"""04E-2 quasi-static, symmetric forward-active model of the 03B circuit."""
import csv
import numpy as np
from scipy.special import wrightomega
from quiescent import ROOT, VT, IS, BETA, DIODE_IS, DIODE_N, DIODE_RS
from experiment04e1 import LOADS, AMPLITUDES

DRIVER_BETA = 100
FEED = 150
BASE_RATIO = (BETA + 1) * (DRIVER_BETA + 1)
# Emitter resistor and the two base sense resistors referred to emitter current.
SERIES = 1 + .1 / (BETA + 1) + 1 / BASE_RATIO
SATURATION = IS * np.sqrt((1 + 1/BETA) * (BETA + 1) * (1 + 1/DRIVER_BETA))


def diode_pair(headroom):
    """Two series 1N4148s fed through FEED, with driver base loading removed."""
    scale = 2 * DIODE_N * VT
    resistance = FEED + 2 * DIODE_RS
    k = resistance / scale
    current = wrightomega(np.log(k * DIODE_IS) + headroom / scale + k * DIODE_IS) / k - DIODE_IS
    drop = headroom - FEED * current
    dynamic = 2 * DIODE_RS + scale / (current + DIODE_IS)
    return drop, dynamic / (FEED + dynamic)


def branch(delta, bias, sensitivity):
    # Linearize only the change in diode drop caused by the small driver base current.
    resistance = SERIES + FEED * sensitivity / BASE_RATIO
    k = resistance / (2 * VT)
    return wrightomega(np.log(k * SATURATION) + (delta + bias) / (2 * VT)) / k


def transfer(loads, drive):
    upper = diode_pair(6 - drive)
    lower = diode_pair(6 + drive)
    low = np.zeros(np.broadcast_shapes(drive.shape, loads[:, None].shape))
    high = np.broadcast_to(drive, low.shape)
    for _ in range(46):
        output = (low + high) / 2
        delta = drive - output
        net = branch(delta, *upper) - branch(-delta, *lower)
        rising = net > 2 * output / loads[:, None]
        low = np.where(rising, output, low)
        high = np.where(rising, high, output)
    return output, branch(delta, *upper), branch(-delta, *lower)


def sweep(loads, peaks, samples=256):
    # Quarter-cycle symmetry for matched halves. Midpoint quadrature of odd harmonics.
    phase = (np.arange(samples) + .5) * np.pi / (2 * samples)
    drive = peaks[:, None, None] * np.sin(phase)
    output, _, _ = transfer(loads, drive)
    harmonics = (4 / samples) * output @ np.sin(phase[:, None] * np.arange(1, 11, 2))
    voltage = harmonics[..., 0] / np.sqrt(2)
    ratios = harmonics[..., 1:] / harmonics[..., :1]
    return voltage, -ratios[..., 0], 100 * np.linalg.norm(ratios, axis=-1)


if __name__ == '__main__':
    loads = np.unique(np.round(np.r_[np.geomspace(1, 150, 65), LOADS, np.arange(14, 35, .5)], 8))
    peaks = np.unique(np.round(np.r_[np.geomspace(.02, 4, 65), AMPLITUDES, .3], 8))
    with (ROOT / 'experiment04e2-model.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['load_ohm','input_peak_per_leg_V','V1_Vrms','I1_Arms','H3_real_rel','THD_H2_H10_pct'])
        for batch in np.array_split(peaks, 10):
            voltage, h3, thd = sweep(loads, batch, 128)
            for j, i in np.ndindex(voltage.shape):
                writer.writerow([loads[i], batch[j], voltage[j,i], voltage[j,i]/loads[i], h3[j,i], thd[j,i]])
