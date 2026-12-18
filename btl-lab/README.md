# BTL lab

From this directory, configure the unpacked CircuitJS build and start the lab with Python 3.9+:

```sh
python3 configure_circuitjs.py "/path/to/CircuitJS/resources/app/war"
python3 lab.py
```

Pass the directory containing `circuitjs.html` and either `circuitjs117/`
or `circuitjs1/`. The script writes the absolute path to the Git-ignored
`.circuitjs-war.local`. Run it again and restart the lab to change the path.

The lab reads `CIRCUITJS_WAR` first, then `.circuitjs-war.local`, then the
legacy `.circuitjs-war`, and finally the shared `.circuitjs-war.shared`.
Leave the shared setting blank when installations vary by machine. For a
shared installation, put one path on a non-comment line. Relative file
settings resolve from the lab directory. The home page and saved results
are available before CircuitJS is configured.

Keep the terminal open. The server binds to a random loopback port, prints its URL and opens your browser. Ctrl+C stops it. The home page displays 工作进度.md and lists the CSV files in this directory. Refresh after an update to see the current notes and results. Open a result to view its table, the line charts for the supported experiment columns, or download the CSV.

## Quiescent comparison

The quiescent power page sweeps all four emitter resistors together from 1 Ω to 22 Ω in 1 Ω steps. Collectors connect directly to the rails. Each bias network uses two 1N4148 diodes from the original circuit with their junction driven at 6 V. Two 24.76 kΩ resistors feed each network from the 12 V and ground rails. The input is configured for 100 Hz with zero AC amplitude during the idle test.

Each CircuitJS point discards 10 ms and averages supply power over the next 10 ms. Total power includes the bias feeds. Run python3 quiescent.py to regenerate adjusted.xml (1 Ω per emitter) and dc-estimates.csv (all 22 points). The CSV uses a symmetric DC approximation with the installed diode and transistor model parameters. It omits numerical leakage and mismatch.

## Separate AC lab (original circuit)

Choose one slider and a linear range. One point uses From. The other settings come from btlamp.xml, a copy of ~/Desktop/dev-cir/btlamp. Each point reimports this snapshot, including saved initial conditions. Changes made inside the iframe are discarded. Leave the tab active and avoid editing during measurements. Stop preserves completed rows for CSV download.

The controller reads element 5, the differential 6.8 Ω load, via CircuitJS1.ontimestep. Element indices, linked slider groups, load resistance and 100 Hz input are specific to this snapshot. Update lab.py and lab.mjs if replacing it.

Enter frequencies in Hz separated by commas. Include 0 for DC. Choose a measurement duration containing whole cycles of the input and every requested tone. The default 100 ms window resolves 10 Hz bins. Increase settling time if results drift. Keep frequencies well below Nyquist for accuracy.

The meter integrates sine and cosine projections over actual simulation timestamps. W is per-tone RMS voltage squared divided by 6.8. J is that power times the measurement duration. Total W includes DC and all frequencies and repeats on each row for a point. Do not sum that column. Results measure load dissipation, not supply consumption.

Run `node test.mjs` to check the meter against synthetic DC and harmonic signals.

## 03 · Bias resistor tradeoff

Open Experiment 03 from the lab home page. This sweep keeps the 100 Hz
input at 6 V DC offset and fixes the emitter resistors at 1 Ω. Each setting
uses the same resistance for all four 1N4148 feed resistors. It measures
idle power at zero drive and THD from harmonics 2 through 10 across the
6.8 Ω load. The fundamental output RMS is included to show gain changes.
Idle power includes the collector and diode-feed currents from the 12 V
rail. It excludes the independent input source.

The supplied CSV comes from a matched, forward-active transistor model
with ideal input drive. Regenerate it with python3 experiment03.py
(NumPy and SciPy). The model uses 0.100, 0.500 and 1.227 V peak per leg.
The last is the input amplitude saved in btlamp.xml. The CircuitJS page
lets you change amplitude and measures the actual simulator waveform.

Experiment 03 is complete for the current simulation scope. The provisional
setting is 100 Ω per feed for Experiment 04. CircuitJS gives 1.433 W idle
power and 1.511% THD at 1.227 V peak per leg. Model and CircuitJS results are
available on the lab home page. Clear the feed resistance field to run the
full sweep again.

