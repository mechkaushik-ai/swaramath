import type { Instrument, Section } from '@/lib/engine'

interface Props { instruments: Instrument[]; sections: Section[]; duration: number; time: number; ran: boolean }

const SECTION_COLOURS = ['bg-amber-300', 'bg-sky-300', 'bg-emerald-300', 'bg-rose-300', 'bg-violet-300']

export function InstrumentTimeline({ instruments, sections, duration, time, ran }: Props) {
  const pct = (t: number) => `${(100 * t) / Math.max(duration, 1e-9)}%`
  const row = 'grid grid-cols-[10rem_1fr] items-center gap-2 text-sm'
  const track = 'relative h-6 rounded bg-muted overflow-hidden'
  const playhead = <div className="absolute top-0 h-full w-0.5 bg-red-600" style={{ left: pct(time) }} />
  return (
    <section className="rounded-xl border bg-card p-4 space-y-2" aria-label="Sections and instruments">
      <h3 className="text-lg font-semibold">Sections and instruments</h3>
      <div className={row}>
        <span className="text-muted-foreground">sections</span>
        <div className={track}>
          {sections.map((s, i) => (
            <div key={i}
              className={`absolute top-0 h-full border-r border-background px-1 text-xs leading-6 text-black ${SECTION_COLOURS[(s.label.charCodeAt(0) - 65) % SECTION_COLOURS.length]}`}
              style={{ left: pct(s.start), width: pct(s.end - s.start) }}
              title={`${s.label}: ${s.bpm} BPM, swaras ${s.dominant_swaras.join(' ')}, ${s.entropy_bits} bits`}>{s.label}</div>
          ))}
          {playhead}
        </div>
      </div>
      {instruments.map((inst) => (
        <div className={row} key={inst.name}>
          <span className="truncate">{inst.name} <span className="text-muted-foreground">{Math.round(inst.mean_confidence * 100)}%</span></span>
          <div className={track}>
            {inst.active_intervals.map(([a, b], i) => (
              <div key={i} className="absolute top-1 h-4 rounded-sm bg-primary/70"
                style={{ left: pct(a), width: pct(Math.min(b, duration) - a) }} />
            ))}
            {playhead}
          </div>
        </div>
      ))}
      {instruments.length === 0 && (
        <p className="text-sm text-muted-foreground">{ran
          ? 'No instrument was confident enough to show.'
          : 'Instrument tagging did not run: the engine lacks the instruments extra. Rebuild it, then analyse the song again.'}</p>
      )}
    </section>
  )
}
