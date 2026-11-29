import type { Instrument, Section } from '../api'

interface Props { instruments: Instrument[]; sections: Section[]; duration: number; time: number; ran: boolean }

export function InstrumentTimeline({ instruments, sections, duration, time, ran }: Props) {
  const pct = (t: number) => `${(100 * t) / Math.max(duration, 1e-9)}%`
  return (
    <section className="timeline" aria-label="Sections and instruments">
      <div className="row">
        <span className="name">sections</span>
        <div className="track">
          {sections.map((s, i) => (
            <div key={i} className={`bar sec-${s.label}`} style={{ left: pct(s.start), width: pct(s.end - s.start) }}
              title={`${s.label}: ${s.bpm} BPM, swaras ${s.dominant_swaras.join(' ')}, ${s.entropy_bits} bits`}>{s.label}</div>
          ))}
          <div className="playhead" style={{ left: pct(time) }} />
        </div>
      </div>
      {instruments.map((inst) => (
        <div className="row" key={inst.name}>
          <span className="name">{inst.name} <small>{Math.round(inst.mean_confidence * 100)}%</small></span>
          <div className="track">
            {inst.active_intervals.map(([a, b], i) => (
              <div key={i} className="bar" style={{ left: pct(a), width: pct(Math.min(b, duration) - a) }} />
            ))}
            <div className="playhead" style={{ left: pct(time) }} />
          </div>
        </div>
      ))}
      {instruments.length === 0 && (
        <p className="muted">{ran
          ? 'No instrument was confident enough to show.'
          : 'Instrument tagging did not run: the backend lacks the instruments extra. Rebuild it, then analyse the song again.'}</p>
      )}
    </section>
  )
}
