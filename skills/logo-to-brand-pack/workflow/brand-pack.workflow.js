// OPTIONAL ACCELERATOR. The default way to run the nine agents is the Agent tool, driven by the
// orchestrating session (see references/orchestration.md). Use this script only if your Claude Code
// install has a Workflow tool and the user asked for a workflow run.
//
// It does not hold any prompt text. Every agent reads the prompt that scripts/render_prompts.py wrote
// to <root>/00-source/prompts/<role>.md, so the Agent-tool path and this path can never drift apart.
// Run `python scripts/render_prompts.py render <args.json>` BEFORE launching, and again (with --resume)
// before resuming.
//
// args: { "root": "<absolute project root, forward slashes>" }   (the same root as in args.json)

export const meta = {
  name: 'logo-to-brand-pack',
  description: 'One logo to a multilingual brand pack: brand kit, copy, AI images, Blender 3D logo and bumper, profile PDFs, brand films, website, QA',
  whenToUse: 'After the brief is written, render settings and spend caps are agreed, and render_prompts.py has written the prompts.',
  phases: [
    { title: 'Foundation', detail: 'brand kit and copy deck' },
    { title: 'Assets', detail: 'AI images, Blender 3D logo and stills, bumper' },
    { title: 'Build', detail: 'company profiles, website, brand films' },
    { title: 'Integrate & QA', detail: 'wire media into the site, verify everything, fix blockers' },
  ],
}

const A = args || {}
if (!A.root) throw new Error('args.root is required: the absolute project root (forward slashes)')
const ROOT = String(A.root).replace(/\\/g, '/').replace(/\/$/, '')
const PROMPTS = `${ROOT}/00-source/prompts`

const OUT = {
  type: 'object',
  properties: {
    status: { type: 'string', enum: ['done', 'partial', 'failed'] },
    outputs: { type: 'array', items: { type: 'string' } },
    summary: { type: 'string' },
    weak_points: { type: 'string' },
    spend_usd: { type: 'number' },
  },
  required: ['status', 'outputs', 'summary', 'weak_points', 'spend_usd'],
}

// An agent that dies on an API error resolves to null here and nothing else notices: the
// orchestrator must check _reports/<role>.json afterwards (render_prompts.py status).
const run = (role, phaseTitle) =>
  agent(`Read the file "${PROMPTS}/${role}.md" with the Read tool and follow it exactly. It is your complete brief for this task, including where to write your report.`,
    { label: role, phase: phaseTitle, schema: OUT }).catch(() => null)

phase('Foundation')
const [brand, copy] = await parallel([() => run('brand', 'Foundation'), () => run('copy', 'Foundation')])
log('Foundation complete: starting assets')

const imagesP = run('images', 'Assets')
const stillsP = run('stills', 'Assets')
const bumperP = stillsP.then(() => run('bumper', 'Assets'))

const assetsP = Promise.all([imagesP, stillsP])
const profileP = assetsP.then(() => run('profile', 'Build'))
const siteP = assetsP.then(() => run('website', 'Build'))
const filmP = Promise.all([imagesP, bumperP]).then(() => run('film', 'Build'))

const [images, stills, bumper, profile, website, film] = await Promise.all([imagesP, stillsP, bumperP, profileP, siteP, filmP])
log('Build complete: integrating and running QA')

phase('Integrate & QA')
const qa = await run('qa', 'Integrate & QA')

return { brand, copy, images, stills, bumper, profile, website, film, qa }
