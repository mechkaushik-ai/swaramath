import { useRef, useState } from 'react'
import type { Report } from '../api'

interface Props {
  report: Report
  onOverride: (hz: number | null) => Promise<void>
}

// Drone (Sa, Pa, upper Sa) for checking the tonic by ear, plus candidates and manual override.
export function TonicPanel({ report, onOverride }: Props) {
  const { tonic, tonic_candidates } = report.tonal_analysis
  const ctxRef = useRef<{ ctx: AudioContext; stop: () => void } | null>(null)
  const [hz, setHz] = useState(tonic.hz?.toFixed(2) ?? '')
  const [busy, setBusy] = useState(false)
  const [droning, setDroning] = useState(false)

  const drone = () => {
    if (ctxRef.current) { ctxRef.current.stop(); ctxRef.current = null; setDroning(false); return }
    if (!tonic.hz) return
    const ctx = new AudioContext()
    const gain = ctx.createGain()
    gain.gain.value = 0.08
    gain.connect(ctx.destination)
    const oscs = [1, 1.5, 2].map((r) => {
      const o = ctx.createOscillator()
      o.type = 'sawtooth'
      o.frequency.value = tonic.hz! * r
      o.connect(gain)
      o.start()
      return o
    })
    ctxRef.current = { ctx, stop: () => { oscs.forEach((o) => o.stop()); void ctx.close() } }
    setDroning(true)
  }

  const apply = async (value: number | null) => {
    setBusy(true)
    try { await onOverride(value) } finally { setBusy(false) }
  }

  return (
    <section className="tonic" aria-label="Tonic">
      <h3>Tonic: {tonic.hz ? `${tonic.hz.toFixed(2)} Hz` : 'none'} <small>({tonic.source}, {Math.round(tonic.confidence * 100)}%)</small></h3>
      <button onClick={drone}>{droning ? 'Stop drone' : 'Play Sa drone'}</button>
      <div className="candidates">
        {tonic_candidates.map((c) => (
          <button key={c.rotation} disabled={busy} onClick={() => apply(c.hz)}
            title={c.rotation}>{c.hz.toFixed(1)} Hz · {Math.round(c.confidence * 100)}%</button>
        ))}
      </div>
      <form onSubmit={(e) => { e.preventDefault(); void apply(hz === '' ? null : Number(hz)) }}>
        <label>Override Sa (Hz) <input value={hz} onChange={(e) => setHz(e.target.value)} inputMode="decimal" /></label>
        <button disabled={busy}>Re-score</button>
        <button type="button" disabled={busy} onClick={() => apply(null)}>Re-estimate</button>
      </form>
    </section>
  )
}
