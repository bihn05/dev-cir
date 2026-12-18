"""Device stress maps over the 04E drive grid."""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from experiment04e6 import ROOT

data = np.genfromtxt(ROOT/'experiment04e6-stress.csv', names=True, delimiter=',')
g = data.reshape(-1,len(np.unique(data['load_ohm'])))
x,y = g['load_ohm'],g['input_peak_V']
fig, axes = plt.subplots(3,1,figsize=(11,13),layout='constrained')
for ax,key,title,levels,unit in zip(axes,
        ['Ic_max_A','P_worst_W','Tj25_C'],
        ['A   |   Peak collector current · four output devices',
         'B   |   Highest cycle-average dissipation per device',
         'C   |   Steady junction estimate · ambient 25 °C · 125 °C/W'],
        [[.05,.1,.25,.5,.75,1,1.5,2],[.1,.2,.3,.4,.5,.75,1],[40,50,75,100,125,150]],
        ['A','W','°C']):
    z=g[key]
    ax.set(xscale='log',yscale='log',xlim=(1,150),ylim=(.02,4),ylabel='Input peak per leg (V)',title=title)
    ax.set_xticks([1,2,3.3,4,6.8,8.1,11,15,22,33,47,100,150])
    ax.set_yticks([.02,.05,.1,.2,.5,1,2,3,4])
    for axis in [ax.xaxis,ax.yaxis]:
        axis.set_major_formatter(FuncFormatter(lambda v,_: f'{v:g}'))
    art=ax.contourf(x,y,z,levels=np.linspace(z.min(),z.max(),100),cmap='YlOrRd')
    fig.colorbar(art,ax=ax,label=unit)
    lines=ax.contour(x,y,z,levels,colors='#213352',linewidths=1.2)
    for label in ax.clabel(lines,fmt='%g',fontsize=9):
        label.set_bbox(dict(facecolor='white',edgecolor='none',alpha=.9,pad=.5))
    if key=='Tj25_C':
        ax.contour(x,y,g['Tj40_C'],[150],colors='#0053ba',linestyles='--',linewidths=2)
        ax.plot([],[],'--',color='#0053ba',label='150 °C at ambient 40 °C')
        ax.legend(loc='lower left')
axes[-1].set_xlabel('Load (Ω)')
fig.savefig(ROOT/'experiment04e6-map.png',dpi=170,bbox_inches='tight')

cycles = np.loadtxt(ROOT/'experiment04e6-cycle.csv',delimiter=',',skiprows=1).reshape(-1,513,23)
fig,axes=plt.subplots(2,2,figsize=(11,7),sharex=True,sharey=True,layout='constrained')
for j,ax in enumerate(axes.flat):
    k=3+5*j
    for idx,color in zip([0,3,4,5,6,7],['#687293','#006962','#1153b1','#a65809','#b51d57','#653793']):
        d=cycles[idx]
        v,i,p=abs(d[:,k]),abs(d[:,k+1]),d[:,k+4]
        ax.plot(v,i,color=color,label=f'{d[0,0]:.3g} Ω / {d[0,1]:g} V')
        ax.plot(v[p.argmax()],i[p.argmax()],'o',color=color,mec='white',ms=6)
    ax.axhline(1.5,color='#c52f1c',ls='--',label='1.5 A absolute max')
    ax.set(title=['Left NPN','Left PNP','Right NPN','Right PNP'][j],xlim=(0,10),ylim=(-.04,2.5))
    ax.grid(alpha=.2)
    if j>=2: ax.set_xlabel('|VCE| (V)')
    if j%2==0: ax.set_ylabel('|IC| (A)')
axes[0,0].legend(fontsize=8,loc='upper right')
fig.suptitle('04E-6D   |   Full-cycle loci · dots = peak device dissipation · no SOA curve supplied')
fig.savefig(ROOT/'experiment04e6-locus.png',dpi=165,bbox_inches='tight')
