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

{{file:src/lib/engine.ts}}
````

### Prompt 2: the playable swara graph

````text
Add the main visualisation: a canvas swara graph with synced multi-stem audio playback. Time is on the X axis, swara rows (S r R g G m M P d D n N across octaves, Sa in gold) on the Y axis, one coloured line per stem. It plays the stems from the engine as separate <audio> elements kept in sync; tick a stem to hear and see it, Solo to hear one alone, All to restore. Use this code exactly. Do not place it on the page yet.

{{file:src/components/SwaraGraph.tsx}}
````

### Prompt 3: tonic, raga table, heatmaps, timeline

````text
Add four result components. Use this code exactly. Do not place them on the page yet.

{{file:src/components/TonicPanel.tsx}}

{{file:src/components/RagaTable.tsx}}

{{file:src/components/Heatmap.tsx}}

{{file:src/components/InstrumentTimeline.tsx}}
````

### Prompt 4: upload, library, engine status, pattern explorer

````text
Add four more components. Use this code exactly. Do not place them on the page yet.

{{file:src/components/UploadCard.tsx}}

{{file:src/components/Library.tsx}}

{{file:src/components/EngineStatus.tsx}}

{{file:src/components/PatternExplorer.tsx}}
````

### Prompt 5: the page

````text
Replace src/pages/Index.tsx with the code below, exactly. It wires every component together: engine status bar, upload, library on the left, and the song view (summary, swara graph, tonic panel, sections and instruments, raga ranking, heatmaps) with a second tab for the pattern explorer. Make sure "/" renders this page. Set the browser tab title to "SwaraMath".

{{file:src/pages/Index.tsx}}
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
