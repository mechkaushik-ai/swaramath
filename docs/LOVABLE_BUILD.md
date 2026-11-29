# Build SwaraMath on Lovable: complete guide

This guide rebuilds the SwaraMath workbench as a Lovable app, end to end. It has every line of app code, the exact prompts to paste into Lovable, and click-by-click steps for Windows.

> This file is generated. Edit `docs/lovable_guide.template.md` or the code in `lovable/src/`, then run `python scripts/build_lovable_guide.py`.

## Contents

1. [How it fits together](#1-how-it-fits-together)
2. [Part A: Run the engine on your Windows PC (one time)](#part-a-run-the-engine-on-your-windows-pc-one-time)
3. [Part B: Build the app in Lovable](#part-b-build-the-app-in-lovable)
4. [Part C: Connect the app to the engine](#part-c-connect-the-app-to-the-engine)
5. [Everyday use](#everyday-use)
6. [Troubleshooting](#troubleshooting)
7. [Reference: engine API](#reference-engine-api)
8. [Why not run the analysis in the cloud?](#why-not-run-the-analysis-in-the-cloud)

## 1. How it fits together

Lovable builds websites (React, TypeScript, Tailwind). It cannot run the heavy Python analysis: Demucs stem separation, SwiftF0 pitch tracking, Beat This! rhythm, instrument tagging and raga scoring. So the work is split in two:

```
 Your browser (Chrome or Edge)
 ┌──────────────────────────────────────┐
 │  SwaraMath app, built and hosted     │
 │  by Lovable (https://….lovable.app)  │
 └───────────────┬──────────────────────┘
                 │  talks directly to http://127.0.0.1:8000
                 │  (your own computer, never the internet)
 ┌───────────────▼──────────────────────┐
 │  SwaraMath engine in Docker Desktop  │
 │  on your Windows PC: stems, pitch,   │
 │  tonic, raga, rhythm, instruments,   │
 │  library database                    │
 └──────────────────────────────────────┘
```

- **The app** (Lovable) is only the screens: library, upload, the playable swara graph, tonic panel, raga ranking, instruments, heatmaps and the pattern explorer.
- **The engine** is the code already in this repository, unchanged apart from one setting that lets your Lovable site talk to it. It runs on your PC inside Docker.
- **Your songs never leave your PC.** The Lovable page runs in your browser, and your browser sends the song straight to the engine on `127.0.0.1`. Lovable's servers never see the audio. This keeps the project's rule that user audio stays on the machine (see `docs/adr/0003-hosted-ui-local-engine.md`).
- **No Supabase, no login, no database in Lovable.** The library lives in the engine. This keeps the Lovable build small and spends fewer credits.

What the main screen shows, same as the current workbench:

- **Swara graph:** time on the X axis, swara rows on the Y axis (S r R g G m M P d D n N, across octaves, with Sa drawn in gold). One coloured line per part: vocals (orange), instruments (teal), bass (blue). Drums have no pitch, so they play but draw no line.
- **Player:** Play/Pause, click anywhere on the graph to jump, tick a part to hear and see it, **Solo** to hear one part alone, **All** to bring every part back. Zoom to a 12-second window that follows the playhead.
- **Tonic panel:** detected Sa with confidence, a Sa-Pa-Sa drone to check it by ear, candidate tonics, and a manual override that re-scores the raga instantly.
- **Results:** top raga, scale (swaras and bitmask), thaat, entropy, tempo, raga ranking table (PCD, Markov, TDMS, ML scores), sections and instrument timeline, Markov and TDMS heatmaps, JSON/CSV export.
- **Library** with delete, **upload** with live progress, and a **pattern explorer** that searches all your songs by raga, entropy, tempo, notes or instrument.

---

## Part A: Run the engine on your Windows PC (one time)

You need a 64-bit Windows 10 or 11 PC with at least 16 GB of memory and about 25 GB of free disk space. Do these steps once.

### A1. Install Docker Desktop

1. Open https://www.docker.com/products/docker-desktop/ in your browser.
2. Click **Download for Windows**. Run the file you downloaded (`Docker Desktop Installer.exe`).
3. Keep the default options (including **Use WSL 2**). Click **OK**, then **Close and restart** when it finishes.
4. After the restart, Docker Desktop opens by itself. Accept the terms. You can skip signing in.
5. If Windows asks to install or update **WSL**, click yes and let it finish, then restart again if asked.
6. Wait until Docker Desktop's bottom-left corner says **Engine running** (green).

Tip: in Docker Desktop, open **Settings > Resources** and give it at least 8 GB of memory if there is a slider. Stem separation needs it.

### A2. Download SwaraMath

1. Open https://github.com/mechkaushik-ai/swaramath and sign in to GitHub (the repository is private).
2. Click the green **Code** button, then **Download ZIP**.
3. Open your **Downloads** folder, right-click `swaramath-main.zip`, choose **Extract All…**, and extract it to `C:\SwaraMath`.
4. You should now have a folder like `C:\SwaraMath\swaramath-main` that contains `backend`, `docker`, `scripts` and other folders. This guide calls it **the SwaraMath folder**.

### A3. Start the engine

1. In the SwaraMath folder, open `scripts`, then `windows`.
2. Double-click **`start-engine.bat`**. A black window opens. If Windows shows "Windows protected your PC", click **More info**, then **Run anyway**.
3. The **first** start downloads and builds everything (Python, PyTorch, the models). It takes 20 to 40 minutes and a lot of text scrolls past. That is normal.
4. It is ready when you see a line like:
   ```
   Uvicorn running on http://0.0.0.0:8000
   ```
5. **Leave this window open** while you use SwaraMath. Closing it stops the engine.

Check it works: open http://127.0.0.1:8000/docs in your browser. You should see a page titled **SwaraMath** listing the API. If you do, the engine is running.

Later starts take under a minute. To stop the engine, close the black window or double-click `stop-engine.bat`. Your analysed songs are kept in the `data` folder inside the SwaraMath folder.

The engine uses your CPU. Analysing a song with stem separation takes several minutes on a typical laptop, longer for long songs. Untick **Separate stems** for a quicker, vocals-only analysis.

---

## Part B: Build the app in Lovable

You will paste six prompts into Lovable, one after another. Each one contains the exact code, so Lovable copies it rather than inventing its own version. Wait for Lovable to finish each prompt (the preview reloads) before you paste the next one.

### B1. Create the project

1. Go to https://lovable.dev and sign in.
2. On the home screen, paste **Prompt 1** below into the big box and press Enter. Lovable creates a new project.
3. When it finishes, paste **Prompt 2** into the chat box on the left side of the editor, and so on until Prompt 6.

If Lovable ever asks to connect Supabase or enable Cloud, say no: this app does not need it.

If a prompt is too long for the chat box, send it in two parts: first the instruction text plus the first file, then "Continue: also create these files exactly" plus the rest.

### Prompt 1: project setup and engine client

````text
Build "SwaraMath", a single-page React + TypeScript + Tailwind app for analysing Indian classical music. It is ONLY a user interface for an analysis engine that runs on the user's own computer at http://127.0.0.1:8000 (a FastAPI server). The browser calls that engine directly with fetch and EventSource.

Rules for the whole project:
- Do NOT add Supabase, Lovable Cloud, authentication, a database, or edge functions. Do NOT proxy requests through any server. All data comes from the local engine.
- Use the code I give you exactly as written. Do not rename files, change logic, or replace plain HTML elements with other components. You may only fix import paths if the project layout requires it.
- Use the project's existing Tailwind theme tokens (bg-card, bg-muted, text-muted-foreground, bg-primary, text-primary-foreground, text-destructive, border). Support light and dark mode with the "dark" class on <html>.
- The "@/..." import alias points to src/.

In this first step, create the engine client below. Then make src/pages/Index.tsx show a heading "SwaraMath" and the text "Setting up…" for now. Keep the router so "/" renders Index.

Create the file `src/lib/engine.ts` with exactly this content:

```tsx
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
```
````

### Prompt 2: the playable swara graph

````text
Add the main visualisation: a canvas swara graph with synced multi-stem audio playback. Time is on the X axis, swara rows (S r R g G m M P d D n N across octaves, Sa in gold) on the Y axis, one coloured line per stem. It plays the stems from the engine as separate <audio> elements kept in sync; tick a stem to hear and see it, Solo to hear one alone, All to restore. Use this code exactly. Do not place it on the page yet.

Create the file `src/components/SwaraGraph.tsx` with exactly this content:

```tsx
import { useEffect, useMemo, useRef, useState } from 'react'
import { type Contour, SWARAS, api, mmss } from '@/lib/engine'

interface Props {
  songId: string
  separated: boolean
  duration: number
  tonicHz: number
  onTime: (t: number) => void
}

// One colour per part, used for its line on the graph and for its controls.
const COLOURS: Record<string, string> = {
  vocals: '#e4572e', mix: '#e4572e', bass: '#3a8dde', other: '#2a9d8f', drums: '#9b6dd6',
}
const LABELS: Record<string, string> = {
  vocals: 'Vocals', mix: 'Song', bass: 'Bass', other: 'Instruments', drums: 'Drums (no pitch)',
}
const PITCHED = new Set(['vocals', 'mix', 'bass', 'other'])
const W = 1200 // internal canvas width; CSS scales it to the card
const ROW_PX = 16 // every swara row stays readable, so the canvas grows with the range
const LEFT = 34
const BOTTOM = 22
const WINDOW_S = 12

const cents = (hz: number, sa: number) => 1200 * Math.log2(hz / sa)

/** Semitone range covering the 2nd..98th percentile of the shown contours, at least Sa..Sa'. */
function rowRange(contours: number[][], sa: number): [number, number] {
  const v = contours.flat().filter((f) => f > 0).map((f) => cents(f, sa) / 100).sort((a, b) => a - b)
  if (!v.length) return [-5, 13]
  const lo = Math.floor(v[Math.floor(v.length * 0.02)]) - 1
  const hi = Math.ceil(v[Math.floor(v.length * 0.98)]) + 1
  return [Math.max(-36, Math.min(lo, 0)), Math.min(36, Math.max(hi, 12))]
}

export function SwaraGraph({ songId, separated, duration, tonicHz, onTime }: Props) {
  const stems = separated ? ['vocals', 'other', 'bass', 'drums'] : ['mix']
  const [contours, setContours] = useState<Record<string, Contour>>({})
  const [on, setOn] = useState<Record<string, boolean>>(Object.fromEntries(stems.map((s) => [s, true])))
  const [playing, setPlaying] = useState(false)
  const [time, setTime] = useState(0)
  const [follow, setFollow] = useState(false) // false: whole song; true: 12 s window
  const audio = useRef<Record<string, HTMLAudioElement | null>>({})
  const canvas = useRef<HTMLCanvasElement>(null)
  const layer = useRef<HTMLCanvasElement | null>(null)

  useEffect(() => {
    for (const s of stems.filter((x) => PITCHED.has(x))) {
      api.pitch(songId, s === 'mix' ? 'vocals' : s)
        .then((c) => setContours((prev) => ({ ...prev, [s]: c })))
        .catch(() => undefined) // older songs have no accompaniment contours
    }
  }, [songId]) // eslint-disable-line react-hooks/exhaustive-deps

  const shown = stems.filter((s) => on[s] && contours[s])
  const shownKey = shown.join()
  const [lo, hi] = useMemo(
    () => rowRange(shown.map((s) => contours[s].pitch_hz), tonicHz),
    [shownKey, contours, tonicHz], // eslint-disable-line react-hooks/exhaustive-deps
  )
  const H = (hi - lo + 1) * ROW_PX + BOTTOM
  const y = (c: number) => (H - BOTTOM) - ((c / 100 - lo + 0.5) / (hi - lo + 1)) * (H - BOTTOM)
  const view = (t: number): [number, number] =>
    follow ? [Math.max(0, Math.min(t - WINDOW_S / 2, duration - WINDOW_S)), WINDOW_S] : [0, duration || 1]
  const x = (t: number, t0: number, span: number) => LEFT + ((t - t0) / span) * (W - LEFT)

  // Static layer (grid, labels, contours) is redrawn only when its inputs change, or every
  // frame in zoom mode where it scrolls; the playhead is drawn on top each frame.
  const drawLayer = (t: number) => {
    const c = (layer.current ??= document.createElement('canvas'))
    c.width = W; c.height = H
    const ctx = c.getContext('2d')!
    const [t0, span] = view(t)
    const dark = document.documentElement.classList.contains('dark')
    for (let k = lo; k <= hi; k++) {
      const yy = y(k * 100)
      const pc = ((k % 12) + 12) % 12
      ctx.strokeStyle = pc === 0 ? 'rgba(224,160,0,0.55)' : 'rgba(128,128,128,0.18)'
      ctx.beginPath(); ctx.moveTo(LEFT, yy); ctx.lineTo(W, yy); ctx.stroke()
      ctx.fillStyle = pc === 0 ? '#e0a000' : dark ? '#aaa' : '#666'
      ctx.font = pc === 0 ? 'bold 13px system-ui' : '12px system-ui'
      ctx.fillText(SWARAS[pc], 8, yy + 4)
    }
    const step = [1, 2, 5, 10, 15, 30, 60, 120].find((s) => span / s <= 12) ?? 300
    ctx.fillStyle = dark ? '#aaa' : '#666'
    ctx.font = '11px system-ui'
    for (let s = Math.ceil(t0 / step) * step; s <= t0 + span; s += step) {
      const xx = x(s, t0, span)
      ctx.strokeStyle = 'rgba(128,128,128,0.12)'
      ctx.beginPath(); ctx.moveTo(xx, 0); ctx.lineTo(xx, H - BOTTOM); ctx.stroke()
      ctx.fillText(mmss(s), xx - 10, H - 6)
    }
    for (const s of shown) {
      const { hop_s, pitch_hz } = contours[s]
      ctx.strokeStyle = COLOURS[s]
      ctx.lineWidth = s === 'vocals' || s === 'mix' ? 2 : 1.5
      ctx.beginPath()
      let pen = false
      const first = Math.max(0, Math.floor(t0 / hop_s))
      const last = Math.min(pitch_hz.length, Math.ceil((t0 + span) / hop_s))
      for (let i = first; i < last; i++) {
        const f = pitch_hz[i]
        const c0 = f > 0 ? cents(f, tonicHz) : NaN
        if (!(c0 / 100 >= lo - 0.5 && c0 / 100 <= hi + 0.5)) { pen = false; continue }
        const xx = x(i * hop_s, t0, span)
        if (pen) ctx.lineTo(xx, y(c0)); else ctx.moveTo(xx, y(c0))
        pen = true
      }
      ctx.stroke()
    }
  }

  const paint = (t: number) => {
    const ctx = canvas.current?.getContext('2d')
    if (!ctx) return
    if (follow || !layer.current) drawLayer(t)
    ctx.clearRect(0, 0, W, H)
    ctx.drawImage(layer.current!, 0, 0)
    const [t0, span] = view(t)
    const px = x(t, t0, span)
    ctx.strokeStyle = '#d33'
    ctx.lineWidth = 2
    ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, H - BOTTOM); ctx.stroke()
  }

  useEffect(() => { layer.current = null }, [shownKey, contours, lo, hi, follow, tonicHz, duration, H]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => paint(time))

  // Keep every stem's <audio> on the lead clock. Muted stems keep playing silently so that
  // switching one back on is instant, but a browser may still pause a muted or stalled element
  // (power saving, hidden tab, buffering), so while we are playing anything paused is resumed.
  useEffect(() => {
    let raf = 0
    const tick = () => {
      const lead = audio.current[stems[0]]
      if (lead && playing) {
        if (lead.ended) setPlaying(false)
        for (const s of stems) {
          const a = audio.current[s]
          if (!a || lead.ended) continue
          if (a.paused) void a.play().catch(() => undefined)
          // no re-seek while a seek is still loading, or a slow stream would never catch up
          if (a !== lead && !a.seeking && Math.abs(a.currentTime - lead.currentTime) > 0.1) a.currentTime = lead.currentTime
        }
        setTime(lead.currentTime)
        onTime(lead.currentTime)
      }
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  })

  const all = (f: (a: HTMLAudioElement) => void) =>
    stems.forEach((s) => { const a = audio.current[s]; if (a) f(a) })
  const toggle = () => {
    if (playing) all((a) => a.pause()); else all((a) => void a.play().catch(() => undefined))
    setPlaying(!playing)
  }
  const seek = (t: number) => {
    const v = Math.max(0, Math.min(duration, t))
    all((a) => { a.currentTime = v })
    setTime(v); onTime(v)
  }
  const setStem = (s: string, value: boolean) => {
    setOn((prev) => ({ ...prev, [s]: value }))
    const a = audio.current[s]
    if (a) a.muted = !value
  }
  const solo = (s: string) => stems.forEach((o) => setStem(o, o === s))

  const click = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    const px = ((e.clientX - r.left) / r.width) * W
    if (px < LEFT) return
    const [t0, span] = view(time)
    seek(t0 + ((px - LEFT) / (W - LEFT)) * span)
  }

  const btn = 'rounded-md border px-3 py-1.5 text-sm hover:bg-muted'
  return (
    <section className="rounded-xl border bg-card p-4 space-y-3" aria-label="Swara graph and player">
      <div className="flex flex-wrap items-center gap-3">
        <button className="rounded-md bg-primary px-4 py-1.5 text-sm font-medium text-primary-foreground" onClick={toggle}>
          {playing ? 'Pause' : 'Play'}
        </button>
        <span className="tabular-nums text-sm">{mmss(time)} / {mmss(duration)}</span>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={follow} onChange={(e) => setFollow(e.target.checked)} />
          Zoom to {WINDOW_S} s around the playhead
        </label>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {stems.map((s) => (
          <div key={s} className="flex items-center gap-2 rounded-md border-2 px-2 py-1" style={{ borderColor: COLOURS[s] }}>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={on[s]} onChange={(e) => setStem(s, e.target.checked)} />
              <span className="inline-block h-3 w-3 rounded-sm" style={{ background: COLOURS[s] }} />
              {LABELS[s]}
            </label>
            {stems.length > 1 && <button className={btn} onClick={() => solo(s)}>Solo</button>}
            <audio ref={(el) => { audio.current[s] = el }} src={api.audioUrl(songId, s)} preload="auto" />
          </div>
        ))}
        {stems.length > 1 && <button className={btn} onClick={() => stems.forEach((s) => setStem(s, true))}>All</button>}
      </div>
      <canvas ref={canvas} width={W} height={H} onClick={click}
        className="block h-auto w-full cursor-pointer rounded-md bg-background"
        role="img" aria-label="Pitch of each part over time, on swara rows relative to Sa" />
      <p className="text-xs text-muted-foreground">
        Rows are semitones from Sa (gold). Uppercase: shuddha (M: tivra), lowercase: komal (m: shuddha Ma).
        Click the graph to jump. Tick a part to hear and see it, Solo to hear it alone, All to bring every part back.
      </p>
    </section>
  )
}
```
````

### Prompt 3: tonic, raga table, heatmaps, timeline

````text
Add four result components. Use this code exactly. Do not place them on the page yet.

Create the file `src/components/TonicPanel.tsx` with exactly this content:

```tsx
import { useEffect, useRef, useState } from 'react'
import type { Report } from '@/lib/engine'

interface Props {
  report: Report
  onOverride: (hz: number | null) => Promise<void>
}

// Drone (Sa, Pa, upper Sa) for checking the tonic by ear, plus candidates and a manual override.
export function TonicPanel({ report, onOverride }: Props) {
  const { tonic, tonic_candidates } = report.tonal_analysis
  const drone = useRef<(() => void) | null>(null)
  const [hz, setHz] = useState(tonic.hz?.toFixed(2) ?? '')
  const [busy, setBusy] = useState(false)
  const [droning, setDroning] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => setHz(tonic.hz?.toFixed(2) ?? ''), [tonic.hz])
  useEffect(() => () => drone.current?.(), [])

  const toggleDrone = () => {
    if (drone.current) { drone.current(); drone.current = null; setDroning(false); return }
    if (!tonic.hz) return
    const ctx = new AudioContext()
    const gain = ctx.createGain()
    gain.gain.value = 0.08
    gain.connect(ctx.destination)
    const oscs = [1, 1.5, 2].map((r) => {
      const o = ctx.createOscillator()
      o.type = 'sawtooth'
      o.frequency.value = tonic.hz! * r
      o.connect(gain)
      o.start()
      return o
    })
    drone.current = () => { oscs.forEach((o) => o.stop()); void ctx.close() }
    setDroning(true)
  }

  const apply = async (value: number | null) => {
    if (value !== null && !(value >= 20 && value <= 2000)) { setError('Sa must be between 20 and 2000 Hz.'); return }
    setError(''); setBusy(true)
    try { await onOverride(value) } catch (e) { setError(String(e)) } finally { setBusy(false) }
  }

  const btn = 'rounded-md border px-3 py-1.5 text-sm hover:bg-muted disabled:opacity-50'
  return (
    <section className="rounded-xl border bg-card p-4 space-y-3" aria-label="Tonic">
      <h3 className="text-lg font-semibold">
        Tonic (Sa): {tonic.hz ? `${tonic.hz.toFixed(2)} Hz` : 'none'}{' '}
        <span className="text-sm font-normal text-muted-foreground">({tonic.source}, {Math.round(tonic.confidence * 100)}%)</span>
      </h3>
      <div className="flex flex-wrap gap-2">
        <button className={btn} onClick={toggleDrone} disabled={!tonic.hz}>{droning ? 'Stop drone' : 'Play Sa drone'}</button>
        {tonic_candidates.map((c) => (
          <button key={c.rotation} className={btn} disabled={busy} onClick={() => void apply(c.hz)} title={c.rotation}>
            {c.hz.toFixed(1)} Hz · {Math.round(c.confidence * 100)}%
          </button>
        ))}
      </div>
      <form className="flex flex-wrap items-end gap-2" onSubmit={(e) => { e.preventDefault(); void apply(hz === '' ? null : Number(hz)) }}>
        <label className="flex flex-col text-sm">
          Override Sa (Hz)
          <input className="mt-1 w-32 rounded-md border bg-background px-2 py-1" value={hz}
            onChange={(e) => setHz(e.target.value)} inputMode="decimal" />
        </label>
        <button className={btn} disabled={busy}>Re-score</button>
        <button type="button" className={btn} disabled={busy} onClick={() => void apply(null)}>Re-estimate</button>
      </form>
      {error && <p className="text-sm text-destructive">{error}</p>}
    </section>
  )
}
```

Create the file `src/components/RagaTable.tsx` with exactly this content:

```tsx
import type { RagaScore } from '@/lib/engine'

// Blend of four scorers (SPEC.md): pitch-class distribution, Markov transitions, TDMS, k-NN.
export function RagaTable({ ragas }: { ragas: RagaScore[] }) {
  const f = (v: number) => v.toFixed(3)
  return (
    <section className="rounded-xl border bg-card p-4" aria-label="Raga ranking">
      <h3 className="mb-2 text-lg font-semibold">Raga ranking</h3>
      <div className="overflow-x-auto">
        <table className="w-full text-sm tabular-nums">
          <thead className="text-left text-muted-foreground">
            <tr><th className="py-1">Raga</th><th>Score</th><th>PCD</th><th>Markov</th><th>TDMS</th><th>ML</th></tr>
          </thead>
          <tbody>
            {ragas.map((r, i) => (
              <tr key={r.name} className={`border-t ${i === 0 ? 'font-semibold' : ''}`}>
                <td className="py-1">{r.name}</td><td>{f(r.score)}</td><td>{f(r.pcd_cosine)}</td>
                <td>{f(r.markov_similarity)}</td><td>{f(r.tdms_similarity)}</td><td>{f(r.ml_probability)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
```

Create the file `src/components/Heatmap.tsx` with exactly this content:

```tsx
import { useEffect, useRef } from 'react'

interface Props {
  matrix: number[][]
  size?: number
  labels?: string[]
  title: string
}

// Canvas heatmap: rows = from, columns = to. Square-root scaling keeps small values visible.
export function Heatmap({ matrix, size = 240, labels, title }: Props) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const ctx = ref.current?.getContext('2d')
    if (!ctx || matrix.length === 0) return
    const n = matrix.length
    const max = Math.max(...matrix.flat(), 1e-12)
    const cell = size / n
    ctx.clearRect(0, 0, size, size)
    matrix.forEach((row, i) =>
      row.forEach((v, j) => {
        const t = Math.sqrt(v / max)
        ctx.fillStyle = `hsl(${250 - 200 * t} 70% ${15 + 55 * t}%)`
        ctx.fillRect(j * cell, i * cell, Math.ceil(cell), Math.ceil(cell))
      }),
    )
  }, [matrix, size])
  return (
    <figure className="space-y-1">
      <figcaption className="text-sm font-medium">{title}</figcaption>
      <canvas ref={ref} width={size} height={size} role="img" aria-label={title} className="rounded" />
      {labels && (
        <div className="flex justify-between text-xs text-muted-foreground" style={{ width: size }}>
          {labels.map((l) => <span key={l}>{l}</span>)}
        </div>
      )}
    </figure>
  )
}
```

Create the file `src/components/InstrumentTimeline.tsx` with exactly this content:

```tsx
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
```
````

### Prompt 4: upload, library, engine status, pattern explorer

````text
Add four more components. Use this code exactly. Do not place them on the page yet.

Create the file `src/components/UploadCard.tsx` with exactly this content:

```tsx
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
```

Create the file `src/components/Library.tsx` with exactly this content:

```tsx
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
```

Create the file `src/components/EngineStatus.tsx` with exactly this content:

```tsx
import { useEffect, useState } from 'react'
import { DEFAULT_ENGINE, api, engineUrl, setEngineUrl } from '@/lib/engine'

// Shows whether the engine on this computer answers, and lets the user change its address.
export function EngineStatus({ onChange }: { onChange: () => void }) {
  const [url, setUrl] = useState(engineUrl())
  const [ok, setOk] = useState<boolean | null>(null)
  const check = () => { setOk(null); api.ping().then(setOk).catch(() => setOk(false)) }
  useEffect(check, [])
  const save = () => { setEngineUrl(url || DEFAULT_ENGINE); check(); onChange() }
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <span className={`inline-block h-2.5 w-2.5 rounded-full ${ok === null ? 'bg-gray-400' : ok ? 'bg-green-500' : 'bg-red-500'}`} />
      <span>{ok === null ? 'Checking engine...' : ok ? 'Engine connected' : 'Engine not reachable'}</span>
      <input className="w-56 rounded-md border bg-background px-2 py-1" value={url} onChange={(e) => setUrl(e.target.value)} aria-label="Engine address" />
      <button className="rounded-md border px-3 py-1 hover:bg-muted" onClick={save}>Connect</button>
      {ok === false && (
        <span className="w-full text-xs text-muted-foreground">
          Start the engine (double-click start-engine.bat), make sure this page's address is in docker/.env,
          and click Allow if the browser asks to access devices on your network. Open this app in its own tab, not inside the Lovable editor.
        </span>
      )}
    </div>
  )
}
```

Create the file `src/components/PatternExplorer.tsx` with exactly this content:

```tsx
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
```
````

### Prompt 5: the page

````text
Replace src/pages/Index.tsx with the code below, exactly. It wires every component together: engine status bar, upload, library on the left, and the song view (summary, swara graph, tonic panel, sections and instruments, raga ranking, heatmaps) with a second tab for the pattern explorer. Make sure "/" renders this page. Set the browser tab title to "SwaraMath".

Create the file `src/pages/Index.tsx` with exactly this content:

```tsx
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
```
````

### Prompt 6: final check

````text
Final check, without changing any behaviour:
1. Run a TypeScript build and fix only compile errors (for example import paths). Do not change logic, colours or layout.
2. Confirm there is no Supabase client, no edge function, and no request to any server other than the engine address from src/lib/engine.ts.
3. Confirm the page works at phone width without horizontal scrolling (the swara graph canvas scales to the card width).
Tell me what, if anything, you changed.
````

When Prompt 6 is done, the preview shows the SwaraMath page with a red dot and "Engine not reachable". That is expected until Part C.

### Alternative to pasting: GitHub upload

If you prefer, the same files are in this repository under `lovable/src/`. In Lovable, open **Settings > GitHub > Connect** to create a GitHub repo for the project. Then in that new repo on github.com, use **Add file > Upload files** to upload `lovable/src/lib/engine.ts`, the `components` files and `pages/Index.tsx` into the matching `src/` folders. Lovable picks up the change. The prompts above are simpler for most people.

---

## Part C: Connect the app to the engine

The engine only answers web pages you have approved. You approve your Lovable app by putting its address in one small settings file.

### C1. Publish the app and copy its addresses

1. In Lovable, click **Publish** (top right), then **Publish** again. Copy the address it shows, like `https://swaramath-xyz.lovable.app`.
2. Optional, to also use the live preview while editing: in the Lovable editor, click the **open in new tab** icon above the preview. Copy that tab's address up to and including `.lovable.app` (for example `https://id-preview--1234abcd.lovable.app`). Leave out everything after it.

### C2. Put the addresses in the engine settings

1. Open the SwaraMath folder, then `docker`.
2. If there is no file named `.env`, copy `.env.example` and rename the copy to `.env`. (Starting the engine once does this for you.) If Windows hides file extensions, the file may show as just `.env` or `.env.example`.
3. Right-click `.env`, choose **Open with > Notepad**.
4. Change the last line so it lists your addresses, separated by a comma, with **no spaces and no slash at the end**:
   ```
   SWARAMATH_CORS_ORIGINS=https://swaramath-xyz.lovable.app,https://id-preview--1234abcd.lovable.app
   ```
5. Save (Ctrl+S) and close Notepad.
6. Restart the engine: close the black window (or run `stop-engine.bat`), then double-click `start-engine.bat` again.

### C3. Open the app

1. Open your published address (for example `https://swaramath-xyz.lovable.app`) in **Chrome or Edge**, in its own tab. The preview inside the Lovable editor usually cannot reach your PC, so always use a separate tab.
2. The browser may ask whether the site can **access other apps and services on this device** or **devices on your local network**. Click **Allow**. It asks once per site.
3. The dot at the top turns green: **Engine connected**.
4. Choose an audio file, leave **Separate stems** ticked, and click **Analyse**. The status line shows each stage (ingest, separation, features, pitch, rhythm, instruments, analysis). When it says **done**, the song opens.

---

## Everyday use

1. Start Docker Desktop (it can start with Windows).
2. Double-click `scripts\windows\start-engine.bat` and wait for `Uvicorn running`.
3. Open your Lovable app in Chrome or Edge.

On the song view:

- Press **Play**. The red line moves across the swara graph. Click anywhere on the graph to jump there.
- Untick **Instruments** or **Bass** to hide their line and mute them. Tick again to bring them back in sync.
- Press **Solo** on a part to hear only that part. Press **All** to hear everything again.
- Tick **Zoom to 12 s** to follow the playhead closely.
- If Sa looks wrong, press **Play Sa drone** and compare by ear. Click a candidate, or type a frequency and press **Re-score**. **Re-estimate** returns to the engine's own guess.
- **Export JSON / CSV** downloads the numbers.

To update SwaraMath later, download the ZIP again (step A2), extract it over the old folder (keep your `data` folder and `docker\.env`), and start the engine. It rebuilds what changed.

---

## Troubleshooting

| What you see | What to do |
|---|---|
| Red dot, "Engine not reachable" | Check the black window is open and shows `Uvicorn running`. Open http://127.0.0.1:8000/docs: if that fails, the engine is not running. |
| `/docs` works but the app still shows red | Your app's address is missing from `docker\.env`, or it has a space or a trailing `/`. Fix it, save, restart the engine. Make sure you use the exact address in the browser bar, starting with `https://`. |
| Still red in Chrome/Edge | You may have clicked Block on the "local network" question. Click the icon left of the address bar, open **Site settings**, set **Local network access** (or "Apps on device") to **Allow**, and reload. |
| Works in a tab but not inside the Lovable editor | Expected: the editor's preview frame usually cannot reach your PC. Use **open in new tab**. |
| Safari or Firefox shows nothing | Use Chrome or Edge. Some browsers block a secure site from calling `http://127.0.0.1`. |
| `start-engine.bat` says `docker` is not recognised | Docker Desktop is not installed or not started. Open Docker Desktop and wait for **Engine running**, then try again. |
| First start fails with a download or network error | Run `start-engine.bat` again. It continues from where it stopped. |
| Analysis ends with `Error: …` | The message comes from the engine. Common causes: the file is not audio, or Docker ran out of memory during separation (raise memory in Docker Desktop **Settings > Resources**, or untick **Separate stems**). |
| No instrument rows | The engine says whether tagging ran. The Docker build includes it, so re-analyse the song if it was analysed with an older build. |
| Only one line on the graph | The song was analysed without stem separation. Analyse it again with **Separate stems** ticked. |

---

## Reference: engine API

The app uses these endpoints on `http://127.0.0.1:8000`. The full live list is at `/docs`.

| Method and path | What it does |
|---|---|
| `POST /songs` (form: `file`, `separate` = true/false, `backend` = auto/audioflux/librosa) | Queues an analysis. Returns `{job_id, status, stage}` with status 202. |
| `GET /jobs/{job_id}/events` | Server-sent events: `{status: queued/running/done/error, stage, song_id?, error?}` until done or error. |
| `GET /jobs/{job_id}` | Same job object, once. |
| `GET /songs` | Library rows: `song_id, title, tonic_hz, bitmask, entropy_bits, top_raga, top_raga_score, bpm`. |
| `GET /songs/{id}` | Full `SongAnalysisReport` (schema 1.0.0; types in `src/lib/engine.ts`). |
| `GET /songs/{id}/pitch?stem=vocals\|bass\|other` | `{hop_s: 0.016, pitch_hz: [...]}`; 0 means unvoiced. `bass`/`other` exist only for separated songs. |
| `GET /songs/{id}/tdms` | `{tdms: number[][]}` for the TDMS heatmap. |
| `GET /songs/{id}/audio/{mix\|vocals\|drums\|bass\|other}` | FLAC audio for the player. |
| `POST /songs/{id}/tonic` (JSON `{hz: number \| null}`) | Override Sa (20 to 2000 Hz) or `null` to re-estimate. Returns the re-scored report. |
| `GET /songs/{id}/export?format=json\|csv` | Download the numbers. |
| `DELETE /songs/{id}` | Remove the song, its stems and its cache. |
| `GET /patterns?raga=&min_entropy=&max_entropy=&min_bpm=&max_bpm=&within_mask=&has_notes=&instrument=&limit=` | Search the library. |

Engine setting added for Lovable: `SWARAMATH_CORS_ORIGINS`, a comma-separated list of exact web addresses allowed to call the engine. Empty (the default) allows none, which is how the original local workbench works.

---

## Why not run the analysis in the cloud?

It is possible to host the engine on a rented GPU server and store stems in Supabase Storage, so the app works without anything on your PC. We did not choose it as the default because:

- Your songs would be uploaded to a server, which breaks SwaraMath's rule that audio stays on your machine.
- A GPU server costs money for every hour it runs, and it needs its own login, storage and security setup.
- It adds several moving parts (server, storage, keys) to maintain.

If you want that later, it needs a design decision recorded in `docs/adr/` first. The Lovable app would barely change: the engine address in the header would point at the server instead of `127.0.0.1`.
