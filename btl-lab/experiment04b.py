"""Estimate load-dependent output resistance using saved 04A fundamentals."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def estimate(open_voltage, loaded_points):
    reference_1k = loaded_points[1000]
    return [(resistance, voltage, resistance * (open_voltage / voltage - 1),
             resistance * (reference_1k / voltage - 1))
            for resistance, voltage in sorted(loaded_points.items())]


def main():
    from matplotlib import pyplot as plt
    from matplotlib.ticker import ScalarFormatter

    with (ROOT / 'experiment04a-circuitjs.csv').open(newline='', encoding='utf-8') as stream:
        data = {row['load_ohm']: float(row['V1_Vrms']) for row in csv.DictReader(stream)}
    open_voltage = data.pop('open')
    points = estimate(open_voltage, {float(key): value for key, value in data.items()})
    with (ROOT / 'experiment04b.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['load_ohm', 'V1_Vrms', 'Rout_open_ohm', 'Rout_1k_ohm'])
        writer.writerows(points)

    load, _, with_open, with_1k = zip(*points)
    fig, ax = plt.subplots(figsize=(8, 4.4), layout='constrained')
    ax.set_xscale('log')
    ax.plot(load, with_open, 'o-', color='#006962', markersize=4,
            label=f'Open circuit ({open_voltage:.6f} V RMS)')
    ax.plot(load, with_1k, 's--', color='#97510a', markersize=3,
            label=f'1 kΩ reference ({data["1000"]:.6f} V RMS)')
    ax.xaxis.set_major_formatter(ScalarFormatter())
    ax.set(title='04B · Output resistance from the 100 Hz fundamental',
           xlabel='Load resistance (Ω, log scale)', ylabel='Estimated output resistance (Ω)',
           ylim=(-0.08, 3.55))
    ax.grid(axis='y', alpha=.24)
    ax.legend(loc='lower left', frameon=False)
    fig.savefig(ROOT / 'experiment04b.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    main()
