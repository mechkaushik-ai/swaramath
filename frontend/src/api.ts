// Types mirror the SongAnalysisReport (schema 1.0.0, SPEC.md). Only the fields the UI reads.
export const STEMS = ['vocals', 'drums', 'bass', 'other'] as const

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
export interface Job { job_id: string; status: string; stage: string | null; song_id?: string; error?: string }

async function json<T>(r: Response): Promise<T> {
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`)
  return r.json() as Promise<T>
}

export const api = {
  songs: () => fetch('/api/songs').then((r) => json<SongRow[]>(r)),
  report: (id: string) => fetch(`/api/songs/${id}`).then((r) => json<Report>(r)),
  pitch: (id: string, stem = 'vocals') => fetch(`/api/songs/${id}/pitch?stem=${stem}`).then((r) => json<{ hop_s: number; pitch_hz: number[] }>(r)),
  tdms: (id: string) => fetch(`/api/songs/${id}/tdms`).then((r) => json<{ tdms: number[][] }>(r)),
  audioUrl: (id: string, name: string) => `/api/songs/${id}/audio/${name}`,
  setTonic: (id: string, hz: number | null) =>
    fetch(`/api/songs/${id}/tonic`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ hz }),
    }).then((r) => json<Report>(r)),
  patterns: (params: Record<string, string>) => {
    const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== ''))
    return fetch(`/api/patterns?${q}`).then((r) => json<SongRow[]>(r))
  },
  upload: (file: File, separate: boolean) => {
    const body = new FormData()
    body.append('file', file)
    body.append('separate', String(separate))
    return fetch('/api/songs', { method: 'POST', body }).then((r) => json<Job>(r))
  },
  events: (jobId: string) => new EventSource(`/api/jobs/${jobId}/events`),
}

export const SWARAS = ['S', 'r', 'R', 'g', 'G', 'm', 'M', 'P', 'd', 'D', 'n', 'N']

export function maskToSwaras(mask: number): string {
  return SWARAS.filter((_, k) => mask & (1 << k)).join(' ')
}
