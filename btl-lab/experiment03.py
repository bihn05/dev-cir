"""Matched, forward-active DC transfer model for experiment 03."""
import csv
from pathlib import Path
import numpy as np
from scipy.special import wrightomega
from quiescent import VT, IS, BETA, DIODE_IS, DIODE_N, DIODE_RS

FEEDS = [47, 68, 100, 150, 220, 330, 470, 680, 1000, 1500, 2200, 3300,
         4700, 6800, 10000, 15000, 24760, 47000, 100000]
EMITTER = 1

def branch(output, drive, feed):
    low = np.zeros_like(output)
    high = np.full_like(output, 1.)
    gain = EMITTER*(1+1/BETA)/VT
    for _ in range(30):
        drop = (low+high)/2
        collector = wrightomega(np.log(IS*gain)+(drive+drop-output)/VT)/gain
        diode_gain = DIODE_RS/(DIODE_N*VT)
        diode = wrightomega(np.log(DIODE_IS*diode_gain)+
                            (drop+DIODE_RS*DIODE_IS)/(DIODE_N*VT))/diode_gain-DIODE_IS
        feed_current = (12-drive-drop)/feed
        excess = diode+collector/BETA > feed_current
        high = np.where(excess, drop, high)
        low = np.where(excess, low, drop)
    return collector, feed_current

def measure(feed, amplitude):
    phase = 2*np.pi*np.arange(512)/512
    drive = 6+amplitude*np.sin(phase)
    low = np.full_like(drive, 3.)
    high = np.full_like(drive, 9.)
    for _ in range(28):
        output = (low+high)/2
        upper, _ = branch(output, drive, feed)
        lower, _ = branch(12-output, 12-drive, feed)
        rising = (upper-lower)*(1+1/BETA) > (output-6)/3.4
        low = np.where(rising, output, low)
        high = np.where(rising, high, output)
    spectrum = np.abs(np.fft.rfft(2*(output-6)))*2/len(output)
    idle, bias = branch(np.array([6.]), np.array([6.]), feed)
    return 24*(idle[0]+bias[0]), 100*np.linalg.norm(spectrum[2:11])/spectrum[1], spectrum[1]/np.sqrt(2)

if __name__ == '__main__':
    target = Path(__file__).with_name("experiment03.csv")
    temporary = target.with_suffix(".csv.tmp")
    with temporary.open("w") as stream:
        writer = csv.writer(stream)
        writer.writerow(['feed_ohm','input_peak_V','idle_W','THD_H2_H10_pct','load_H1_Vrms'])
        for feed in FEEDS:
            for amplitude in (.1,.5,1.227):
                writer.writerow([feed,amplitude,*measure(feed, amplitude)])
    temporary.replace(target)
