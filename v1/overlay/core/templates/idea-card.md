<!--
Idea card (workflow/project-planning.md). Issue title: [I-NNN] Short idea. At `open` only the title is required.
States used: open (captured), pending (evaluated, or parked with Revisit on), blocked (needs an answer),
closed (promoted, declined or duplicate, with the Decision block filled). No other Status is valid for an idea.
Project fields (not in the body): Status, Etapa, Precisa de você, Natureza (derived: Ideia), Priority, Área.
A draft item is not an idea card: the principal creates this issue at triage. The product-owner writes the content.
Headings stay in English; section content is written in the human's language.
-->
## Resumo
- **O quê:** <a ideia em uma frase, sem jargão>
- **Por quê:** <o problema ou a oportunidade>
- **Agora:** <capturada | avaliada | estacionada até quando>
- **Falta:** <o próximo passo concreto>
- **Precisa de você:** <não | sim: a resposta esperada>

<details>
<summary>Agent sheet</summary>

### Origin
Source: <human note, ideation round, usability finding, incident> | Date: <UTC date> | Anchor: <owner/repo#N or "none">

### Problem
<who has the problem, what happens today, what would change>

### Evidence and assumptions
<signal with source and date, or [ASSUMPTION]>

### Priority basis
Method: <ICE | RICE | WSJF | MoSCoW | value vs effort> | Inputs: <the numbers or classes used>

### Recommendation
<promote as epic | promote as story | park until YYYY-MM-DD | decline>: <one-line reason>

### Decision
Decided by: <human> | Date: <UTC date> | Decision: <promote | park | decline | duplicate> | Decided in: <owner/repo#N>
Promoted to: <owner/repo#N> | Duplicate of: <owner/repo#N> | Reason: <when declined> | Revisit on: <YYYY-MM-DD when parked>

### Blocked
Reason: <...> | Unblocks: <who or what> | Prior status: <status>

</details>
