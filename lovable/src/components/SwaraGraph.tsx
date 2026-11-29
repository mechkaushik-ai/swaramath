import { useEffect, useMemo, useRef, useState } from 'react'
import { type Contour, SWARAS, api, mmss } from '@/lib/engine'

interface Props {
  songId: string
  separated: boolean
  duration: number
  tonicHz: number
  onTime: (t: number) => void
}

// One colour per part, used for its line on the graph and for its controls.
const COLOURS: Record<string, string> = {
  vocals: '#e4572e', mix: '#e4572e', bass: '#3a8dde', other: '#2a9d8f', drums: '#9b6dd6',
}
const LABELS: Record<string, string> = {
  vocals: 'Vocals', mix: 'Song', bass: 'Bass', other: 'Instruments', drums: 'Drums (no pitch)',
}
const PITCHED = new Set(['vocals', 'mix', 'bass', 'other'])
const W = 1200 // internal canvas width; CSS scales it to the card
const ROW_PX = 16 // every swara row stays readable, so the canvas grows with the range
const LEFT = 34
const BOTTOM = 22
const WINDOW_S = 12

const cents = (hz: number, sa: number) => 1200 * Math.log2(hz / sa)

/** Semitone range covering the 2nd..98th percentile of the shown contours, at least Sa..Sa'. */
function rowRange(contours: number[][], sa: number): [number, number] {
  const v = contours.flat().filter((f) => f > 0).map((f) => cents(f, sa) / 100).sort((a, b) => a - b)
  if (!v.length) return [-5, 13]
  const lo = Math.floor(v[Math.floor(v.length * 0.02)]) - 1
  const hi = Math.ceil(v[Math.floor(v.length * 0.98)]) + 1
  return [Math.max(-36, Math.min(lo, 0)), Math.min(36, Math.max(hi, 12))]
}