## 03B · Buffered bias

Open 03B from the lab home page. Each half bridge uses an NPN and a PNP
emitter follower between the bias arms and the matching power transistors.
The driver collectors connect to the corresponding supply rails. A second
1N4148 in each bias arm compensates the extra base–emitter drop. Driver
beta is 100 in the simulation and power transistor beta is 300.

The page uses the same excitation, load and measurement windows as 03.
In addition to idle power, THD and fundamental RMS, it reports the mean
absolute driven base current per transistor for each group of four.
The driver and power base sense resistors are 1 Ω and 0.1 Ω respectively.
The starting feed resistance is 100 Ω, matching the provisional 03 baseline.

## 04A · Static load regulation

Open 04A from the lab home page. It fixes the 03B buffered circuit at 12 V
supply, 6 V input offset, 1 Ω emitter and 150 Ω bias feed resistors.
The input stays at 100 Hz and 1.227 V peak per leg. The 6.8 Ω baseline
is part of the 1–1000 Ω sweep. Each decade uses 1, 1.5, 2, 2.2, 3.3, 4.7,
6.8 and 8.2 times its scale. For the no-load reference, an ideal voltmeter replaces the load resistor.
Both differential voltmeters have infinite input resistance throughout the sweep.

Each point settles for 20 ms, then measures the differential output over
two whole input cycles (20 ms) of simulation time. The maximum numerical
timestep is 20 µs. The table includes the 100 Hz fundamental
RMS voltage, total RMS voltage including DC and harmonics, absolute peak
load current and fundamental retention relative to open circuit. The
saved-result charts use a logarithmic resistance axis.

## 04B · Output resistance

Open 04B from the lab home page to compare the effective 100 Hz output
resistance calculated from 04A with the measured open-circuit fundamental
and with the 1 kΩ fundamental as a reference. The plot uses a logarithmic
load axis. Run `python3 experiment04b.py` with Matplotlib to regenerate
the data and PNG after updating the 04A CSV.

## 04C · Power efficiency

Run 04C from the home page for the same 03B circuit, fixed settings and
loads as 04A. It computes load power as total differential RMS voltage
squared over resistance. It averages signed 12 V supply current over the
same two cycles, then multiplies by 12 V for DC input power. Efficiency is
the load power divided by that DC input power. The independent input
sources are outside that denominator. Open circuit has zero load power
and still records the driven supply consumption.

## 04D-1 · Load distortion at fixed input amplitudes

Use the 03B buffered bias and the other 04A settings. Sweep 1, 3.3, 6.8,
8.2, 22 and 150 Ω plus open circuit at each of 1.227, 0.5 and 0.1 V peak
per input leg. Each point settles for 20 ms and is measured over two
whole 100 Hz cycles. Report fundamental RMS and harmonics 2, 3 and 5 in
dBc relative to the same point's fundamental (0 dBc). THD sums harmonics
2 to 10 in quadrature and divides by the fundamental. Open circuit is
tabulated separately from the finite-load charts.

## 04D-2 · Distortion versus input amplitude

Keep the 04D-1 setup and test 3.3, 6.8 and 150 Ω with 0.02, 0.05, 0.1,
0.2, 0.3, 0.5, 0.8, 1.227, 1.5, 2, 3 and 4 V peak per input leg.
Harmonics use the same 0 dBc reference and THD definition as 04D-1. The
result page plots the sweeps against logarithmic input amplitude and
marks the lowest sampled THD for each load.

## 04D-3 · Load-current sweep at constant output voltage

Open 04D-3 from the lab home page. The scan first measures the collector
current of each output transistor with zero input at 22 Ω. It then visits
each load in ascending order (1, 2.2, 3.3, 4.7, 6.8, 8.2, 15, 22, 33,
47 and 150 Ω), stepping the output through 0.1, 0.5 and 1.0 V AC RMS.
The 1.0 V points at 1 and 2.2 Ω are skipped. Drive calibration uses the
measured differential output with a relative tolerance of 0.02%.

