import { type SongRow, api } from '@/lib/engine'

interface Props {
  songs: SongRow[]
  selected: string | null
  onSelect: (id: string) => void
  onRemoved: () => void
}

export function Library({ songs, selected, onSelect, onRemoved }: Props) {
  const remove = async (s: SongRow) => {
    if (!window.confirm(`Delete "${s.title}" and its stems from this computer?`)) return
    await api.remove(s.song_id)
    onRemoved()
  }
  return (
    <aside className="rounded-xl border bg-card p-3" aria-label="Library">
      <h2 className="mb-2 px-1 text-lg font-semibold">Library</h2>
      {songs.length === 0 && <p className="px-1 text-sm text-muted-foreground">No songs yet. Analyse one above.</p>}
      <ul className="space-y-1">
        {songs.map((s) => (
          <li key={s.song_id} className={`group flex items-center rounded-md ${s.song_id === selected ? 'bg-muted' : 'hover:bg-muted/60'}`}>
            <button className="flex-1 px-2 py-1.5 text-left" aria-current={s.song_id === selected} onClick={() => onSelect(s.song_id)}>
              <div className="truncate text-sm font-medium">{s.title}</div>
              <div className="text-xs text-muted-foreground">{s.top_raga ?? 'no raga'}{s.bpm ? ` · ${s.bpm.toFixed(0)} BPM` : ''}</div>
            </button>
            <button className="px-2 text-xs text-muted-foreground opacity-0 hover:text-destructive group-hover:opacity-100"
              onClick={() => void remove(s)} aria-label={`Delete ${s.title}`}>Delete</button>
          </li>
        ))}
      </ul>
    </aside>
  )
}
