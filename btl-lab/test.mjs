import assert from 'node:assert/strict'
import {meter, relativeHarmonic} from './analysis.mjs'
const sample=meter([0,100,200,300],.1,6.8)
let rows
for(let i=0;i<=20000;i++){
  const t=i/200000
  rows=sample(t,1+2*Math.sin(200*Math.PI*t)+.5*Math.cos(600*Math.PI*t))
}
for(const [i,meanSquare] of [1,2,0,.125].entries()){
  const expected=[Math.sqrt(meanSquare),meanSquare/6.8,meanSquare/68,3.125/6.8]
  expected.forEach((v,j)=>assert.ok(Math.abs(rows[i][j+1]-v)<.00001))
}
console.table(rows)

// A linear ramp has an analytic fundamental. The final step crosses the window edge.
const ramp = meter([100], .01, 1, {linearProjection: true})
ramp(0, 0)
ramp(.003, .3)
ramp(.0075, .75)
const [[, rampRms, , , rampMeanSquare]] = ramp(.012, 1.2)
assert.ok(Math.abs(rampRms - Math.SQRT2/(2*Math.PI)) < 1e-12)
assert.ok(Math.abs(rampMeanSquare - 1/3) < 1e-12)

// A change in the window's starting phase must leave the relative phasors unchanged.
for (const startPhase of [.41, -1.2]) {
  const project = meter([0, 100, 200, 300, 400, 500], .02, 1, {linearProjection: true, complexProjection: true})
  let bins
  for (let i = 0; i <= 10000; i++) {
    const time = i / 500000
    const phase = 200 * Math.PI * time + startPhase
    const voltage = 2 * (Math.cos(phase) + .004 * Math.cos(3 * phase + .8) + .0015 * Math.cos(5 * phase - 2.4))
    bins = project(time, voltage)
  }
  for (const [order, amplitude, phase] of [[3, .004, .8], [5, .0015, -2.4]]) {
    const [real, imag] = relativeHarmonic(bins, order)
    assert.ok(Math.abs(real - amplitude * Math.cos(phase)) < 1e-7)
    assert.ok(Math.abs(imag - amplitude * Math.sin(phase)) < 1e-7)
  }
}
