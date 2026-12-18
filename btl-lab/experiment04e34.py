"""04E-3/4: harmonic power, cancellation and simultaneous conduction."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize_scalar

from experiment04e2 import ROOT, BETA, transfer

FLOOR = 1e-5  # percent THD, conservative reporting cutoff
THRESHOLDS = (.01, .05)


def conduction(loads):
    # A memoryless matched bridge has the same overlap in all four quadrants.
    # Locate the first threshold crossing in instantaneous drive, including the peak.
    drive = np.linspace(0, 4, 2049)
    _, upper, lower = transfer(loads, drive)
    iq = lower[0, 0]
    print('IQ (mA)', 1000 * iq * BETA / (BETA + 1))
    smaller = np.minimum(upper, lower) / iq
    boundaries = []
    for alpha in THRESHOLDS:
        below = smaller <= alpha
        assert not np.any(below[:, :-1] & ~below[:, 1:])
        # Beyond 4 V the boundary is outside the measured range.
        limits = np.full(len(loads), np.inf)
        for i in np.flatnonzero(below[:, -1]):
            j = np.argmax(below[i])
            limits[i] = np.interp(alpha, smaller[i, j-1:j+1][::-1], drive[j-1:j+1][::-1])
        boundaries.append(limits)
    return np.array(boundaries)


def overlap(limits, peaks):
    return 2 / np.pi * np.arcsin(np.minimum(1, limits[:, None, :] / peaks[None, :, None]))


def harmonics(loads, peaks):
    phase = (np.arange(128) + .5) * np.pi / 256
    basis = np.sin(phase[:, None] * np.arange(1, 11, 2))
    values = []
    for batch in np.array_split(peaks, 16):
        output, _, _ = transfer(loads, batch[:, None, None] * np.sin(phase))
        bins = output @ basis
        # Rotate sine coefficients to the fundamental cosine phasor reference.
        values.append(bins[..., 1:] / bins[..., :1] * [-1, 1, -1, 1])
    return np.concatenate(values)


def tracks(loads, peaks, ratios, limits):
    rows = []
    for peak, line in zip(peaks, ratios):
        spline = CubicSpline(np.log(loads), line)
        def thd(log_r):
            return 100 * np.linalg.norm(spline(log_r))
        roots = spline.solve(0, extrapolate=False)[0]
        x = np.log(loads)
        level = 100 * np.linalg.norm(line, axis=1)
        candidates = np.flatnonzero((level[1:-1] <= level[:-2]) &
                                    (level[1:-1] < level[2:])) + 1
        minima = [minimize_scalar(thd, bounds=(x[i-1], x[i+1]), method='bounded',
                                  options={'xatol': 1e-11}).x for i in candidates]
        best = min([x[0], x[-1], *minima], key=thd)
        for root in roots:
            local = min(minima, key=lambda m: abs(m-root)) if minima else np.nan
            zero = np.exp(root)
            boundary = np.array([np.interp(zero, loads, c) for c in limits])
            fractions = overlap(boundary[:, None], np.array([peak]))[:, 0, 0]
            rows.append([peak, zero, thd(root), np.exp(local), thd(local),
                         np.exp(local)-zero, 100*np.expm1(local-root), np.exp(best), thd(best),
                         *fractions])
    return np.array(rows)


def main():
    source = np.loadtxt(ROOT/'experiment04e2-model.csv', delimiter=',', skiprows=1)
    loads, peaks = (np.unique(source[:, i]) for i in (0, 1))
    ratios = harmonics(loads, peaks)
    thd = 100 * np.linalg.norm(ratios, axis=2)
    assert np.allclose(thd.ravel(), source[:, 5], atol=1e-10)
    assert np.allclose(ratios[..., 0].ravel(), source[:, 4], atol=1e-11)
    valid = thd >= FLOOR
    share = np.full_like(thd, np.nan)
    share[valid] = (100 * ratios[..., 0][valid] / thd[valid])**2
    dominant = np.where(valid, 3 + 2*np.argmax(abs(ratios), axis=2), 0)
    limits = conduction(loads)
    fractions = overlap(limits, peaks)
    fields = [*source[:, :4].T, *ratios.reshape(-1, 4).T, thd.ravel(), share.ravel(),
              dominant.ravel(), *fractions.reshape(2, -1)]
    np.savetxt(ROOT/'experiment04e34-model.csv', np.column_stack(fields), delimiter=',',
               fmt='%.12g', comments='', header='load_ohm,input_peak_V,V1_Vrms,I1_Arms,'
               'Re_h3,Re_h5,Re_h7,Re_h9,THD_pct,H3_power_fraction,dominant_order,C01,C05')
    np.savetxt(ROOT/'experiment04e4-boundaries.csv', np.column_stack([loads, *limits]),
               delimiter=',', fmt='%.12g', comments='', header='load_ohm,peak_C01_V,peak_C05_V')
    track = tracks(loads, peaks, ratios, limits)
    np.savetxt(ROOT/'experiment04e3-tracks.csv', track, delimiter=',', fmt='%.12g', comments='',
               header='input_peak_V,H3_zero_ohm,THD_at_zero_pct,local_min_ohm,local_THD_pct,'
               'delta_ohm,delta_pct,global_min_ohm,global_THD_pct,C01_at_zero,C05_at_zero')
    print('dominant', np.unique(dominant, return_counts=True))
    print('track', track.shape, track[-8:])


if __name__ == '__main__':
    main()
