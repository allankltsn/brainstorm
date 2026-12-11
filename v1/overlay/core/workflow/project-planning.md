# Project planning: ideas, roadmap, cycles, releases and areas on one Project (opt-in profile)

Applies only when the `project-planning` profile is selected, on top of
workflow/github-projects.md and workflow/kanban-board.md, which stay the contract for states,
authority, the two-layer card and the audit.

## Structures
One Project per product. A structure (ideas, roadmap, areas, cycle, triage, release) is extra
fields plus hand-made views, described in integrations/planning/blueprints.json. Only the
principal changes configuration, after the human authorizes the dry-run proposal of
integrations/planning/setup_planning.py.

## Kinds
The title prefix sets the kind; retitling changes it; a mistyped prefix is a delivery card.

| Kind | Title | Natureza | Content owner | Template (templates/) |
|---|---|---|---|---|
| idea | `[I-NNN]` | Ideia | product-owner | idea-card.md |
| roadmap item | `[E-NN]`, `[D-N]` | Roteiro | product-owner | epic-card.md |
| cycle | `[C-NN]` | Ciclo | principal | cycle-card.md |
| session | `[PL-NN]` | Ritual | principal | planning-session.md |
| release | `[L-NN]` | Lançamento | release | release-card.md |
| delivery | anything else | Entrega | as today | kanban-card.md |

## Lifecycles
Same nine states and transitions. Planning kinds never use `rejected`; an idea uses only
open, pending, blocked and closed.

| Status | Idea | Roadmap item | Cycle | Session | Release |
|---|---|---|---|---|---|
| open | captured; title is enough | listed, Horizonte set | proposed | declared | proposed |
| pending | evaluated, or parked with `Revisit on` | committed | goal and commitment approved | agenda ready | scope and target date set |
| in-progress | — | a child is active | current, at most one | round running | children in delivery |
| in-review | — | children done; outcome being checked | review and retro being written | consolidating | children done; checklist being verified |
| completed | — | outcome check written | review, retro, decisions ready | outputs, decisions ready | checklist `done` or `n/a`, rollback written |
| accepted | — | outcome accepted | every row answered | every row answered | the human said go |
| closed | promoted, declined or duplicate, with Decision | done or abandoned | decisions applied | outputs persisted | shipped and checked, or abandoned |

The principal moves planning cards; only the human moves to `accepted` (`LOG STATUS` instance
`humano <name>`); the detector moves to `blocked`. Moves made in one step may be consecutive
`LOG STATUS` lines in one comment. On a release card `accepted` records the go decision only:
tagging, publishing, merging, migrating and deploying still need the explicit approval the
`release` role requires.

## Fields
`Natureza` is derived from the title and corrected by the audit. Content, never derived:
`Horizonte` (Agora, Próximo, Depois, Algum dia), `Área` (one accountable segment per card; the
audit only suggests it) and `Início` (date, only on committed roadmap items and releases).

## Drafts and promotion
A draft item is the human's inbox, never a card: no number, no state. At triage the
principal creates `[I-NNN]` and archives the draft (integrations/planning/README.md). On
the human's decision it creates `[E-NN]` or `[S-NNN]` with `Origin: owner/repo#N`, writes
`Promoted to:` on the idea and closes it. Containers list their cards under `### Children`.

## Anchor and gate
- The brief's `Card:` line cites the card the work is about; else the cycle card in progress;
  else a `[PL-NN]` card the principal creates first. A draft never anchors a dispatch.
- One gate per period: the cycle card (optional; its `Period:` line sets the length), or a
  `[PL-NN]` card when no cycle is in progress. An idea stays `pending` while its row waits there.
- Only the human: promotes or declines an idea on merit (the principal closes exact
  duplicates); commits a roadmap item (`open -> pending`, `### Roadmap decision`) after one
  check by an instance other than the author; accepts an outcome; says go on a release;
  answers every gate row.
- Batch rule: one written answer decides several planning cards only if it names each row; the
  principal records identity, date, scope, decision and the comment link on each card.
  Delivery cards keep per-card acceptance.

## Who guarantees what
| Party | Guarantees | Never |
|---|---|---|
| product-owner | Evaluated ideas, roadmap items, proposed fields and dates, cycle goal and commitment, as bodies and decision rows | Persists, moves, decides |
| release | Release card: children, checklist, rollback | Ships without approval |
| architect, product-finance | The check before a commitment | Approve |
| scrum-master | The audit; corrects `Natureza` | Fills content, even when suggested |
| principal | Persists cards, fields and `LOG STATUS`; digest, review, retro; applies decisions | Authors product content, filters ideas on merit |

## Rituals
Actions `ideas` (triage or ideation round), `roadmap` (horizon review), `cycle` (close and
plan) and `release`; integrations/planning/plan_digest.py is a script-only digest. Product
ideation here precedes any card and does not replace the design brainstorming of an approved
item (policies/integrations.md).

## Audit
Rules P-01 to P-62 are checked by integrations/kanban/audit_board.py and listed in
integrations/planning/README.md. Planning cards get K-01 to K-04, K-06, K-07, K-15 and K-20 to
K-23, not the delivery rules. Their freshness windows replace the defaults: idea open 30 days,
parked 90 or until `Revisit on`; roadmap item open or pending 14, 45, 90, 180 days by
Horizonte, in progress 14; release 30 before work, 7 during; blocked 7; the rest in the README.

## Limits to state honestly
- Structure, not truth; GitHub enforces none of this; untested on a live Project.
- Kind follows the title; `Natureza` can drift between audits. Views are manual.
- Non-code delivery cards still face K-16. Capacity and windows are assumptions.
