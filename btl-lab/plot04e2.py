"""Render the same THD grid in drive and output coordinates."""
import csv
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

from experiment04e2 import ROOT

LEVELS = [.001, .01, .1, .5, 1, 2, 3, 5]
COLORS = ['#142e58', '#20578a', '#2889a0', '#68c2b6', '#c4dfad',
          '#fee4a0', '#f8af64', '#e06044', '#982637']


def cancellation():
    data = np.genfromtxt(ROOT / 'experiment04d3plus-circuitjs.csv', delimiter=',', names=True)
    fine = data[data['timestep_us'] == 2.5]
    result = []
    for target in np.unique(fine['target_output_Vrms']):
        group = np.sort(fine[fine['target_output_Vrms'] == target], order='load_ohm')
        h3 = group['H3_real_rel']
        i, = np.flatnonzero(h3[1:] * h3[:-1] < 0)
        weight = h3[i] / (h3[i] - h3[i+1])
        r, a = [group[key][i] * (1-weight) + group[key][i+1] * weight
                for key in ('load_ohm', 'input_per_leg_peak_V')]
        result.append((r, a, target / r, target))
    return np.array(result).T


def panel(ax, x, y, thd, h3, markers):
    # Contour in the structured grid to avoid connecting unrelated I–V edge points.
    palette = ListedColormap(COLORS)
    bounds = [0, *LEVELS, max(6, thd.max()+1)]
    ax.contourf(x, y, thd, levels=bounds, cmap=palette, norm=BoundaryNorm(bounds, len(COLORS)))
    ax.contour(x, y, thd, levels=LEVELS, colors='#fcfcfc', linewidths=.65, alpha=.8)
    ax.contour(x, y, h3, levels=[0], colors='#ed4987', linewidths=2)
    ax.plot(*markers, 'o', markeredgecolor='#431133', markerfacecolor='white', ms=6)
    ax.set_facecolor('#f0f2f4')


def main():
    grid = np.loadtxt(ROOT / 'experiment04e2-model.csv', delimiter=',', skiprows=1)
    n = len(np.unique(grid[:, 0]))
    load, drive, voltage, current, h3, thd = grid.T.reshape(6, -1, n)
    r, a, i, v = cancellation()
    print('H3 crossings', r, 'THD range (%)', thd.min(), thd.max())
    for name in ('drive', 'output'):
        fig = plt.figure(figsize=(11, 6.8))
        fig.subplots_adjust(left=.09, bottom=.25, top=.89, right=.965, wspace=.29)
        if name == 'drive':
            ax = fig.subplots()
            panel(ax, load, drive, thd, h3, (r, a))
            ax.set(xscale='log', yscale='log', xlabel='Load resistance (Ω)',
                   ylabel='Input peak per leg (V)')
            ax.set_xticks([1, 2, 3.3, 6.8, 10, 15, 22, 33, 47, 100, 150])
            ax.set_yticks([.02, .05, .1, .2, .5, 1, 2, 3, 4])
            for axis in (ax.xaxis, ax.yaxis):
                axis.set_major_formatter(FuncFormatter(lambda value, _: f'{value:g}'))
        else:
            axes = fig.subplots(1, 2, gridspec_kw={'width_ratios':[1.45, 1]})
            for ax in axes:
                panel(ax, current, voltage, thd, h3, (i, v))
                ax.set(xlabel='Fundamental current (A RMS)', ylabel='Fundamental voltage (V RMS)')
            axes[0].set(xlim=(0, 1.7), ylim=(0, 5.4))
            axes[1].set(xlim=(0, .08), ylim=(0, 1.3), title='H₃ crossing region')
        fig.suptitle('04E-2   |   THD (%) · H₂–H₁₀   /   100 Hz buffered BTL model', fontsize=15)
        legend = [Line2D([], [], color='#ed4987', lw=2, label='Model · Re(H₃) = 0'),
                  Line2D([], [], marker='o', ls='', color='#431133', mfc='white',
                         label='04D-3+ · interpolated crossing')]
        fig.legend(handles=legend, loc='lower center', bbox_to_anchor=(.5,.117), ncol=2, frameon=False)
        bar = fig.add_axes([.12, .077, .76, .033])
        bar.imshow([np.arange(9)], cmap=ListedColormap(COLORS), aspect='auto')
        bar.set_xticks(np.arange(8)+.5, [f'{level:g}%' for level in LEVELS])
        bar.set_yticks([])
        bar.set_frame_on(False)
        fig.savefig(ROOT / f'experiment04e2-{name}.png', dpi=170)
        plt.close(fig)


if __name__ == '__main__':
    main()
