"""04E-5 plots in total RMS coordinates."""
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from experiment04e5 import ROOT

def read(name):
    return np.genfromtxt(ROOT/f'experiment04e5-{name}.csv', names=True, delimiter=',')

raw = read('power')
grid = raw.reshape(-1,len(np.unique(raw['load_ohm'])))
extra = read('extra')
x,y = grid['Irms'],grid['Vrms']
loads = grid['load_ohm'][0]
levels = [.1,.25,.5,1,2,3]
navy = '#142844'
pink = '#e72e77'


def save(fig, name):
    fig.savefig(ROOT/f'experiment04e5-{name}.png',dpi=170,bbox_inches='tight')
    plt.close(fig)


def plane(title):
    fig, ax = plt.subplots(figsize=(11,6.6),layout='constrained')
    ax.set(xlim=(0,1.72),ylim=(0,5.6),xlabel='Load current RMS (A)',
           ylabel='Load voltage RMS (V)',title=title)
    ax.set_facecolor('#eef2f5')
    ax.plot(x[-1],y[-1],color=navy,lw=1.6,label='4 V peak envelope')
    return fig,ax


def rays(ax, values):
    for r,c in zip(values,['#0663b2','#d24a13','#693eab']):
        line = grid[:,loads==r].ravel() if r in loads else extra[extra['load_ohm']==r]
        ax.plot(line['Irms'],line['Vrms'],color=c,lw=2,label=f'{r:g} Ω')
        ax.plot(line['Irms'][-1],line['Vrms'][-1],'o',color=c,ms=5)


def watts(ax,color):
    cs = ax.contour(x,y,grid['P_L_W'],levels,colors=color,linewidths=1.2,linestyles='--')
    for label in ax.clabel(cs,fmt='%g W',fontsize=9,inline_spacing=3):
        label.set_color(navy)
        label.set_bbox(dict(facecolor='white',edgecolor='none',alpha=.85,pad=.6))


fig,ax = plane('04E-5   |   Resistive output power · shaded area = scanned domain')
ax.fill_between(x[-1,::-1], y[-1,::-1],x[-1,::-1],color='#cfe9e6')
ax.fill([0,x[-1,-1],x[-1,-1]],[0,y[-1,-1],x[-1,-1]],color='#cfe9e6')
watts(ax,navy)
rays(ax,[22,6.8,4])
p=raw[raw['P_L_W'].argmax()]
ax.plot(p['Irms'],p['Vrms'],'*',color=pink,ms=14,label=f"Peak {p['P_L_W']:.3f} W")
ax.legend(loc='upper right')
save(fig,'output')

for key in ('eta_DC','eta_total'):
    fig,ax=plane('04E-5   |   '+('12 V supply efficiency' if key=='eta_DC' else 'Total efficiency · distortion and output power'))
    z=grid[key]*100
    art=ax.contourf(x,y,z,np.arange(0,36,.5),cmap='YlGnBu')
    fig.colorbar(art,ax=ax,label='Efficiency (%)',ticks=range(0,36,5))
    if key=='eta_total':
        watts(ax,'#888e98')
        rays(ax,[6.8,8.1])
        handles,_=ax.get_legend_handles_labels()
        for level,color in zip([.1,.5,1],['#00cdb5','#ffad14','#bd1727']):
            ax.contour(x,y,grid['THD_pct'],[level],colors=color,linewidths=2)
            handles.append(Line2D([],[],color=color,lw=2,label=f'THD {level:g}%'))
        ax.contour(x,y,grid['Re_h3'],[0],colors=pink,linewidths=2)
        handles.append(Line2D([],[],color=pink,lw=2,label='Re(h₃) = 0'))
    else:
        cs=ax.contour(x,y,z,[5,10,15,20,25,30,33],colors='#83939d',linewidths=1)
        for label in ax.clabel(cs,fmt='%g%%'):
            label.set_color(navy)
            label.set_bbox(dict(facecolor='white',edgecolor='none',alpha=.85,pad=.6))
        handles,_=ax.get_legend_handles_labels()
    p=raw[raw[key].argmax()]
    handles+=ax.plot(p['Irms'],p['Vrms'],'*',color='white',mec=navy,ms=15,label=f"Peak {100*p[key]:.2f}%")
    ax.legend(handles=handles,loc='upper right',ncol=2,fontsize=9)
    save(fig,key)

fig,axs=plt.subplots(2,1,figsize=(10,8),layout='constrained')
for ax,a in zip(axs,[1.227,4]):
    d=grid[grid['input_peak_V'][:,0]==a][0]
    fields=['P_L_W','output_CE_W','ballast_W','feed_W','diodes_W','buffer_W','output_BE_W','sense_W']
    ax.stackplot(loads,*[d[k] for k in fields],labels=['Load','Power CE','Ballast','Feed','Diodes','Buffer','Power BE','Sense'],
                 colors=['#1c937e','#254670','#e5903e','#ab5c64','#e1bb75','#8072ab','#53b3cb','#333333'])
    ax.set(xscale='log',xlim=(1,150),ylim=(0,None),ylabel='Power (W)',title=f'Input peak per leg = {a:g} V')
    ax.plot(loads,d['P_in_W'],color=navy,lw=1,label='Total input')
    ax.legend(ncol=3,fontsize=8)
axs[-1].set_xlabel('Load (Ω)')
save(fig,'loss')
