import { useEffect, useRef, useState } from 'react'
import { STEMS, api } from '../api'

interface Props {
  songId: string
  separated: boolean
  duration: number
  onTime: (t: number) => void
}

// One <audio> per stem, kept in sync with the first; each has its own gain and mute.
export function StemMixer({ songId, separated, duration, onTime }: Props) {
  const names = separated ? [...STEMS] : ['mix']
  const refs = useRef<Record<string, HTMLAudioElement | null>>({})
  const [playing, setPlaying] = useState(false)
  const [time, setTime] = useState(0)
  const [gain, setGain] = useState<Record<string, number>>({})

  useEffect(() => {
    let raf = 0
    const tick = () => {
      const lead = refs.current[names[0]]
      if (lead) {
        setTime(lead.currentTime)
        onTime(lead.currentTime)
        for (const n of names.slice(1)) {
          const a = refs.current[n]
          if (a && Math.abs(a.currentTime - lead.currentTime) > 0.05) a.currentTime = lead.currentTime
        }
      }
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  })

  const all = (f: (a: HTMLAudioElement) => void) =>
    names.forEach((n) => { const a = refs.current[n]; if (a) f(a) })
  const toggle = () => {
    if (playing) all((a) => a.pause())
    else all((a) => void a.play())
    setPlaying(!playing)
  }
  const seek = (t: number) => all((a) => { a.currentTime = t })

  return (
    <section className="mixer" aria-label="Stem mixer">
      <button onClick={toggle}>{playing ? 'Pause' : 'Play'}</button>
      <input type="range" min={0} max={duration} step={0.05} value={time}
        onChange={(e) => seek(Number(e.target.value))} aria-label="Seek" />
      <span>{time.toFixed(1)} / {duration.toFixed(1)} s</span>
      <div className="stems">
        {names.map((n) => (
          <label key={n}>
            {n}
            <input type="range" min={0} max={1} step={0.01} value={gain[n] ?? 1}
              onChange={(e) => {
                const v = Number(e.target.value)
                setGain({ ...gain, [n]: v })
                const a = refs.current[n]
                if (a) a.volume = v
              }} />
            <audio ref={(el) => { refs.current[n] = el }} src={api.audioUrl(songId, n)} preload="auto" />
          </label>
        ))}
      </div>
    </section>
  )
}
