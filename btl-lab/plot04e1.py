"""Plot fixed-output-resistance differential gain in the load I–V plane."""

from pathlib import Path

from matplotlib import pyplot as plt

from experiment04e1 import ROUT_OHM


ROOT = Path(__file__).resolve().parent
GAIN_LEVELS_DB = (-0.5, -1, -2, -3, -4, -6, -8, -10, -12)


def gain_slope(gain_db, resistance=ROUT_OHM):
    """Return V_L / I_L for G_d = V_L / (V_L + I_L R_out)."""
    gain = 10 ** (gain_db / 20)
    return resistance * gain / (1 - gain)


def main():
    # Linear limits include the operating region swept in 04E-1.
    current_max, voltage_max = 1.8, 6.0
    fig, ax = plt.subplots(figsize=(8.6, 5.8))
    fig.subplots_adjust(left=.12, right=.87, bottom=.12, top=.86)

    for level in GAIN_LEVELS_DB:
        slope = gain_slope(level)
        current = min(current_max, voltage_max / slope)
        voltage = slope * current
        ax.plot([0, current], [0, voltage], color='#006962', linewidth=1.6)
        hits_top = voltage_max / slope <= current_max
        ax.annotate(f'{level:g} dB', (current, voltage),
                    xytext=(0, 18 if level == -0.5 else 6) if hits_top else (7, 0),
                    textcoords='offset points', ha='center' if hits_top else 'left',
                    va='bottom' if hits_top else 'center', color='#173449',
                    annotation_clip=False, fontsize=10)

    ax.set(xlim=(0, current_max), ylim=(0, voltage_max),
           xlabel=r'Load current $I_L$ (A RMS)',
           ylabel=r'Load voltage $V_L$ (V RMS)')
    ax.grid(alpha=.22)
    ax.set_axisbelow(True)
    fig.suptitle(rf'04E-1 · Differential voltage gain ($R_{{out}} = {ROUT_OHM:g}\,\Omega$)',
                 y=.965, fontsize=15)
    fig.savefig(ROOT / 'experiment04e1-contours.png', dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    main()