The six figures on the 04D-3+ web page use measured load RMS current. D3-03 uses a log current
axis. D3-01 and D3-02 display harmonics in dBc, D3-04 uses differential
fundamental gain in dB, and D3-05 reports the mean of the two legs' base-to-base
peak-to-peak voltage excursions. D3-06 shows the time for which both output
transistors in a leg exceed 1% of their respective idle collector currents,
averaged over the two legs. The second panel checks a 5% threshold. The
CSV preserves leg-level measurements and minimum collector currents.

The web figures refresh after replacing `experiment04d3-circuitjs.csv` with a new scan.

## 04D-3+ · Harmonic Phase & Cancellation

The 04D-3+ page combines the original six figures with magnitude, phase,
signed harmonic components, and timestep comparison charts. The scan sets
the differential 100 Hz **fundamental RMS** to 0.1, 0.5 or 1.0 V at 15,
18, 20, 21, 22, 23, 24, 27 and 33 Ω. Each of the four fixed timestep settings
(20, 10, 5 and 2.5 µs) uses a fresh drive calibration, the same 20 ms settling
interval, and the same following 20 ms projection interval.

Let `Vn` denote the RMS phasor with the `Re(Vn exp(i n ω t))` convention.
The saved `H3_*_rel` and `H5_*_rel` columns are the real and imaginary parts
of `Cn = (Vn / |V1|) exp(-i n arg V1)`. Multiplying them by `V1_Vrms`
gives the in-phase and quadrature RMS voltages. The page shows the components
in ppm of the fundamental and plots the complex distance between adjacent
timestep results. Save a replacement scan as `experiment04d3plus-circuitjs.csv`
to update the page.

## 04E-1 · Differential voltage gain contours

Open 04E-1 from the lab home page. The saved grid covers 12 resistive loads
and 12 per-leg input peaks. Both RMS columns report the 100 Hz fundamental.
Use `experiment04e1-circuitjs.csv` for the 144 loaded measurements and
`experiment04e1-reference.json` for the independently measured open-circuit
voltage at each drive level. The scan uses a 20 µs timestep, discards the
first 20 ms, and projects the following two full cycles.

The model uses the small-signal output resistance of 3.167 Ω. In the linear
load-current/load-voltage plane, `G_d = V_L / (V_L + I_L R_out)` gives rays
with slope `R_out * g / (1 - g)`, where `g = 10 ** (gain_dB / 20)`.
The main figure labels -0.5, -1, -2, -3, -4, -6, -8, -10 and -12 dB.
Run `MPLBACKEND=Agg python3 plot04e1.py` with Matplotlib to regenerate it.

The interactive validation plots show the measured gain `V_L / V_oc`
and relative loaded-voltage prediction error over the original load and
drive grid. Move the pointer or use the arrow keys to inspect a sampled point.

Run `MPLBACKEND=Agg python3 residual04e1.py` with NumPy and Matplotlib to
regenerate the resistance map, signed residual curves, measured versus
ideal gain overlay and the per-point CSV from the saved 04E-1 data.

## 04E-2 · THD and H3 cancellation

Run `python3 experiment04e2.py` and then `MPLBACKEND=Agg python3 plot04e2.py`
with NumPy, SciPy and Matplotlib. The matched quasi-static grid uses
quarter-cycle symmetry and a first-order correction for driver base loading.
The markers interpolate the 2.5 µs CircuitJS runs from 04D-3+.

### 04E-3 / 04E-4

With the 04E-2 model CSV in place, run `python3 experiment04e34.py` and
`MPLBACKEND=Agg python3 plot04e34.py`. Open `/04e34.html` in the lab.
The scripts use NumPy, SciPy and Matplotlib. The 04D-3+ CSV supplies the
CircuitJS markers. The matched model supplies the continuous curves.

### 04E-5

Run `python3 experiment04e5.py` after 04E-3/4, then
`MPLBACKEND=Agg python3 plot04e5.py`. Open `/04e5.html`.
The power CSV keeps the original grid. The extra CSV samples 4 and 8.1 Ω
separately. Positive source power means delivery. Efficiency is a fraction
and THD is in percent.

### 04E-6

After 04E-5, run `python3 experiment04e6.py` then
`MPLBACKEND=Agg python3 plot04e6.py`. Open `/04e6.html`.
The stress CSV covers the original grid. The signed cycle CSV contains eight
selected conditions with 512 samples plus the repeated endpoint per period.
The TO-92 limits provide screening only. The model does not establish SOA.
