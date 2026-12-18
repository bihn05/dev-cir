"""Invert 04E-1 fundamental measurements and compare with the 04B reference."""
import csv
import json

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.lines import Line2D

from plot04e1 import ROOT, GAIN_LEVELS_DB, ROUT_OHM, gain_slope


def read_grid():
    reference = json.loads((ROOT / 'experiment04e1-reference.json').read_text())
    assert reference['rout_ohm'] == ROUT_OHM
    drives, voc = np.array(sorted(reference['open_circuit'])).T
    with (ROOT / 'experiment04e1-circuitjs.csv').open() as stream:
        rows = sorted(csv.DictReader(stream), key=lambda p: (
            float(p['input_peak_per_leg_V']), float(p['load_ohm'])))
    data = np.array([[float(row[key]) for key in (
        'load_ohm', 'input_peak_per_leg_V', 'load_voltage_100Hz_Vrms',
        'load_current_100Hz_Arms')] for row in rows])
    loads = np.unique(data[:, 0])
    resistance, amplitude, voltage, current = data.T.reshape(4, len(drives), len(loads))
    assert np.all(resistance == loads) and np.all(amplitude == drives[:, None])
    assert np.allclose(voltage, current * loads) and np.all(np.diff(current, axis=0) > 0)
    return loads, drives, voc[:, None], voltage, current


def save(fig, name):
    fig.savefig(ROOT / f'experiment04e1-{name}.png', dpi=180, bbox_inches='tight')
    plt.close(fig)


def distribution(loads, drives, rout):
    fig, ax = plt.subplots(figsize=(10, 6))
    image = ax.imshow(rout, origin='lower', aspect='auto', cmap='RdBu_r',
                      norm=TwoSlopeNorm(ROUT_OHM))
    for (j, i), value in np.ndenumerate(rout):
        ink = 'white' if abs(image.norm(value) - .5) > .32 else '#142b40'
        ax.text(i, j, f'{value:.3f}', ha='center', va='center', fontsize=8, color=ink)
    ax.set_xticks(range(len(loads)), [f'{r:g}' for r in loads])
    ax.set_yticks(range(len(drives)), [f'{a:g}' for a in drives])
    ax.set(xlabel='Load (Ω)', ylabel='Input peak per leg (V)',
           title='04E-1  |  Effective differential output resistance at 100 Hz')
    fig.colorbar(image, ax=ax, label='Output resistance (Ω)')
    save(fig, 'rout')


def residual_plot(loads, current, residual):
    fig, axes = plt.subplots(2, 1, figsize=(10, 8), layout='constrained')
    fig.suptitle('04E-1  |  Excess voltage drop relative to 3.167 Ω at 100 Hz')
    for ax in axes:
        ax.axhline(0, lw=1, color='#475569')
        for i, load in enumerate(loads):
            ax.plot(current[:, i], residual[:, i], 'o-', ms=3, lw=1.5,
                    color=plt.cm.tab20(i / 20), label=f'{load:g} Ω')
        ax.grid(alpha=.2)
        ax.set(xlabel='Load current (A RMS)', ylabel='Signed residual (mV)')
    axes[0].set_xlim(left=0)
    axes[0].legend(ncol=4, fontsize=9)
    axes[1].set(xlim=(0, .2), ylim=(-110, 65), title='Low-current detail')
    save(fig, 'residual')


def overlay(loads, voc, voltage, current):
    fig, ax = plt.subplots(figsize=(10, 6.5))
    db = 20 * np.log10(voltage / voc)
    ax.scatter(current, voltage, s=6, color='#94a3b8', alpha=.6)
    for level in GAIN_LEVELS_DB:
        slope = gain_slope(level)
        end = min(1.8, 6 / slope)
        ax.plot([0, end], [0, end * slope], '--', color='#475569', lw=1.2)
        top = end < 1.8
        ax.annotate(f'{level:g}', (end, end * slope), xytext=(0, 5) if top else (5, 0),
                    textcoords='offset points', ha='center' if top else 'left',
                    va='bottom' if top else 'center', annotation_clip=False)
        # Interpolate dB against log(load) within each drive slice. No extrapolation.
        gain = 10 ** (level / 20)
        y = voc[:, 0] * gain
        x = np.full_like(y, np.nan)
        for j, line in enumerate(db):
            assert np.all(np.diff(line) > 0)
            if line[0] <= level <= line[-1]:
                r = np.exp(np.interp(level, line, np.log(loads)))
                x[j] = y[j] / r
        ax.plot(x, y, '.-', color='#00796b', lw=1.7, ms=5)
        last = np.flatnonzero(np.isfinite(x))[-1]
        if level == -12:
            ax.annotate('−12 dB', (x[last], y[last]), xytext=(45, 1),
                        textcoords='offset points', color='#00695c', fontsize=9,
                        arrowprops={'arrowstyle': '->', 'color': '#00695c'})
        else:
            ax.annotate(f'{level:g}', (x[last], y[last]), xytext=(3, 4),
                        textcoords='offset points', color='#00695c', fontsize=9)
    ax.set(xlim=(0, 1.8), ylim=(0, 6), xlabel='Load current (A RMS)',
           ylabel='Load voltage (V RMS)')
    ax.set_title('04E-1  |  Differential gain contours (dB) at 100 Hz', pad=26)
    ax.legend(handles=[Line2D([], [], color='#475569', ls='--', label='Ideal · 3.167 Ω'),
                       Line2D([], [], color='#00796b', marker='.', label='Measured · interpolated'),
                       Line2D([], [], color='#94a3b8', marker='.', ls='', label='Sampled operating points')],
              loc='lower right')
    ax.grid(alpha=.2)
    save(fig, 'overlay')


def main():
    loads, drives, voc, voltage, current = read_grid()
    rout = (voc - voltage) / current
    residual = 1000 * (voc - voltage - ROUT_OHM * current)
    with (ROOT / 'experiment04e1-residual.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['load_ohm', 'input_peak_per_leg_V', 'Voc_Vrms', 'VL_Vrms',
                         'IL_Arms', 'Rout_ohm', 'residual_mV'])
        for j, i in np.ndindex(current.shape):
            writer.writerow([loads[i], drives[j], voc[j, 0], voltage[j, i],
                             current[j, i], rout[j, i], residual[j, i]])
    for target in (.01, .03, .05, .1, .2, .5, 1):
        values = {float(r): float(np.interp(target, x, y)) for r, x, y in zip(loads, current.T, residual.T)
                  if x[0] <= target <= x[-1]}
        print(target, {r: round(v, 3) for r, v in values.items()})
    distribution(loads, drives, rout)
    residual_plot(loads, current, residual)
    overlay(loads, voc, voltage, current)


if __name__ == '__main__':
    main()
