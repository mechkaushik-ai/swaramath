import { useCallback, useEffect, useState } from 'react'
import { EngineStatus } from '@/components/EngineStatus'
import { Heatmap } from '@/components/Heatmap'
import { InstrumentTimeline } from '@/components/InstrumentTimeline'
import { Library } from '@/components/Library'
import { PatternExplorer } from '@/components/PatternExplorer'
import { RagaTable } from '@/components/RagaTable'
import { SwaraGraph } from '@/components/SwaraGraph'
import { TonicPanel } from '@/components/TonicPanel'
import { UploadCard } from '@/components/UploadCard'
import { type Report, type SongRow, SWARAS, api, maskToSwaras } from '@/lib/engine'

export default function Index() {
  const [songs, setSongs] = useState<SongRow[]>([])
  const [songId, setSongId] = useState<string | null>(null)
  const [report, setReport] = useState<Report | null>(null)
  const [tdms, setTdms] = useState<number[][]>([])
  const [time, setTime] = useState(0)
  const [tab, setTab] = useState<'song' | 'patterns'>('song')
  const [error, setError] = useState('')

  const refreshSongs = useCallback(() => { api.songs().then(setSongs).catch(() => setSongs([])) }, [])
  useEffect(refreshSongs, [refreshSongs])
  useEffect(() => {
    if (!songId) { setReport(null); return }
    setError('')
    Promise.all([api.report(songId), api.tdms(songId)])
      .then(([r, t]) => { setReport(r); setTdms(t.tdms) })
      .catch((e) => setError(String(e)))
  }, [songId])

  const override = async (hz: number | null) => {
    if (!songId) return
    setReport(await api.setTonic(songId, hz))
    setTdms((await api.tdms(songId)).tdms)
    refreshSongs()
  }
  const open = (id: string) => { setSongId(id); setTab('song') }

  const t = report?.tonal_analysis
  const tabBtn = (k: 'song' | 'patterns', label: string) => (
    <button aria-pressed={tab === k} onClick={() => setTab(k)}
      className={`rounded-md px-3 py-1.5 text-sm ${tab === k ? 'bg-primary text-primary-foreground' : 'hover:bg-muted'}`}>{label}</button>
  )

  return (
    <main className="mx-auto max-w-7xl space-y-4 p-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">SwaraMath</h1>
          <p className="text-sm text-muted-foreground">Tonic, raga, swaras and rhythm as numbers. Your audio stays on your computer.</p>
        </div>
        <nav className="flex gap-1">{tabBtn('song', 'Song')}{tabBtn('patterns', 'Pattern explorer')}</nav>
      </header>
      <EngineStatus onChange={refreshSongs} />
      <UploadCard onDone={(id) => { refreshSongs(); open(id) }} />

      {tab === 'patterns' && <PatternExplorer onOpen={open} />}
      {tab === 'song' && (
        <div className="grid gap-4 lg:grid-cols-[16rem_1fr]">
          <Library songs={songs} selected={songId} onSelect={setSongId}
            onRemoved={() => { setSongId(null); refreshSongs() }} />
          <div className="min-w-0 space-y-4">
            {error && <p className="text-sm text-destructive">{error}</p>}
            {!report && !error && <p className="text-muted-foreground">Analyse a song or pick one from the library.</p>}
            {report && t && (
              <>
                <section className="rounded-xl border bg-card p-4">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <h2 className="text-xl font-semibold">{report.metadata.title}{' '}
                      <span className="text-sm font-normal text-muted-foreground">{report.metadata.analysis_profile}</span></h2>
                    <div className="flex gap-2 text-sm">
                      <a className="underline" href={api.exportUrl(report.metadata.song_id, 'json')} target="_blank" rel="noreferrer">Export JSON</a>
                      <a className="underline" href={api.exportUrl(report.metadata.song_id, 'csv')} target="_blank" rel="noreferrer">Export CSV</a>
                    </div>
                  </div>
                  <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
                    <dt className="text-muted-foreground">Top raga</dt><dd className="font-medium">{t.scale_candidates.ragas[0]?.name ?? 'none'}</dd>
                    <dt className="text-muted-foreground">Scale</dt><dd>{maskToSwaras(t.bitmask)} <span className="text-muted-foreground">(mask {t.bitmask})</span></dd>
                    <dt className="text-muted-foreground">Thaat</dt><dd>{t.scale_candidates.thaats.join(', ') || 'none'}</dd>
                    <dt className="text-muted-foreground">Entropy</dt><dd>{t.entropy_bits.toFixed(2)} bits</dd>
                    <dt className="text-muted-foreground">Tempo</dt><dd>{report.rhythm_analysis.bpm.toFixed(1)} BPM, drift {report.rhythm_analysis.drift_cv.toFixed(3)}</dd>
                  </dl>
                </section>
                {t.tonic.hz ? (
                  <SwaraGraph key={`${report.metadata.song_id}-${t.tonic.hz}`} songId={report.metadata.song_id}
                    separated={report.metadata.stems_dir !== null} duration={report.metadata.duration_s}
                    tonicHz={t.tonic.hz} onTime={setTime} />
                ) : <p className="text-muted-foreground">No tonic found, so there is no swara graph. Set Sa in the tonic panel.</p>}
                <TonicPanel report={report} onOverride={override} />
                <InstrumentTimeline instruments={report.instruments} sections={report.sections}
                  duration={report.metadata.duration_s} time={time} ran={report.provenance.instruments !== null} />
                <RagaTable ragas={t.scale_candidates.ragas} />
                <section className="flex flex-wrap gap-6 rounded-xl border bg-card p-4">
                  <Heatmap matrix={t.markov_12x12} labels={SWARAS} title="Markov transitions (from row to column)" />
                  <Heatmap matrix={tdms} title="TDMS (pitch at t vs t + 0.3 s)" />
                </section>
              </>
            )}
          </div>
        </div>
      )}
    </main>
  )
}