export function SwaraGraph({ songId, separated, duration, tonicHz, onTime }: Props) {
  const stems = separated ? ['vocals', 'other', 'bass', 'drums'] : ['mix']
  const [contours, setContours] = useState<Record<string, Contour>>({})
  const [on, setOn] = useState<Record<string, boolean>>(Object.fromEntries(stems.map((s) => [s, true])))
  const [playing, setPlaying] = useState(false)
  const [time, setTime] = useState(0)
  const [follow, setFollow] = useState(false) // false: whole song; true: 12 s window
  const audio = useRef<Record<string, HTMLAudioElement | null>>({})
  const canvas = useRef<HTMLCanvasElement>(null)
  const layer = useRef<HTMLCanvasElement | null>(null)

  useEffect(() => {
    for (const s of stems.filter((x) => PITCHED.has(x))) {
      api.pitch(songId, s === 'mix' ? 'vocals' : s)
        .then((c) => setContours((prev) => ({ ...prev, [s]: c })))
        .catch(() => undefined) // older songs have no accompaniment contours
    }
  }, [songId]) // eslint-disable-line react-hooks/exhaustive-deps

  const shown = stems.filter((s) => on[s] && contours[s])
  const shownKey = shown.join()
  const [lo, hi] = useMemo(
    () => rowRange(shown.map((s) => contours[s].pitch_hz), tonicHz),
    [shownKey, contours, tonicHz], // eslint-disable-line react-hooks/exhaustive-deps
  )
  const H = (hi - lo + 1) * ROW_PX + BOTTOM
  const y = (c: number) => (H - BOTTOM) - ((c / 100 - lo + 0.5) / (hi - lo + 1)) * (H - BOTTOM)
  const view = (t: number): [number, number] =>
    follow ? [Math.max(0, Math.min(t - WINDOW_S / 2, duration - WINDOW_S)), WINDOW_S] : [0, duration || 1]
  const x = (t: number, t0: number, span: number) => LEFT + ((t - t0) / span) * (W - LEFT)

  // Static layer (grid, labels, contours) is redrawn only when its inputs change, or every
  // frame in zoom mode where it scrolls; the playhead is drawn on top each frame.
  const drawLayer = (t: number) => {
    const c = (layer.current ??= document.createElement('canvas'))
    c.width = W; c.height = H
    const ctx = c.getContext('2d')!
    const [t0, span] = view(t)
    const dark = document.documentElement.classList.contains('dark')
    for (let k = lo; k <= hi; k++) {
      const yy = y(k * 100)
      const pc = ((k % 12) + 12) % 12
      ctx.strokeStyle = pc === 0 ? 'rgba(224,160,0,0.55)' : 'rgba(128,128,128,0.18)'
      ctx.beginPath(); ctx.moveTo(LEFT, yy); ctx.lineTo(W, yy); ctx.stroke()
      ctx.fillStyle = pc === 0 ? '#e0a000' : dark ? '#aaa' : '#666'
      ctx.font = pc === 0 ? 'bold 13px system-ui' : '12px system-ui'
      ctx.fillText(SWARAS[pc], 8, yy + 4)
    }
    const step = [1, 2, 5, 10, 15, 30, 60, 120].find((s) => span / s <= 12) ?? 300
    ctx.fillStyle = dark ? '#aaa' : '#666'
    ctx.font = '11px system-ui'
    for (let s = Math.ceil(t0 / step) * step; s <= t0 + span; s += step) {
      const xx = x(s, t0, span)
      ctx.strokeStyle = 'rgba(128,128,128,0.12)'
      ctx.beginPath(); ctx.moveTo(xx, 0); ctx.lineTo(xx, H - BOTTOM); ctx.stroke()
      ctx.fillText(mmss(s), xx - 10, H - 6)
    }
    for (const s of shown) {
      const { hop_s, pitch_hz } = contours[s]
      ctx.strokeStyle = COLOURS[s]
      ctx.lineWidth = s === 'vocals' || s === 'mix' ? 2 : 1.5
      ctx.beginPath()
      let pen = false
      const first = Math.max(0, Math.floor(t0 / hop_s))
      const last = Math.min(pitch_hz.length, Math.ceil((t0 + span) / hop_s))
      for (let i = first; i < last; i++) {
        const f = pitch_hz[i]
        const c0 = f > 0 ? cents(f, tonicHz) : NaN
        if (!(c0 / 100 >= lo - 0.5 && c0 / 100 <= hi + 0.5)) { pen = false; continue }
        const xx = x(i * hop_s, t0, span)
        if (pen) ctx.lineTo(xx, y(c0)); else ctx.moveTo(xx, y(c0))
        pen = true
      }
      ctx.stroke()
    }
  }

  const paint = (t: number) => {
    const ctx = canvas.current?.getContext('2d')
    if (!ctx) return
    if (follow || !layer.current) drawLayer(t)
    ctx.clearRect(0, 0, W, H)
    ctx.drawImage(layer.current!, 0, 0)
    const [t0, span] = view(t)
    const px = x(t, t0, span)
    ctx.strokeStyle = '#d33'
    ctx.lineWidth = 2
    ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, H - BOTTOM); ctx.stroke()
  }

  useEffect(() => { layer.current = null }, [shownKey, contours, lo, hi, follow, tonicHz, duration, H]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => paint(time))

  // Keep every stem's <audio> on the lead clock. Muted stems keep playing silently so that
  // switching one back on is instant, but a browser may still pause a muted or stalled element
  // (power saving, hidden tab, buffering), so while we are playing anything paused is resumed.
  useEffect(() => {
    let raf = 0
    const tick = () => {
      const lead = audio.current[stems[0]]
      if (lead && playing) {
        if (lead.ended) setPlaying(false)
        for (const s of stems) {
          const a = audio.current[s]
          if (!a || lead.ended) continue
          if (a.paused) void a.play().catch(() => undefined)
          // no re-seek while a seek is still loading, or a slow stream would never catch up
          if (a !== lead && !a.seeking && Math.abs(a.currentTime - lead.currentTime) > 0.1) a.currentTime = lead.currentTime
        }
        setTime(lead.currentTime)
        onTime(lead.currentTime)
      }
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  })

  const all = (f: (a: HTMLAudioElement) => void) =>
    stems.forEach((s) => { const a = audio.current[s]; if (a) f(a) })
  const toggle = () => {
    if (playing) all((a) => a.pause()); else all((a) => void a.play().catch(() => undefined))
    setPlaying(!playing)
  }
  const seek = (t: number) => {
    const v = Math.max(0, Math.min(duration, t))
    all((a) => { a.currentTime = v })
    setTime(v); onTime(v)
  }
  const setStem = (s: string, value: boolean) => {
    setOn((prev) => ({ ...prev, [s]: value }))
    const a = audio.current[s]
    if (a) a.muted = !value
  }
  const solo = (s: string) => stems.forEach((o) => setStem(o, o === s))

  const click = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    const px = ((e.clientX - r.left) / r.width) * W
    if (px < LEFT) return
    const [t0, span] = view(time)
    seek(t0 + ((px - LEFT) / (W - LEFT)) * span)
  }

  const btn = 'rounded-md border px-3 py-1.5 text-sm hover:bg-muted'
  return (
    <section className="rounded-xl border bg-card p-4 space-y-3" aria-label="Swara graph and player">
      <div className="flex flex-wrap items-center gap-3">
        <button className="rounded-md bg-primary px-4 py-1.5 text-sm font-medium text-primary-foreground" onClick={toggle}>
          {playing ? 'Pause' : 'Play'}
        </button>
        <span className="tabular-nums text-sm">{mmss(time)} / {mmss(duration)}</span>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={follow} onChange={(e) => setFollow(e.target.checked)} />
          Zoom to {WINDOW_S} s around the playhead
        </label>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {stems.map((s) => (
          <div key={s} className="flex items-center gap-2 rounded-md border-2 px-2 py-1" style={{ borderColor: COLOURS[s] }}>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={on[s]} onChange={(e) => setStem(s, e.target.checked)} />
              <span className="inline-block h-3 w-3 rounded-sm" style={{ background: COLOURS[s] }} />
              {LABELS[s]}
            </label>
            {stems.length > 1 && <button className={btn} onClick={() => solo(s)}>Solo</button>}
            <audio ref={(el) => { audio.current[s] = el }} src={api.audioUrl(songId, s)} preload="auto" />
          </div>
        ))}
        {stems.length > 1 && <button className={btn} onClick={() => stems.forEach((s) => setStem(s, true))}>All</button>}
      </div>
      <canvas ref={canvas} width={W} height={H} onClick={click}
        className="block h-auto w-full cursor-pointer rounded-md bg-background"
        role="img" aria-label="Pitch of each part over time, on swara rows relative to Sa" />
      <p className="text-xs text-muted-foreground">
        Rows are semitones from Sa (gold). Uppercase: shuddha (M: tivra), lowercase: komal (m: shuddha Ma).
        Click the graph to jump. Tick a part to hear and see it, Solo to hear it alone, All to bring every part back.
      </p>
    </section>
  )
}
