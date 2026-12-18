"""Cycle powers for the matched 03B bridge, positive for source delivery."""
import numpy as np
from experiment04e2 import (ROOT, VT, IS, BETA, DRIVER_BETA, FEED, transfer, diode_pair)

NAMES = 'P_DC P_drv output_CE output_BE buffer ballast feed diodes sense'.split()


def powers(loads, peaks):
    drive = peaks[:, None, None]*np.sin((np.arange(128)+.5)*np.pi/256)
    out, upper, lower = transfer(loads, drive)
    # One positive quarter. The opposite leg swaps upper and lower devices.
    total = np.zeros((len(NAMES), len(peaks), len(loads)))
    for sign, ie in [(1, upper), (-1, lower)]:
        ib = ie/(BETA+1)
        db = ib/(DRIVER_BETA+1)
        ic, dc = ie-ib, ib-db
        head = 6-sign*drive
        drop, slope = diode_pair(head)
        drop = drop-FEED*slope*db  # same small base loading correction as branch()
        feed = (head-drop)/FEED
        diode = feed-db
        vce = 6-sign*out-ie
        vbe = VT*np.log(ic/IS)
        driver_ce = vce-vbe-.1*ib
        driver_be = VT*np.log(dc/IS)
        assert min(vce.min(), driver_ce.min(), diode.min()) > 0
        # Each type appears twice, except at the positive DC rail.
        terms = (12*(ic+dc+feed), -2*sign*drive*diode,
                 2*vce*ic, 2*vbe*ib, 2*(driver_ce*dc+driver_be*db),
                 2*ie**2, 2*FEED*feed**2, 2*drop*diode, 2*(.1*ib**2+db**2))
        for dest, term in zip(total, terms):
            dest += term.mean(axis=-1)
    return np.sqrt(np.mean((2*out)**2, axis=-1)), total


def main():
    src = np.loadtxt(ROOT/'experiment04e34-model.csv', delimiter=',', skiprows=1)
    loads, peaks = (np.unique(src[:, i]) for i in (0,1))
    rows = []
    for amps, data in zip(np.array_split(peaks, 16), np.array_split(src.reshape(len(peaks),len(loads),-1),16)):
        v, terms = powers(loads, amps)
        i = v/loads
        pl = v*i
        pin = terms[0]+terms[1]
        loss = terms[2:].sum(axis=0)
        err = pin-pl-loss
        assert np.max(abs(err)) < 1e-9
        assert np.allclose(v, data[:,:,2]*np.hypot(1,data[:,:,8]/100),rtol=1e-5)
        rows.append(np.stack([data[:,:,0], data[:,:,1], v, i, pl, *terms, pin, loss,
                              err, pl/terms[0], pl/pin, data[:,:,8], data[:,:,4]],axis=-1))
    np.savetxt(ROOT/'experiment04e5-power.csv', np.vstack(rows).reshape(len(src),-1),
               delimiter=',',fmt='%.15g',comments='',header='load_ohm,input_peak_V,Vrms,Irms,P_L_W,'+
               ','.join(n+'_W' for n in NAMES)+',P_in_W,P_loss_W,epsilon_W,eta_DC,eta_total,THD_pct,Re_h3')


def extra():
    from experiment04e2 import sweep
    peaks = np.unique(np.loadtxt(ROOT/"experiment04e34-model.csv",delimiter=",",skiprows=1,usecols=1))
    loads = np.array([4., 8.1])
    v, terms = powers(loads, peaks)
    _, h3, thd = sweep(loads, peaks, 128)
    pl = v**2/loads
    pin = terms[0]+terms[1]
    rows = np.stack([np.broadcast_to(loads,v.shape), np.broadcast_to(peaks[:,None],v.shape),
                     v,v/loads,pl,pl/terms[0],pl/pin,thd,h3],axis=-1)
    np.savetxt(ROOT/"experiment04e5-extra.csv",rows.reshape(-1,9),delimiter=",",fmt="%.15g",
               comments="",header="load_ohm,input_peak_V,Vrms,Irms,P_L_W,eta_DC,eta_total,THD_pct,Re_h3")


if __name__ == '__main__':
    main()
    extra()
