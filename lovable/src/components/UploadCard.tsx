import { useState } from 'react'
import { type Job, api } from '@/lib/engine'

// Stage names come from the engine's pipeline (ingest, separation, features, pitch, rhythm, instruments, analysis).
export function UploadCard({ onDone }: { onDone: (songId: string) => void }) {
  const [file, setFile] = useState<File | null>(null)
  const [separate, setSeparate] = useState(true)
  const [job, setJob] = useState<Job | null>(null)
  const [error, setError] = useState('')
  const busy = job !== null && (job.status === 'queued' || job.status === 'running')

  const start = async () => {
    if (!file) return
    setError('')
    try {
      const j = await api.upload(file, separate)
      setJob(j)
      const es = api.events(j.job_id)
      es.onmessage = (e) => {
        const next: Job = JSON.parse(e.data)
        setJob(next)
        if (next.status === 'done' || next.status === 'error') es.close()
        if (next.status === 'done' && next.song_id) onDone(next.song_id)
      }
      es.onerror = () => { es.close(); setError('Lost contact with the engine while it was working. Check the engine window.') }
    } catch (e) {
      setError(`Could not reach the engine: ${String(e)}`)
    }
  }

  return (
    <section className="rounded-xl border bg-card p-4 space-y-3" aria-label="Upload">
      <h2 className="text-lg font-semibold">Analyse a song</h2>
      <div className="flex flex-wrap items-center gap-3">
        <input type="file" accept="audio/*" className="text-sm" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={separate} onChange={(e) => setSeparate(e.target.checked)} />
          Separate stems (vocals, instruments, bass, drums). Slower.
        </label>
        <button disabled={!file || busy} onClick={() => void start()}
          className="rounded-md bg-primary px-4 py-1.5 text-sm font-medium text-primary-foreground disabled:opacity-50">
          {busy ? 'Working...' : 'Analyse'}
        </button>
      </div>
      {job && (
        <p role="status" className="text-sm">
          {job.status === 'error' ? <span className="text-destructive">Error: {job.error}</span>
            : <>Status: <b>{job.status}</b>{job.stage ? ` (${job.stage})` : ''}</>}
        </p>
      )}
      {error && <p className="text-sm text-destructive">{error}</p>}
      <p className="text-xs text-muted-foreground">The song goes only to the engine on this computer. Nothing is uploaded to the internet.</p>
    </section>
  )
}
