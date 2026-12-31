# Study Planner

A static Vite + React study planner for CAT and IIT JAM Mathematics. The active dashboard puts CAT first and JAM second; the Semester track is hidden until actual course details and exam dates are supplied. Video watch state, notes, pauses, question records, daily practice minutes, and JSON import/export stay in this browser's `localStorage` under the existing `cat-daily-progress-v1` key.

## Daily plan

- CAT: 150 minutes of preparation plus a separate 120-minute problem-practice target.
- JAM: 60 minutes of lectures plus a separate 60-minute topicwise PYQ target.
- Combined target: 390 minutes (6 hours 30 minutes) on study days. Sunday is the buffer day.
- Real Analysis and Linear Algebra are the January sprint pair, from January 4 to January 31, 2027. Their video-time estimate is shown at 1x, 1.25x, and 1.5x, with the PYQ block additional.
- Selecting a video opens it in a full-page lecture view. JAM lectures show mapped practice questions and links to official past papers.

## Configuration and source content

`config/sources.json` holds independent CAT and JAM targets, schedules, playlist links, and official JAM paper links. `config/semester.json` still holds the semester settings; course and exam arrays are empty because the course outline and dates have not been supplied.

`public/data/jam-user-question-bank.json` contains the 22 complete question statements present in the user-provided practice PDF, grouped by topic and linked to the related official paper when available. The PDF describes a 228-question set and lists more answer-key IDs but does not include the other complete question statements. Missing problems were not generated. The displayed keys are transcribed from the provided PDF and are not independently verified.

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

## Run and verify

```powershell
npm install
npm run dev
npm run build
npm run verify
```

## Deploy to GitHub Pages

Enable **Settings → Pages → GitHub Actions**. The workflow builds and deploys `dist` at `https://itsmilindsahu.github.io/FINALS-/` when changes reach the deployment branch.

Use **Progress → Export JSON** to back up watch state, notes, question logs, and practice minutes. Import merges optional new fields while preserving older CAT-only exports.
