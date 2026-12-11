<!--
Release card (workflow/project-planning.md). Issue title: [L-NN] Version or launch name. One card per dated
convergence: a version release or a product launch. A container: it converges the cards listed in Children.
States: open (proposed), pending (scope and target date set), in-progress (children being delivered, checklist
being prepared), in-review (every child accepted or closed, checklist being verified), completed (checklist all
done or n/a, rollback written, waits for the human's go or no-go), accepted (the human said go), closed (shipped
with the Post-release check filled, or abandoned with the label `abandonado` and the reason). Never rejected.
`accepted` records the go decision only. Tagging, publishing, merging, migrating and deploying still need the
explicit approval the release role already requires, action by action; this card grants none of them.
Go-live checklist: one row per item, grouped by Área so a product launch covers Marketing, Operação, Segurança
and the rest; State is pending, done or n/a. Link the release-checklist.md and launch-plan.md artifacts.
Project fields (not in the body): Status, Etapa, Precisa de você, Natureza (derived: Lançamento), Due date,
Início, Priority. The release role writes the content; the principal persists it and records the go decision.
Headings stay in English; section content is written in the human's language.
-->
## Resumo
- **O quê:** <o que será lançado, sem jargão>
- **Por quê:** <o que muda para o usuário ou o negócio>
- **Agora:** <proposto | em preparação | em verificação | aguardando o seu sim ou não>
- **Falta:** <o próximo passo concreto>
- **Precisa de você:** <não | sim: decidir se o lançamento sai (go ou no-go)>

<details open>
<summary>Release sheet</summary>

### Release
Version: <...> | Target date: <YYYY-MM-DD> | Kind: <release | launch>

### Children
- <owner/repo#N> <title>

### Go-live checklist
| Area | Item | Owner | State |
|---|---|---|---|
| <Área> | <what must be true before go-live; link the templates/release-checklist.md or templates/launch-plan.md artifact instead of pasting it> | <role or person> | pending |

### Rollback
<how to undo the release, who does it, and the signal that triggers it>

### Go decision
Decided by: <human> | Date: <UTC date> | Decision: <go | no-go> | Decided in: <owner/repo#N or comment link>

### Post-release check
<what was observed after the release, by whom and when, with the evidence link; or "not measured" with the reason>

### Blocked
Reason: <...> | Unblocks: <who or what> | Prior status: <status>

### Human acceptance
pending

</details>
