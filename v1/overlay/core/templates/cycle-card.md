<!--
Cycle card (workflow/project-planning.md). Issue title: [C-NN] Cycle <period>. At most one cycle is in-progress.
It is the single human gate of the period and the Card reference for planning dispatches that have no card of
their own. The human answers every row of "Decisions requested" in one comment; the principal copies each answer.
States: open (proposed), pending (goal and commitment approved), in-progress (current period), in-review (period
over, review and retro being written), completed (waits for the human), accepted, closed. Never rejected.
Project fields (not in the body): Status, Etapa, Precisa de você, Natureza (derived: Ciclo).
Headings stay in English; section content is written in the human's language.
-->
## Resumo
- **O quê:** <o objetivo do ciclo em uma frase>
- **Por quê:** <o que ele destrava>
- **Agora:** <proposto | em andamento | em revisão | aguardando você>
- **Falta:** <o próximo passo concreto>
- **Precisa de você:** <não | sim: responder as decisões da tabela em um comentário>

<details open>
<summary>Cycle sheet</summary>

### Period
Period: <YYYY-MM-DD>..<YYYY-MM-DD>

### Goal
<one outcome for the period>

### Commitment
- [ ] <owner/repo#N> <title>

### Review
<script block from plan_digest.py: accepted in the period, carried over, rework rounds, waiting on the human; "not measured" where a number does not exist>

### Retro
<facts; causes; at most three proposed changes, the smallest that would help; nothing is applied before the human decides>

### Decisions requested
| # | Item | Proposal | Recommendation | Human decision |
|---|---|---|---|---|
| 1 | <owner/repo#N or topic> | <what is proposed> | <recommended option and why> | pending |

### Blocked
Reason: <...> | Unblocks: <who or what> | Prior status: <status>

### Human acceptance
pending

</details>
