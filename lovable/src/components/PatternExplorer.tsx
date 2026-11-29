import { useState } from 'react'
import { type SongRow, api, maskToSwaras } from '@/lib/engine'

const FIELDS: [string, string][] = [
  ['raga', 'Top raga'], ['min_entropy', 'Min entropy'], ['max_entropy', 'Max entropy'],
  ['min_bpm', 'Min BPM'], ['max_bpm', 'Max BPM'], ['within_mask', 'Within mask'],
  ['has_notes', 'Has notes (mask)'], ['instrument', 'Instrument'],
]

export function PatternExplorer({ onOpen }: { onOpen: (id: string) => void }) {
  const [params, setParams] = useState<Record<string, string>>({})
  const [rows, setRows] = useState<SongRow[] | null>(null)
  const [error, setError] = useState('')
  const search = async () => {
    setError('')
    try { setRows(await api.patterns(params)) } catch (e) { setError(String(e)) }
  }
  return (
    <section className="rounded-xl border bg-card p-4 space-y-4" aria-label="Pattern explorer">
      <form className="grid grid-cols-2 gap-3 md:grid-cols-4" onSubmit={(e) => { e.preventDefault(); void search() }}>
        {FIELDS.map(([k, label]) => (
          <label key={k} className="flex flex-col text-sm">{label}
            <input className="mt-1 rounded-md border bg-background px-2 py-1" value={params[k] ?? ''}
              onChange={(e) => setParams({ ...params, [k]: e.target.value })} />
          </label>
        ))}
        <button className="col-span-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground md:col-span-4">Search</button>
      </form>
      <p className="text-xs text-muted-foreground">Masks are 12-bit numbers: S=1, r=2, R=4, g=8, G=16, m=32, M=64, P=128, d=256, D=512, n=1024, N=2048. Add the notes you want.</p>
      {error && <p className="text-sm text-destructive">{error}</p>}
      {rows && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm tabular-nums">
            <thead className="text-left text-muted-foreground">
              <tr><th className="py-1">Title</th><th>Raga</th><th>Swaras</th><th>Entropy</th><th>BPM</th><th>Sa</th></tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.song_id} className="cursor-pointer border-t hover:bg-muted" onClick={() => onOpen(r.song_id)}>
                  <td className="py-1">{r.title}</td><td>{r.top_raga}</td><td>{maskToSwaras(r.bitmask)}</td>
                  <td>{r.entropy_bits?.toFixed(2)}</td><td>{r.bpm?.toFixed(1)}</td><td>{r.tonic_hz?.toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {rows.length === 0 && <p className="text-sm text-muted-foreground">No songs match.</p>}
        </div>
      )}
    </section>
  )
}
