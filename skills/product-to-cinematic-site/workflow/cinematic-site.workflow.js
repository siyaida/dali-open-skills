// OPTIONAL. The default path is the Agent tool, as SKILL.md describes. Use this script only when the
// user asked for a workflow run (it then runs in the background and can be resumed).
// Every agent's job lives in <skillDir>/agents/<name>.md; this script only wires them together and
// passes parameters, so the two paths never drift apart.
export const meta = {
  name: 'product-to-cinematic-site',
  description: 'Localized cinematic scroll site for a product: copy in every language, AI stills and films, scroll-experience build, integration and visual QA',
  whenToUse: 'After the scout, brand and brief phases: BRIEF.md, facts.md, the logo files and the copy skeleton exist in the project root.',
  phases: [
    { title: 'Content', detail: 'master copy, then one transcreation per language' },
    { title: 'Assets', detail: 'stills, then films, on the newest models' },
    { title: 'Engine', detail: 'scroll experience built against the copy skeleton' },
    { title: 'Integrate', detail: 'final copy and media wired into every language' },
    { title: 'QA', detail: 'screenshots in every language, defects fixed' },
  ],
}

// args (all paths absolute, forward slashes are fine on every OS):
// { root, brand, skillDir, masterLang: 'en',
//   languages: [{ code: 'fr', name: 'French', guidance: '...' }, ...]   // every language except the master
//   caps: { stillsUsd: 7, filmsUsd: 25 },
//   models: { copyMaster: null, copy: 'opus', stills: 'sonnet', films: 'sonnet', engine: null, integrate: 'opus', qa: 'opus' },
//   resumeNotes: { stills: '...' } }                                     // keys: copyMaster, copy_<code>, stills, films, engine, integrate, qa
const ROOT = String(args.root || '').replace(/\\/g, '/')
const SKILL = String(args.skillDir || '').replace(/\\/g, '/')
if (!ROOT || !SKILL || !args.brand) throw new Error('args.root, args.skillDir and args.brand are required')
const BRAND = args.brand
const MASTER = args.masterLang || 'en'
const LANGS = args.languages || []
const CAPS = Object.assign({ stillsUsd: 7, filmsUsd: 25 }, args.caps || {})
// null = inherit the session model. Decide before launch: changing it mid-run restarts every in-flight agent.
const MODELS = Object.assign({ copyMaster: null, copy: 'opus', stills: 'sonnet', films: 'sonnet', engine: null, integrate: 'opus', qa: 'opus' }, args.models || {})
const NOTES = args.resumeNotes || {}
const ALL_LANGS = [MASTER, ...LANGS.map(l => l.code)].join(', ')

const REPORT = {
  type: 'object',
  properties: {
    done: { type: 'boolean' },
    summary: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    weak_points: { type: 'array', items: { type: 'string' } },
    spend_usd: { type: 'number' },
  },
  required: ['done', 'summary', 'files', 'weak_points'],
}

const task = (file, params, noteKey) => {
  const lines = Object.entries(Object.assign({ ROOT, SKILL_DIR: SKILL, BRAND }, params))
    .map(([k, v]) => `${k}: ${typeof v === 'string' ? v : JSON.stringify(v)}`)
  if (NOTES[noteKey]) lines.push(`RESUME NOTE: ${NOTES[noteKey]}`)
  return `Read ${SKILL}/agents/${file}.md and follow it exactly (ignore its front matter). Your parameters:\n${lines.join('\n')}`
}
const opts = (label, phase, modelKey) => {
  const o = { label, phase, schema: REPORT }
  if (MODELS[modelKey]) o.model = MODELS[modelKey]
  return o
}
const short = (r) => r ? `${r.summary}\nWeak points: ${(r.weak_points || []).join(' | ')}` : '(this agent returned nothing: check its outputs on disk)'

const copyChain = (async () => {
  const master = await agent(task('cinematic-copy-master', { MASTER }, 'copyMaster'), opts(`copy:${MASTER}`, 'Content', 'copyMaster'))
  const tr = await parallel(LANGS.map(l => () => agent(
    task('cinematic-transcreator', { MASTER, LANGUAGE: `${l.code} (${l.name})`, GUIDANCE: l.guidance || '' }, 'copy_' + l.code),
    opts(`copy:${l.code}`, 'Content', 'copy'))))
  return { master, tr }
})()

const assetChain = (async () => {
  const stills = await agent(task('cinematic-stills', { ALL_LANGS, CAP: CAPS.stillsUsd }, 'stills'), opts('assets:stills', 'Assets', 'stills'))
  const films = await agent(task('cinematic-films', { CAP: CAPS.filmsUsd }, 'films'), opts('assets:films', 'Assets', 'films'))
  return { stills, films }
})()

const enginePromise = agent(task('cinematic-engine', { ALL_LANGS }, 'engine'), opts('site:engine', 'Engine', 'engine'))

const [copy, assets, engine] = await Promise.all([copyChain, assetChain, enginePromise])
log('Copy, assets and engine are done; integrating.')

const reports = [
  `COPY ${MASTER}: ` + short(copy.master),
  ...LANGS.map((l, i) => `COPY ${l.code}: ` + short(copy.tr[i])),
  'STILLS: ' + short(assets.stills), 'FILMS: ' + short(assets.films), 'ENGINE: ' + short(engine),
].join('\n\n')

const integrated = await agent(task('cinematic-integrator', { ALL_LANGS, REPORTS: reports }, 'integrate'), opts('site:integrate', 'Integrate', 'integrate'))
const qa = await agent(task('cinematic-qa', { ALL_LANGS, 'INTEGRATION REPORT': short(integrated) }, 'qa'), opts('site:qa', 'QA', 'qa'))

return { copy, assets, engine, integrated, qa }
