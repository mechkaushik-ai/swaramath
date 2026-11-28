import { useState } from 'react'
import { type SongRow, api, maskToSwaras } from '../api'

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
    <section className="patterns" aria-label="Pattern explorer">
      <form onSubmit={(e) => { e.preventDefault(); void search() }}>
        {FIELDS.map(([k, label]) => (
          <label key={k}>{label}
            <input value={params[k] ?? ''} onChange={(e) => setParams({ ...params, [k]: e.target.value })} />
          </label>
        ))}
        <button>Search</button>
      </form>
      {error && <p className="error">{error}</p>}
      {rows && (
        <table>
          <thead><tr><th>Title</th><th>Raga</th><th>Swaras</th><th>Entropy</th><th>BPM</th><th>Sa</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.song_id} onClick={() => onOpen(r.song_id)}>
                <td>{r.title}</td><td>{r.top_raga}</td><td>{maskToSwaras(r.bitmask)}</td>
                <td>{r.entropy_bits?.toFixed(2)}</td><td>{r.bpm?.toFixed(1)}</td><td>{r.tonic_hz?.toFixed(1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
