import { useEffect, useRef, useState } from 'react'
import type { Report } from '@/lib/engine'

interface Props {
  report: Report
  onOverride: (hz: number | null) => Promise<void>
}

// Drone (Sa, Pa, upper Sa) for checking the tonic by ear, plus candidates and a manual override.
export function TonicPanel({ report, onOverride }: Props) {
  const { tonic, tonic_candidates } = report.tonal_analysis
  const drone = useRef<(() => void) | null>(null)
  const [hz, setHz] = useState(tonic.hz?.toFixed(2) ?? '')
  const [busy, setBusy] = useState(false)
  const [droning, setDroning] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => setHz(tonic.hz?.toFixed(2) ?? ''), [tonic.hz])
  useEffect(() => () => drone.current?.(), [])

  const toggleDrone = () => {
    if (drone.current) { drone.current(); drone.current = null; setDroning(false); return }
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
    drone.current = () => { oscs.forEach((o) => o.stop()); void ctx.close() }
    setDroning(true)
  }

  const apply = async (value: number | null) => {
    if (value !== null && !(value >= 20 && value <= 2000)) { setError('Sa must be between 20 and 2000 Hz.'); return }
    setError(''); setBusy(true)
    try { await onOverride(value) } catch (e) { setError(String(e)) } finally { setBusy(false) }
  }

  const btn = 'rounded-md border px-3 py-1.5 text-sm hover:bg-muted disabled:opacity-50'
  return (
    <section className="rounded-xl border bg-card p-4 space-y-3" aria-label="Tonic">
      <h3 className="text-lg font-semibold">
        Tonic (Sa): {tonic.hz ? `${tonic.hz.toFixed(2)} Hz` : 'none'}{' '}
        <span className="text-sm font-normal text-muted-foreground">({tonic.source}, {Math.round(tonic.confidence * 100)}%)</span>
      </h3>
      <div className="flex flex-wrap gap-2">
        <button className={btn} onClick={toggleDrone} disabled={!tonic.hz}>{droning ? 'Stop drone' : 'Play Sa drone'}</button>
        {tonic_candidates.map((c) => (
          <button key={c.rotation} className={btn} disabled={busy} onClick={() => void apply(c.hz)} title={c.rotation}>
            {c.hz.toFixed(1)} Hz · {Math.round(c.confidence * 100)}%
          </button>
        ))}
      </div>
      <form className="flex flex-wrap items-end gap-2" onSubmit={(e) => { e.preventDefault(); void apply(hz === '' ? null : Number(hz)) }}>
        <label className="flex flex-col text-sm">
          Override Sa (Hz)
          <input className="mt-1 w-32 rounded-md border bg-background px-2 py-1" value={hz}
            onChange={(e) => setHz(e.target.value)} inputMode="decimal" />
        </label>
        <button className={btn} disabled={busy}>Re-score</button>
        <button type="button" className={btn} disabled={busy} onClick={() => void apply(null)}>Re-estimate</button>
      </form>
      {error && <p className="text-sm text-destructive">{error}</p>}
    </section>
  )
}
