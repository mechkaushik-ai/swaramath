// Client for the SwaraMath engine (FastAPI) running on the user's own computer.
// Types mirror SongAnalysisReport schema 1.0.0 (SPEC.md); only the fields the UI reads.

export const STEMS = ['vocals', 'drums', 'bass', 'other'] as const
export const SWARAS = ['S', 'r', 'R', 'g', 'G', 'm', 'M', 'P', 'd', 'D', 'n', 'N']

export interface RagaScore {
  name: string
  score: number
  pcd_cosine: number
  markov_similarity: number
  tdms_similarity: number
  ml_probability: number
}
export interface TonicCandidate { hz: number; confidence: number; rotation: string }
export interface Instrument {
  name: string
  source: string
  mean_confidence: number
  coverage: number
  active_intervals: [number, number][]
}
export interface Section {
  label: string
  start: number
  end: number
  bpm: number
  dominant_swaras: number[]
  entropy_bits: number
  instruments: string[]
}
export interface Report {
  schema_version: string
  provenance: { instruments: string | null }
  metadata: {
    song_id: string
    title: string
    duration_s: number
    analysis_profile: string
    stems_dir: string | null
  }
  tonal_analysis: {
    tonic: { hz: number | null; confidence: number; source: string }
    tonic_candidates: TonicCandidate[]
    bitmask: number
    active_semitones: number[]
    entropy_bits: number
    pcd_12: number[]
    shruti_22_weights: number[]
    markov_12x12: number[][]
    scale_candidates: { melakartas: number[]; thaats: string[]; ragas: RagaScore[] }
  }
  rhythm_analysis: { bpm: number; drift_cv: number; meter: number; beats: number[] }
  instruments: Instrument[]
  sections: Section[]
}
export interface SongRow {
  song_id: string
  title: string
  tonic_hz: number | null
  bitmask: number
  entropy_bits: number
  top_raga: string | null
  top_raga_score: number | null
  bpm: number | null
}
export interface Job {
  job_id: string
  status: 'queued' | 'running' | 'done' | 'error'
  stage: string | null
  song_id?: string
  error?: string
}
export interface Contour { hop_s: number; pitch_hz: number[] }

// The engine address is per browser, editable in the header. Storage can be blocked
// (private window), so every access is guarded and falls back to the default.
const KEY = 'swaramath.engineUrl'
export const DEFAULT_ENGINE = 'http://127.0.0.1:8000'

export function engineUrl(): string {
  try { return localStorage.getItem(KEY) || DEFAULT_ENGINE } catch { return DEFAULT_ENGINE }
}
export function setEngineUrl(url: string): void {
  try { localStorage.setItem(KEY, url.trim().replace(/\/+$/, '')) } catch { /* not saved */ }
}

const at = (path: string) => `${engineUrl()}${path}`

async function json<T>(r: Response): Promise<T> {
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`)
  return r.json() as Promise<T>
}

export const api = {
  ping: () => fetch(at('/songs?limit=1')).then((r) => r.ok),
  songs: () => fetch(at('/songs')).then((r) => json<SongRow[]>(r)),
  report: (id: string) => fetch(at(`/songs/${id}`)).then((r) => json<Report>(r)),
  pitch: (id: string, stem = 'vocals') =>
    fetch(at(`/songs/${id}/pitch?stem=${stem}`)).then((r) => json<Contour>(r)),
  tdms: (id: string) => fetch(at(`/songs/${id}/tdms`)).then((r) => json<{ tdms: number[][] }>(r)),
  audioUrl: (id: string, name: string) => at(`/songs/${id}/audio/${name}`),
  exportUrl: (id: string, format: 'json' | 'csv') => at(`/songs/${id}/export?format=${format}`),
  setTonic: (id: string, hz: number | null) =>
    fetch(at(`/songs/${id}/tonic`), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ hz }),
    }).then((r) => json<Report>(r)),
  remove: (id: string) =>
    fetch(at(`/songs/${id}`), { method: 'DELETE' }).then((r) => json<{ removed: string[] }>(r)),
  patterns: (params: Record<string, string>) => {
    const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== ''))
    return fetch(at(`/patterns?${q}`)).then((r) => json<SongRow[]>(r))
  },
  upload: (file: File, separate: boolean) => {
    const body = new FormData()
    body.append('file', file)
    body.append('separate', String(separate))
    return fetch(at('/songs'), { method: 'POST', body }).then((r) => json<Job>(r))
  },
  events: (jobId: string) => new EventSource(at(`/jobs/${jobId}/events`)),
}

export function maskToSwaras(mask: number): string {
  return SWARAS.filter((_, k) => mask & (1 << k)).join(' ')
}

export const mmss = (t: number) =>
  `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`
