# Study Planner

A static Vite + React study planner with three independent tracks: Semester, IIT JAM Mathematics, and CAT. Video watch state, notes, pauses, track tasks, and practice records stay in this browser's `localStorage` under the existing `cat-daily-progress-v1` key. JSON export/import remains available.

## Tracks and configuration

- `config/semester.json` holds the semester start/finish, course list, timetable, and exam dates. The course outline and exam dates have not been supplied yet, so those arrays are intentionally empty. Add actual course codes, names, schedules, and dates there; the app does not infer them.
- `config/sources.json` holds separate JAM and CAT start/finish and daily-minute settings. Each track has its own schedule and backlog. Sunday is the buffer day. JAM and CAT pause for the configured days before semester exam dates.
- The JAM target exam month defaults to February 2028; its exact date is marked TBA. Real Analysis and Linear Algebra are the priority-one sprint from January 4 to January 31, 2027; the remaining JAM playlists follow after that window. The Today view calculates their remaining video minutes per study day at 1x, 1.25x, and 1.5x. Topicwise PYQ counters and year checkboxes link to official 2022–2026 MA papers; question text and answers are not copied into the app.
- The Today view follows Semester → JAM → CAT. Calendar, Library, and Progress have a track filter.

## Build CAT video data

The CAT QA data build needs the local QA workbook `qa all links.xlsx`. Install dependencies and run:

```powershell
python -m pip install openpyxl yt-dlp
python scripts/build-data.py
```

This writes CAT data to `public/data/videos.json` and `public/data/skipped.json`. The workbook is not included in the repository. Do not run this script unless that workbook is present and you intend to rebuild the CAT source data.

## Build JAM playlist data

The separate JAM builder uses the five playlist URLs in `config/sources.json` and writes only `public/data/jam.json` and `public/data/jam-skipped.json`:

```powershell
python -m pip install yt-dlp
python scripts/build-jam-data.py
```

A title-based comparison with the official IIT JAM MA syllabus is in `public/data/jam-syllabus-gaps.json` and appears in Progress. It flags titles that do not explicitly indicate a syllabus topic; it cannot confirm lesson contents.

## Run locally

```powershell
npm install
npm run dev
```

The included verification script checks source data, separate scheduling, pause behavior, and legacy CAT progress import:

```powershell
npm run build
npm run verify
```

## Deploy to GitHub Pages

Enable **Settings → Pages → GitHub Actions**. The workflow builds and deploys `dist` at `https://itsmilindsahu.github.io/FINALS-/` when changes reach the deployment branch.

Use **Progress → Export JSON** to back up watch state and notes, then **Import JSON** on another device. Each device stores its own local copy.
