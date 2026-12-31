import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { createServer } from 'vite'

const videos = JSON.parse(await readFile(new URL('../public/data/videos.json', import.meta.url), 'utf8'))
const jamVideos = JSON.parse(await readFile(new URL('../public/data/jam.json', import.meta.url), 'utf8'))
const skipped = JSON.parse(await readFile(new URL('../public/data/skipped.json', import.meta.url), 'utf8'))
const sources = JSON.parse(await readFile(new URL('../config/sources.json', import.meta.url), 'utf8'))
const semester = JSON.parse(await readFile(new URL('../config/semester.json', import.meta.url), 'utf8'))
const source = await readFile(new URL('../src/App.tsx', import.meta.url), 'utf8')
const css = await readFile(new URL('../src/style.css', import.meta.url), 'utf8')
const counts = Object.fromEntries(['QA', 'DILR', 'VARC'].map(section => [section, videos.filter(v => v.section === section).length]))
assert.deepEqual(counts, { QA: 657, DILR: 475, VARC: 24 })
assert.equal(videos.filter(v => v.section === 'QA' && v.group === 'Alternate explanations').length, 306)
assert.equal(videos.filter(v => v.section === 'QA' && v.group === 'Revision pool').length, 28)
assert.equal(new Set(videos.map(v => `${v.section}:${v.id}`)).size, videos.length, 'Video IDs must be unique within each section')
assert.equal(skipped.length, 118, 'All unresolved QA links must be reported')
assert.equal(sources.jamTrack.playlists.length, 5, 'JAM must use only the five configured playlists')
assert.equal(jamVideos.length, 62, 'JAM data count must match the built configured playlist sources')
assert.deepEqual(sources.jamTrack.priorityOneSprint.topics, ['Real Analysis', 'Linear Algebra'])
assert.equal(sources.jamTrack.priorityOneSprint.finishDate, '2027-01-31')
assert.deepEqual(sources.jamTrack.paperYears.map(p => p.year), [2022, 2023, 2024, 2025, 2026])
assert(jamVideos.every(v => v.title && v.duration > 0), 'JAM metadata must have real titles and durations')
assert.equal(semester.courses.length, 0, 'Unknown semester courses must not be invented')
assert.equal(semester.examDates.length, 0, 'Unknown semester exam dates must not be invented')

