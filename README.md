# CAT Daily

A private, static Vite + React study dashboard. Watch data and notes stay in this browser's `localStorage`; there is no account or backend.

## Build video data

Keep the QA workbook in the project root as `qa all links.xlsx`. Edit `config/sources.json` to change playlist URLs or the start, finish, and daily target settings. Install Python packages and `yt-dlp`, then run:

```powershell
python -m pip install openpyxl yt-dlp
python scripts/build-data.py
```

The script reads YouTube hyperlinks from worksheet cells, obtains authoritative titles and durations with `yt-dlp`, and writes `public/data/videos.json` plus `public/data/skipped.json`. Read the skipped report before studying: unavailable links are not replaced with invented videos. The browser additionally catches embed errors from the IFrame API.

## Run locally

```powershell
npm install
npm run dev
```

## Change dates

Change `startDate`, `finishDate`, `revisionStartDate`, `revisionFinishDate`, and `dailyTargetMinutes` in `config/sources.json`, then rebuild data if playlist sources changed. Pause ranges can also be managed from Progress. Progress remains keyed by YouTube ID when the schedule recalculates.

The configured Gejo playlist has 24 VARC concept and strategy videos, not actual CAT paper PYQs. It is included because it was selected as the VARC source; it does not satisfy the original PYQ-only constraint.

## Deploy to GitHub Pages

Create a GitHub repository named `cat-daily` under `itsmilindsahu`, authenticate with `gh auth login -h github.com`, then push this project to its `main` branch. Enable **Settings → Pages → GitHub Actions**. The included workflow builds and deploys `dist`; the Pages base path is `/cat-daily/`. Later redeploys run automatically after a push to `main`.

Use **Progress → Export JSON** to back up watch state and notes, then **Import JSON** on another device. Each device stores its own local copy.
