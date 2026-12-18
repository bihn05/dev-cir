"""04E-6: matched 03B output device stresses. PNP terminal quantities are signed."""
import numpy as np
from experiment04e2 import ROOT, VT, IS, BETA, transfer

PARTS = ('LN','LP','RN','RP')
TA, RJA = 25., 125.
N = 128


def cycle(loads, peaks):
    # Quarter wave including both extrema. Rotate by half a cycle for the right leg.
    drive = peaks[:, None, None]*np.sin(np.linspace(0,np.pi/2,N+1))
    v, up, down = transfer(loads,drive)
    def period(a,b):
        return np.concatenate((a[...,:-1],a[...,1:][...,::-1],
                               b[...,:-1],b[...,1:][...,::-1]),axis=-1)
    left = period(v,-v)
    n,p = period(up,down),period(down,up)
    for sign, out, ie in [(1,left,n),(-1,left,p),(1,-left,p),(-1,-left,n)]:
        ic = sign*ie*BETA/(BETA+1)
        vce = sign*(6-ie)-out
        ib = ic/BETA
        vbe = sign*VT*np.log(abs(ic)/IS)
        yield vce,ic,vbe,ib,vce*ic+vbe*ib


def summarize(loads,peaks):
    means, currents, volts, maxima = [],[],[],[]
    for v,i,_,_,power in cycle(loads,peaks):
        means.append(power.mean(axis=-1))
        currents.append(abs(i).max(axis=-1))
        volts.append(abs(v).max(axis=-1))
        maxima.append(power.max(axis=-1))
        # Matched devices traverse the same joint stress locus up to signs and phase.
        j = power.argmax(axis=-1)[...,None]
        joint = [np.take_along_axis(abs(q),j,axis=-1)[...,0] for q in (v,i)]
    worst = np.max(means,axis=0)
    return np.stack([np.max(currents,axis=0),np.max(volts,axis=0),*means,worst,
                     TA+RJA*worst,40+RJA*worst,np.max(maxima,axis=0),*joint],axis=-1)


def main():
    src = np.genfromtxt(ROOT/'experiment04e5-power.csv',names=True,delimiter=',')
    loads, peaks = (np.unique(src[k]) for k in ('load_ohm','input_peak_V'))
    stress = np.vstack([summarize(loads,a) for a in np.array_split(peaks,16)]).reshape(len(src),-1)
    error = abs(stress[:,2:6].sum(axis=1)-src['output_CE_W']-src['output_BE_W'])
    print('max power difference',error.max())
    assert error.max()<1e-8
    fields = ['load_ohm','input_peak_V','P_L_W','THD_pct','eta_total']
    np.savetxt(ROOT/'experiment04e6-stress.csv',np.column_stack([*(src[k] for k in fields),stress]),
               delimiter=',',fmt='%.13g',comments='',header=','.join(fields)+
               ',Ic_max_A,Vce_max_V,LN_W,LP_W,RN_W,RP_W,P_worst_W,Tj25_C,Tj40_C,P_inst_max_W,Vce_at_Pmax_V,Ic_at_Pmax_A')
    points = [(6.8,1.227),(18.5,3.12032054),(11.32515628,4),(8.1,4),(6.8,4),
              (4,4),(2.02307896,4),(1,4)]
    with (ROOT/'experiment04e6-cycle.csv').open('w') as f:
        f.write('load_ohm,input_peak_V,time_ms,'+','.join(k+'_'+q for k in PARTS for q in
                ('Vce_V','Ic_A','Vbe_V','Ib_A','P_W'))+'\n')
        for r,a in points:
            series = [q.ravel() for row in cycle(np.array([r]),np.array([a])) for q in row]
            t = np.linspace(0,10,4*N+1)
            np.savetxt(f,np.column_stack([np.full_like(t,r),np.full_like(t,a),t,
                       *[np.r_[q,q[0]] for q in series]]),fmt='%.12g',delimiter=',')


if __name__=='__main__':
    main()