const server = await createServer({ configFile: 'vite.config.ts', server: { middlewareMode: true }, appType: 'custom' })
try {
  const { makeSchedule } = await server.ssrLoadModule('/src/App.tsx')
  const progress = await server.ssrLoadModule('/src/progress.ts')
  const core = videos.filter(v => !v.group)
  const catOptions = { start: sources.catTrack.startDate, finish: sources.catTrack.finishDate, revisionStart: sources.catTrack.revisionStartDate, revisionFinish: sources.catTrack.revisionFinishDate, target: sources.catTrack.dailyMinutes }
  const jamEnd = `${sources.jamTrack.targetExamMonth}-${new Date(Number(sources.jamTrack.targetExamMonth.slice(0,4)),Number(sources.jamTrack.targetExamMonth.slice(5,7)),0).getDate()}`
  const jamOptions = { start: sources.jamTrack.startDate, finish: jamEnd, target: sources.jamTrack.dailyMinutes }
  const base = makeSchedule(videos, [], {}, '2026-12-31', catOptions)
  const allBase = base.studyDays.flatMap(d => base.byDay[d] || [])
  assert.equal(allBase.length, core.length, 'Every new lecture must appear once in the schedule')
  assert.equal(new Set(allBase.map(v => v.id)).size, allBase.length, 'No new lecture may be scheduled twice')

  const missedDays = ['2027-01-04', '2027-01-05', '2027-01-06']
  const missedIds = missedDays.flatMap(d => (base.byDay[d] || []).map(v => v.id))
  const shifted = makeSchedule(videos, [], {}, '2027-01-07', catOptions)
  assert(missedIds.length > 0, 'The three-day scenario needs assigned lectures')
  assert(missedDays.every(d => (shifted.byDay[d] || []).length === 0), 'Missed lectures must leave their original dates')
  assert(missedIds.every(id => shifted.backlogIds.has(id)), 'All missed lectures must enter the backlog')
  const afterMiss = shifted.days.flatMap(d => (shifted.byDay[d] || []).filter(v => !v.group))
  assert.equal(afterMiss.length, core.length, 'Missed-day rescheduling must keep every lecture')
  assert.equal(new Set(afterMiss.map(v => v.id)).size, afterMiss.length, 'Missed-day rescheduling must not duplicate lectures')
  assert((shifted.bufferByDay['2027-01-10'] || []).length > 0, 'Missed lectures should move to the next Sunday buffer')

  const paused = makeSchedule(videos, [['2027-01-04', '2027-01-08']], {}, '2026-12-31', catOptions)
  assert(!paused.studyDays.some(d => d >= '2027-01-04' && d <= '2027-01-08'), 'Paused dates must be removed from study days')
  assert.equal(paused.studyDays.flatMap(d => paused.byDay[d] || []).length, core.length, 'Pausing dates must retain all lectures')

  const priorityConfig = sources.jamTrack.priorityOneSprint
  const priorityVideos = jamVideos.filter(v => priorityConfig.topics.includes(v.topic))
  const priorityOptions = { start: priorityConfig.startDate, finish: priorityConfig.finishDate, target: priorityConfig.defaultDailyBudgetMinutes }
  const prioritySchedule = makeSchedule(priorityVideos, [], {}, '2026-12-31', priorityOptions)
  const priorityAssigned = prioritySchedule.studyDays.flatMap(d => prioritySchedule.byDay[d] || [])
  assert.equal(prioritySchedule.studyDays.length, 24, 'Priority-one sprint must provide six study days per week through January 31')
  assert.equal(priorityVideos.length, 32, 'Priority-one sprint must include Real Analysis and Linear Algebra only')
  assert.equal(priorityAssigned.length, priorityVideos.length, 'Every priority-one lecture must fit in the January window')
  assert(prioritySchedule.days.every(d => d <= priorityConfig.finishDate), 'Priority-one schedule must not spill into the later JAM topics')
  const laterVideos = jamVideos.filter(v => !priorityConfig.topics.includes(v.topic))
  const laterOptions = { start: '2027-02-01', finish: jamEnd, target: sources.jamTrack.dailyMinutes }
  const laterSchedule = makeSchedule(laterVideos, [], {}, '2026-12-31', laterOptions)
  assert(laterSchedule.studyDays.every(d => d >= '2027-02-01'), 'Remaining JAM playlists must follow the priority-one sprint')

  const jamSchedule = makeSchedule(jamVideos, [], {}, '2026-12-31', jamOptions)
  const jamAssigned = jamSchedule.studyDays.flatMap(d => jamSchedule.byDay[d] || [])
  assert.equal(jamAssigned.length, jamVideos.length, 'Every JAM video must be scheduled once')
  assert.equal(new Set(jamAssigned.map(v => v.id)).size, jamAssigned.length, 'JAM videos must not duplicate')
  const jamPaused = makeSchedule(jamVideos, [['2027-01-04', '2027-01-10']], {}, '2026-12-31', jamOptions)
  assert(!jamPaused.studyDays.some(d => d >= '2027-01-04' && d <= '2027-01-10'), 'Exam-week pauses must stop the JAM track')
  assert(paused.studyDays.some(d => d >= '2027-01-04' && d <= '2027-01-08') === false, 'The CAT pause must remain independent')
  const unrelatedProgress = Object.fromEntries(core.map(v => [v.id, { watched: true }]))
  const jamWithCatProgress = makeSchedule(jamVideos, [], unrelatedProgress, '2027-01-07', jamOptions)
  assert.deepEqual(jamWithCatProgress.byDay['2027-01-07'].map(v => v.id), makeSchedule(jamVideos, [], {}, '2027-01-07', jamOptions).byDay['2027-01-07'].map(v => v.id), 'CAT progress must not alter the JAM schedule')

  class MemoryStorage { data = new Map(); getItem(key) { return this.data.get(key) ?? null } setItem(key, value) { this.data.set(key, value) } }
  const storage = new MemoryStorage()
  const initial = { videos: { a1: { watched: true, note: 'review', parts: [[1, 30]] } }, pauses: [['2027-02-01', '2027-02-03']], dark: false }
  progress.saveProgress(storage, initial)
  assert.deepEqual(progress.loadProgress(storage), initial, 'Progress must survive a storage reload')
  const backup = progress.serializeProgress(initial, '2026-12-31T00:00:00.000Z')
  const restored = progress.parseProgressImport(backup, { videos: { local: { watched: true } }, pauses: [], dark: true })
  assert.equal(restored.videos.a1.note, 'review', 'Import must restore notes and watch state')
  assert.equal(restored.videos.local.watched, true, 'Import must merge existing local state')
  assert.equal(restored.dark, true, 'Import must preserve the destination theme')
  const oldExport = JSON.stringify({ videos: { oldCat: { watched: true, note: 'legacy note' } }, pauses: [], dark: false })
  const restoredOld = progress.parseProgressImport(oldExport, { videos: {}, pauses: [], dark: true })
  assert.equal(restoredOld.videos.oldCat.note, 'legacy note', 'Old CAT-only export must still import')
  const extended = progress.parseProgressImport(backup, { videos: {}, pauses: [], dark: false, jamPractice: { existing: { attempted: 2 } } })
  assert.equal(extended.jamPractice.existing.attempted, 2, 'New optional progress fields must merge without breaking import')

  assert.match(source, /sandbox','allow-scripts allow-same-origin allow-presentation/)
  assert.doesNotMatch(source, /allow-popups|allow-top-navigation|window\.open\s*\(/)
  assert.match(source, /rel=0/)
  assert.match(source, /allowfullscreen/)
  assert.match(source, /onYouTubeIframeAPIReady/)
  assert.match(css, /@media\(max-width:620px\)/)
  assert.match(css, /jan-sprint-card/)
  assert.match(source, /After this lecture/)
  console.log('CAT counts:', counts, 'Skipped:', skipped.length, 'JAM videos:', jamVideos.length)
  console.log(`Schedules: CAT ${core.length} exactly once; JAM ${jamVideos.length} exactly once; priority-one ${priorityAssigned.length} lectures by January 31; ${missedIds.length} moved after three missed days; next buffer has ${(shifted.bufferByDay['2027-01-10'] || []).length}.`)
  console.log('Pause recalculation: passed. Local reload and export/import: passed.')
  console.log('Sandbox, rel=0, fullscreen, and phone breakpoint checks: passed.')
} finally { await server.close() }
