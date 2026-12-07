# Data swap: Orme Construction (example)

This pack was built on placeholder data. When the real facts arrive, they go in as one JSON file with
the same shape as `00-source/dummy-facts.json` (see `00-source/real-facts.example.json`), and the
pipeline is re-run from the data files. Nothing is retyped by hand except the derived wording listed
at the end.

## 1. Where every placeholder value lives (trimmed inventory)

Output of `python scripts/data_swap.py inventory --project . --dummy 00-source/dummy-facts.json`,
shortened to the rows that matter here. The full table has 56 rows.

| Dummy path | Value | In data files | In facts-map |
|---|---|---|---|
| `founded` | 2009 | copy.fr/en/ar.json (2 each) | yes |
| `headcount` | 58 | copy.fr/en/ar.json (1 each) | yes |
| `projects_delivered` | 140 | copy.fr/en/ar.json (1 each) | yes |
| `built_area_m2` | 185000 | copy.fr/en/ar.json (1 each), printed `185 000 m²` / `185,000 m²` | yes |
| `hq.street` | 12 rue de l'Exemple | copy.fr/en/ar.json (2 each) | yes |
| `hq.city` | Ville-Exemple | copy.fr/en/ar.json (4 each) | yes |
| `phone` | +1 555 0102 | copy.fr/en/ar.json (1 each) | yes |
| `email` | contact@orme-construction.example | copy.fr/en/ar.json (1 each) | yes |
| `legal.company_number` | 000 000 000 00000 | copy.fr/en/ar.json (1 each) | no |
| `services[3].*` | Rénovation énergétique / Energy retrofit / التجديد الطاقي | copy.fr/en/ar.json | no |

## 2. Dry run with the example real file

`python scripts/data_swap.py apply --project . --dummy 00-source/dummy-facts.json --real 00-source/real-facts.example.json`
reported 12 changes per language and 3 files to change, for example:

```
profile.about.facts[0].value: '2009' -> '2007'
profile.about.facts[2].value: '185 000 m²' -> '196 500 m²'     (the French thin-space format is kept)
profile.contact.phone: '+1 555 0102' -> '+1 555 0142'
website.legal.lines[2]: "Siège : 12 rue de l'Exemple, 00000 Ville-Exemple" -> 'Siège : 40 avenue du Modèle, 00000 Ville-Modèle'
```

30 placeholder values have no real counterpart (opening hours, credentials, the fourth service, the two
placeholder projects). They stay as they are and stay in OPEN-ITEMS.md until someone supplies them.

## 3. Review by hand (the script does not rewrite sentences)

- `profile.about.lead`: "sept équipes" / "seven site teams" / "سبعة فرق" spells `site_teams` as a word. The real file says 8.
- `profile.services.heading`: "Quatre métiers" / "Four trades" / "أربعة تخصصات". The real file lists three services: reword, and switch off `energy_retrofit` in the profile config and in the site generator.
- `profile.projects.items`: the two placeholder projects appear in the profile and on the website's project cards. Replace both lists.

## 4. Then

1. `apply ... --write` (keeps a `.bak` of every changed file).
2. Rebuild the profile (`05-company-profile/build.py`) and the website generator (`07-website/tools/`).
3. `python scripts/data_swap.py check --project . --dummy 00-source/dummy-facts.json --real 00-source/real-facts.json` must exit 0.
4. The films never carried a placeholder value (`check --films-only` passed on the first run), so they are not re-cut.
5. Rebuild the hub and redeploy it (see `references/hub-gate.md`).
