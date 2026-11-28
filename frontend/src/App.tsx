import { useCallback, useEffect, useState } from 'react'
import { type Report, type SongRow, SWARAS, api, maskToSwaras } from './api'
import { Heatmap } from './components/Heatmap'
import { InstrumentTimeline } from './components/InstrumentTimeline'
import { PatternExplorer } from './components/PatternExplorer'
import { PitchView } from './components/PitchView'
import { StemMixer } from './components/StemMixer'
import { TonicPanel } from './components/TonicPanel'

function Upload({ onDone }: { onDone: (id: string) => void }) {
  const [file, setFile] = useState<File | null>(null)
  const [separate, setSeparate] = useState(true)
  const [status, setStatus] = useState('')
  const start = async () => {
    if (!file) return
    const job = await api.upload(file, separate)
    const es = api.events(job.job_id)
    es.onmessage = (e) => {
      const j = JSON.parse(e.data)
      setStatus(j.status === 'error' ? `Error: ${j.error}` : `${j.status}${j.stage ? `: ${j.stage}` : ''}`)
      if (j.status === 'done' || j.status === 'error') es.close()
      if (j.status === 'done') onDone(j.song_id)
    }
  }
  return (
    <section className="upload" aria-label="Upload">
      <input type="file" accept="audio/*" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      <label><input type="checkbox" checked={separate} onChange={(e) => setSeparate(e.target.checked)} /> Separate stems (slow on CPU)</label>
      <button disabled={!file} onClick={() => void start()}>Analyze</button>
      <span role="status">{status}</span>
      <p className="muted">Audio stays on this machine.</p>
    </section>
  )
}

export default function App() {
  const [songs, setSongs] = useState<SongRow[]>([])
  const [songId, setSongId] = useState<string | null>(null)
  const [report, setReport] = useState<Report | null>(null)
  const [pitch, setPitch] = useState<{ hop_s: number; pitch_hz: number[] } | null>(null)
  const [tdms, setTdms] = useState<number[][]>([])
  const [time, setTime] = useState(0)
  const [tab, setTab] = useState<'song' | 'patterns'>('song')

  const refreshSongs = useCallback(() => { api.songs().then(setSongs).catch(() => setSongs([])) }, [])
  useEffect(refreshSongs, [refreshSongs])
  useEffect(() => {
    if (!songId) return
    void Promise.all([api.report(songId), api.pitch(songId), api.tdms(songId)]).then(([r, p, t]) => {
      setReport(r); setPitch(p); setTdms(t.tdms)
    })
  }, [songId])

  const override = async (hz: number | null) => {
    if (!songId) return
    const r = await api.setTonic(songId, hz)
    setReport(r)
    setTdms((await api.tdms(songId)).tdms)
    refreshSongs()
  }

  const t = report?.tonal_analysis
  return (
    <main>
      <header>
        <h1>SwaraMath</h1>
        <nav>
          <button aria-pressed={tab === 'song'} onClick={() => setTab('song')}>Song</button>
          <button aria-pressed={tab === 'patterns'} onClick={() => setTab('patterns')}>Pattern explorer</button>
        </nav>
      </header>
      <Upload onDone={(id) => { refreshSongs(); setSongId(id); setTab('song') }} />
      {tab === 'patterns' && <PatternExplorer onOpen={(id) => { setSongId(id); setTab('song') }} />}
      {tab === 'song' && (
        <div className="layout">
          <aside>
            <h2>Library</h2>
            <ul>
              {songs.map((s) => (
                <li key={s.song_id}>
                  <button aria-current={s.song_id === songId} onClick={() => setSongId(s.song_id)}>
                    {s.title} <small>{s.top_raga}</small>
                  </button>
                </li>
              ))}
            </ul>
          </aside>
          {report && t && (
            <article>
              <h2>{report.metadata.title} <small>{report.metadata.analysis_profile}</small></h2>
              <dl className="summary">
                <dt>Scale</dt><dd>{maskToSwaras(t.bitmask)} <small>(mask {t.bitmask})</small></dd>
                <dt>Entropy</dt><dd>{t.entropy_bits.toFixed(2)} bits</dd>
                <dt>Tempo</dt><dd>{report.rhythm_analysis.bpm.toFixed(1)} BPM, drift {report.rhythm_analysis.drift_cv.toFixed(3)}</dd>
                <dt>Thaat</dt><dd>{t.scale_candidates.thaats.join(', ') || 'none'}</dd>
              </dl>
              <TonicPanel report={report} onOverride={override} />
              <StemMixer key={report.metadata.song_id} songId={report.metadata.song_id}
                separated={report.metadata.stems_dir !== null} duration={report.metadata.duration_s} onTime={setTime} />
              {pitch && t.tonic.hz && (
                <PitchView pitchHz={pitch.pitch_hz} hopS={pitch.hop_s} tonicHz={t.tonic.hz} time={time}
                  shrutiWeights={t.shruti_22_weights} />
              )}
              <InstrumentTimeline instruments={report.instruments} sections={report.sections}
                duration={report.metadata.duration_s} time={time} />
              <h3>Raga ranking</h3>
              <table className="ragas">
                <thead><tr><th>Raga</th><th>Score</th><th>PCD</th><th>Markov</th><th>TDMS</th><th>ML</th></tr></thead>
                <tbody>
                  {t.scale_candidates.ragas.map((r) => (
                    <tr key={r.name}><td>{r.name}</td><td>{r.score.toFixed(3)}</td><td>{r.pcd_cosine.toFixed(3)}</td>
                      <td>{r.markov_similarity.toFixed(3)}</td><td>{r.tdms_similarity.toFixed(3)}</td><td>{r.ml_probability.toFixed(3)}</td></tr>
                  ))}
                </tbody>
              </table>
              <div className="heatmaps">
                <Heatmap matrix={t.markov_12x12} labels={SWARAS} title="Markov transitions (from row to column)" />
                <Heatmap matrix={tdms} title="TDMS (pitch at t vs t + 0.3 s)" />
              </div>
            </article>
          )}
          {!report && <p className="muted">Upload a song or pick one from the library.</p>}
        </div>
      )}
    </main>
  )
}
