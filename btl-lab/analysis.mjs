// Integrate piecewise-linear voltage on actual simulator timestamps.
export function meter(freqs, duration, resistance, {linearProjection = false, complexProjection = false} = {}) {
  const bins = freqs.map(hz => ({hz, x:0, y:0}))
  let last, prev, total = 0, count = 0
  return (time, voltage) => {
    if (!Number.isFinite(time+voltage)) throw Error('Invalid simulator sample')
    if (last === undefined) {
      last = time
      prev = voltage
      return
    }
    if (time < last) throw Error('Simulator time reset')
    if (time === last) return
    const end = Math.min(time,duration)
    const dt = end-last
    const v = prev+(voltage-prev)*dt/(time-last)
    total += dt*(prev*prev+prev*v+v*v)/3
    for (const b of bins) {
      if (b.hz*(time-last)>=.5) throw Error('Frequency exceeds Nyquist limit')
      const w = 2*Math.PI*b.hz
      if (linearProjection) {
        // Exact sine/cosine integrals of the linear segment, centered at its midpoint.
        const a = w*dt/2
        const a2 = a*a
        const small = Math.abs(a) < .001
        const sinc = small ? 1-a2/6 : Math.sin(a)/a
        const slopeTerm = small ? a*(1/3-a2/30) : (Math.sin(a)-a*Math.cos(a))/a2
        const mean = (prev+v)*sinc/2
        const slope = (v-prev)*slopeTerm/2
        const angle = w*(last+end)/2
        const cos = Math.cos(angle), sin = Math.sin(angle)
        b.x += dt*(mean*cos-slope*sin)
        b.y += dt*(mean*sin+slope*cos)
      } else {
        b.x += dt*(prev*Math.cos(w*last)+v*Math.cos(w*end))/2
        b.y += dt*(prev*Math.sin(w*last)+v*Math.sin(w*end))/2
      }
    }
    count++
    last=end
    prev=v
    if (time>=duration) return bins.map(({hz,x,y})=>{
      const rms = Math.hypot(x,y)/duration*(hz ? Math.SQRT2 : 1)
      const watts = rms*rms/resistance
      const values = [hz,rms,watts,watts*duration,total/duration/resistance,count]
      if (complexProjection) {
        const scale = (hz ? Math.SQRT2 : 1) / duration
        values.push(x * scale, -y * scale)
      }
      return values
    })
  }
}

// RMS phasors use Re(V exp(iωt)). Refer harmonic n to n times the fundamental phase.
export function relativeHarmonic(bins, order) {
  const [, fundamental, , , , , fundamentalReal, fundamentalImag] = bins[1]
  const [, , , , , , real, imag] = bins[order]
  const angle = order * Math.atan2(fundamentalImag, fundamentalReal)
  const cos = Math.cos(angle)
  const sin = Math.sin(angle)
  return [(real * cos + imag * sin) / fundamental, (imag * cos - real * sin) / fundamental]
}
