"""Plot 04E-3 and 04E-4 on the same load/drive axes."""
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.colors import SymLogNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

from experiment04e34 import ROOT, FLOOR
from plot04e2 import cancellation

PINK = '#ed3977'
BLUE = '#194f82'


def axes(ax):
    ax.set(xscale='log', yscale='log', xlim=(1, 150), ylim=(.02, 4),
           xlabel='Load (Ω)', ylabel='Input peak per leg (V)')
    ax.set_xticks([1, 2, 3.3, 6.8, 10, 15, 22, 33, 47, 100, 150])
    ax.set_yticks([.02, .05, .1, .2, .5, 1, 2, 3, 4])
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}'))
    ax.set_facecolor('#e3e6ea')


def save(fig, name):
    fig.savefig(ROOT/f'experiment04{name}.png', dpi=165, bbox_inches='tight')
    plt.close(fig)


def main():
    data = np.genfromtxt(ROOT/'experiment04e34-model.csv', delimiter=',', names=True)
    grid = data.reshape(-1, len(np.unique(data['load_ohm'])))
    x, y, h, thd = (grid[k] for k in ('load_ohm', 'input_peak_V', 'Re_h3', 'THD_pct'))
    r, a, _, _ = cancellation()
    fig, axs = plt.subplots(2, 1, figsize=(10, 10), layout='constrained')
    for ax in axs:
        axes(ax)
    signed = axs[0].pcolormesh(x, y, h*1e6, shading='nearest', cmap='RdBu_r',
                               norm=SymLogNorm(.1, vmin=-30000, vmax=30000))
    fig.colorbar(signed, ax=axs[0], label='Re(h₃)  ·  ppm')
    axs[0].contour(x, y, h, [0], colors='black', linewidths=1.5)
    axs[0].plot(r, a, 'wo', mec='black', ms=5)
    axs[0].set_title('04E-3  |  Signed third harmonic · black = zero, dots = 04D-3+')
    share = axs[1].pcolormesh(x, y, 100*grid['H3_power_fraction'], shading='nearest',
                              cmap='viridis', vmin=0, vmax=100)
    fig.colorbar(share, ax=axs[1], label='H₃ distortion power share (%)')
    axs[1].contour(x, y, h, [0], colors='white', linewidths=1)
    axs[1].set_title('H₃ share · gray = THD below reporting threshold')
    save(fig, 'e3-harmonics')

    track = np.loadtxt(ROOT/'experiment04e3-tracks.csv', delimiter=',', skiprows=1)
    fig, axs = plt.subplots(2, 1, figsize=(10, 9), layout='constrained')
    axes(axs[0])
    order = grid['dominant_order']
    palette = ListedColormap(['#e3e6ea','#398d99','#edac45','#83569a','#c34052'])
    axs[0].pcolormesh(x, y, np.where(order, (order-1)/2, 0), cmap=palette,
                      shading='nearest', vmin=0, vmax=4)
    legend = [Line2D([], [], color=palette.colors[int((n-1)/2)], lw=7, label=f'H{int(n)}')
              for n in np.unique(order) if n]
    axs[0].legend(handles=legend, loc='upper right', ncol=4)
    axs[0].set_title('04E-3  |  Largest harmonic · gray = masked')
    ax = axs[1]
    ax.set(xscale='log', yscale='log', xlabel='Input peak per leg (V)', ylabel='Load (Ω)')
    ax.plot(track[:,0], track[:,1], color=PINK, lw=2, label='Re(h₃) = 0')
    ax.plot(track[:,0], track[:,7], ':', color=BLUE, lw=2, label='Global THD minimum')
    ax.plot(track[:,0], track[:,3], 'o', ms=4, mfc='none', mec='#172636', label='Local THD minimum')
    ax.scatter(a, r, marker='x', color='black', label='04D-3+ zero')
    ax.grid(alpha=.2)
    ax.legend(fontsize=9, ncol=2)
    ax.set_title('Load sweep at fixed drive · minima near cancellation and across 1–150 Ω')
    save(fig, 'e3-tracks')

    limits = np.loadtxt(ROOT/'experiment04e4-boundaries.csv', delimiter=',', skiprows=1)
    fig, axs = plt.subplots(2, 1, figsize=(11, 11))
    fig.subplots_adjust(hspace=.36, bottom=.13, top=.95, right=.95)
    levels = [.1, .5, 1]
    colors = ['#e5a218', '#d35f16', '#9f191a']
    for ax, threshold, boundary in zip(axs, (1,5), limits.T[1:]):
        axes(ax)
        ax.set_ylim(.05,4)
        ax.set_facecolor('white')
        ax.grid(alpha=.17)
        ax.set_title(f'04E-4  |  Both collectors above {threshold}% of quiescent current')
        for fraction, style in zip([1, .9, .75, .5], ['-', '--', '-.', ':']):
            ax.plot(limits[:,0], boundary/np.sin(np.pi*fraction/2), style, lw=2,
                    color=BLUE, label=f'C = {fraction:.0%}')
        ax.contour(x, y, thd, levels, colors=colors, linewidths=1.7)
        ax.contour(x, y, h, [0], colors=PINK, linewidths=2.2)
        ax.plot(r, a, 'wo', mec=PINK, ms=5)
    handles, _ = axs[0].get_legend_handles_labels()
    handles += [Line2D([], [], color=c, lw=2, label=f'THD {level:g}%') for c, level in zip(colors, levels)]
    handles.append(Line2D([], [], color=PINK, label='Re(h₃) = 0'))
    fig.legend(handles=handles, loc='lower center', ncol=4, frameon=False)
    save(fig, 'e4-conduction')


if __name__ == '__main__':
    main()
