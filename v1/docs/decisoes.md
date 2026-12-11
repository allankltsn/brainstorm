# Decisões aplicadas na v1

Cada decisão pendente da [documentação](../../docs/09-lacunas-e-decisoes.md) foi resolvida com os critérios que você já tinha dado. A coluna "Base" cita de onde veio a decisão. O que não dava para derivar das suas instruções ficou **em aberto**, listado no fim.

## Decisões

| # | Decisão | Resolução na v1 | Base | Onde está |
|---|---|---|---|---|
| D1 | O `guilda` é o núcleo? | Sim. A v1 não reimplementa nada: é montada e instalada pelo motor do `guilda` | "Faça uma versão com a última referência usando o guilda" | `scripts/guilda_v1.py` |
| D2 | Externo primeiro, `guilda` como reserva | Sim, como perfil opcional `external-first`. Selecionar o perfil é a "decisão registrada" que o `guilda` exige para um agente de catálogo ocupar o lugar de um papel canônico | "Prefiro usar os agentes das outras ferramentas; se não existirem e no guilda sim, use ela" | `overlay/core/workflow/external-first.md`, `overlay/integrations/plugins/resolution.json` |
| D3 | Onde o trabalho acontece | Opção B: sobreposição que consome o `guilda` sem alterá-lo, para promover depois o que funcionar | Recomendação da documentação; você pediu "em outra pasta" | `overlay/` |
| D4 | Stack padrão | Perfil `nestjs-prisma` (TypeScript, Node 22+, pnpm, NestJS, Prisma, PostgreSQL, Redis, Zod, `jose`, Biome, Vitest), em conflito declarado com `nestjs-mikroorm` | "Stack com base em todos os repositórios aura" | `overlay/profiles/nestjs-prisma.json` |
| D5 | Hospedagem | Perfil `edge-cloudflare-vercel`, combinado com o `vps-k3s` do `guilda`; papel `cloudflare` novo | "Estruture para Hostinger, Cloudflare e Vercel" | `overlay/profiles/edge-cloudflare-vercel.json`, `overlay/core/roles/cloudflare.md` |
| D6 | Rastreador | GitHub Projects, com os perfis `github-projects` e `polyrepo` do `guilda` no conjunto padrão. As fases de descoberta viram épicos `[D-N]` no mesmo quadro | "GitHub Project (siga as melhores práticas)" | `PERFIS` em `scripts/guilda_v1.py`, `overlay/core/workflow/product-discovery.md` |
| D7 | Autonomia | Padrão: autonomia dentro da fase, parada em cada portão humano, produção sempre com aprovação explícita. No `guilda` isso é o contrato dos gates e do estado `accepted`, sem chave de configuração | "Padrão" | `overlay/core/workflow/product-discovery.md` |
| D8 | Ferramentas suportadas | Só Claude Code: a instalação usa `--providers claude` e não gera `.codex/` nem `AGENTS.md` | "Apenas Claude" | `instalar` em `scripts/guilda_v1.py` |

## Lacunas criadas

Seguindo "as pendentes, crie elas e me liste quais foram".

| # | Lacuna | Como foi criada | Forma no `guilda` |
|---|---|---|---|
| L1 | Analista financeiro de produto | Papel `product-finance`, ação `/finance`, template `financial-model.md` | papel, ação, template |
| L2 | Especialista Cloudflare | Papel `cloudflare`, ação `/cloudflare` | papel, ação |
| L3 | Backend específico da stack | Perfil `nestjs-prisma`. Perfil em vez de papel, para as regras valerem também para agentes externos, via briefing | perfil |
| L4 | Teto de custo e detecção de loop | Hook `orcamento.py` e script `guardrails.py` | mod `guardrails` |
| L5 | Defesa contra prompt injection | Política `untrusted-content.md` e hook `conteudo_externo.py` | política, mod |
| L6 | Release manager | Papel `release`, ação `/release`, template `release-checklist.md` | papel, ação, template |
| L7 | Enforcement técnico | Hooks `guarda_bash.py` e `guarda_arquivos.py` | mod `guardrails` |
| L8 | Fases 0 a 3 (descoberta, requisitos, design, arquitetura) | Workflow `product-discovery.md`, perfil `product-discovery`, templates `prd.md` e `launch-plan.md` | workflow, perfil, templates |
| L9 | Modelo de ameaças antes do código | Ação `/threat-model` atribuída ao papel `security` do `guilda`, com template `threat-model.md`. Não criei papel novo: o `security` já existe | ação, template |
| L10 | Vercel | Sem papel novo: o plugin oficial cobre a operação e o perfil `edge-cloudflare-vercel` traz as convenções | perfil |
| L11 | FinOps fora da AWS | Sem alterar o papel do `guilda`: o perfil `edge-cloudflare-vercel` redireciona o `finops` para VPS, Cloudflare, Vercel, CI e uso de IA | perfil |

## Gestão por quadro Kanban

Decisões que você tomou depois, sobre o quadro no GitHub Projects.

| # | Decisão | Resolução na v1 | Onde está |
|---|---|---|---|
| K1 | Colunas | Cinco etapas para você (campo `Etapa`) e os nove estados do `guilda` para os agentes (campo `Status`) | `overlay/core/workflow/kanban-board.md` |
| K2 | Poder do Scrum Master | Corrige o mecânico e cobra o resto. O mecânico são três campos derivados, corrigidos pelo script. Conteúdo nunca é preenchido por ele | `overlay/core/roles/scrum-master.md`, `overlay/integrations/kanban/audit_board.py` |
| K3 | Granularidade | Um card por história; tarefas como sub-issues | `overlay/core/templates/kanban-card.md` |
| K4 | Idioma | Resumo em português; ficha do agente em inglês | `overlay/core/templates/kanban-card.md` |
| K5 | Bloqueio técnico | Hook que nega despachar um agente sem a linha `Card: dono/repo#N` no briefing | `overlay/integrations/mod/guardrails/hooks/guarda_despacho.py` |

Um ajuste em relação ao que combinamos em K2: o papel `scrum-master` é somente leitura, como os demais papéis de diagnóstico do `guilda`. A correção mecânica é feita pelo script (`--aplicar`), que o principal roda ou autoriza. O efeito é o mesmo, com menos permissão para o agente.

## Planejamento de projetos

Padrões aplicados por recomendação, para a camada de planejamento funcionar. **Você ainda não decidiu nenhum deles:** cada linha tem a decisão correspondente em aberto, no fim deste arquivo, e todas podem ser revertidas. O único ponto que veio de você foi usar todos os modelos do GitHub Projects que fizessem sentido para o escopo; a forma de fazer isso (P13) também é recomendação. Os números P1 a P14 são desta tabela; as regras do auditor são outra coisa e se escrevem com hífen, de P-01 a P-62.

| # | Decisão | Resolução na v1 | Onde está |
|---|---|---|---|
| P1 | Onde nasce uma ideia | Rascunho do Project é só a sua caixa de entrada. A ideia vira issue `[I-NNN]` na triagem, e nenhum agente trabalha sobre rascunho | `overlay/core/workflow/project-planning.md`, `overlay/core/actions/ideas.md` |
| P2 | Épicos e fases `[D-N]` | São contêineres (natureza Roteiro), fora das regras de entrega, com ou sem o perfil | `NATUREZAS` em `overlay/integrations/kanban/audit_board.py`, `overlay/core/templates/epic-card.md` |
| P3 | Ciclo | Opcional. A duração vem da linha `Period:` do card (sugestão: uma semana); capacidade de 5 cards por ciclo | `overlay/core/templates/cycle-card.md`, `PADRAO` em `overlay/integrations/planning/planning_rules.py` |
| P4 | Áreas | Oito opções (Produto, Design, Marketing, Engenharia, Infra, Segurança, Dados, Operação), uma por card. O auditor sugere, nunca preenche | `overlay/integrations/planning/blueprints.json`, `overlay/integrations/planning/areas.json` |
| P5 | Uma resposta para vários cards | Vale para cards de planejamento, quando a resposta nomeia cada linha e cada card registra a decisão. Cards de entrega mantêm o aceite um a um | `overlay/core/workflow/project-planning.md` |
| P6 | Tabela de passagens | Uma só, a do quadro Kanban. Ciclos e rituais passam por `pending` e `in-review` | `TRANSICOES` em `overlay/integrations/kanban/audit_board.py` |
| P7 | Conjunto padrão de perfis | `project-planning` entra no padrão | `PERFIS` em `scripts/guilda_v1.py` |
| P8 | Teste no GitHub real | Não foi feito. Tudo foi testado por arquivo e com um `gh` simulado | `tests/test_planejamento.py` |
| P9 | Papel novo | Nenhum: o catálogo continua com 32 papéis. Três ações novas no `product-owner` | `overlay/catalog-additions.json` |
| P10 | Views | Criadas à mão por você, a partir da lista impressa pelo script | `overlay/integrations/planning/setup_planning.py` |
| P11 | Tipos nativos de issue | Não usados. A natureza vem do prefixo do título | `overlay/core/workflow/project-planning.md` |
| P12 | Lançamentos | Card `[L-NN]` no mesmo Project, escrito pelo papel `release`. `accepted` registra só o "go"; publicar continua exigindo aprovação explícita | `overlay/core/templates/release-card.md`, `overlay/core/actions/release.md` |
| P13 | Forma de usar os modelos do GitHub Projects | Os oito viram estruturas no mesmo Project. Nenhum Project é criado a partir de um modelo | `overlay/integrations/planning/blueprints.json` |
| P14 | Bloqueio técnico na criação de campos | Nenhum. O script só imprime a proposta por padrão, e o contrato exige a sua autorização antes do `--aplicar`. O hook não mudou | `overlay/integrations/planning/setup_planning.py` |

Um efeito sobre K2: com o planejamento, o script passa a corrigir um quarto campo derivado, `Natureza`. Conteúdo continua fora do alcance dele: a Área, por exemplo, é só sugerida.

## Em aberto (só você decide)

| # | Decisão | Por que não resolvi |
|---|---|---|
| A1 | Atualizar os projetos do produto para esta versão | Altera repositórios privados e em uso. Você ainda não autorizou. O comando está no README |
| A2 | Este repositório continua público? | Não há instrução sua sobre isso |
| A3 | Nome final do projeto | Não há instrução sua sobre isso |
| A4 | Promover a sobreposição para o `guilda` (v3) | Depende de você validar a v1 em um projeto real primeiro |
| A5 | Instalar os plugins externos da tabela de resolução | Cada um exige proposta, revisão de segurança e sua aprovação. Nada foi instalado |
| A6 | Versões exatas (React 19, Playwright no lugar de Cypress) | O perfil `nestjs-prisma` cobre o back. Para o front, os repositórios divergem e a escolha de versão é sua |
| A7 | Ideias: rascunho como caixa de entrada, ou toda ideia já como issue | Não há instrução sua sobre isso. Apliquei o rascunho (P1); reverter é tirar os rascunhos do contrato e da ação `/ideas` |
| A8 | Épicos e fases `[D-N]` fora das regras de entrega | Muda o comportamento do auditor para quem já usava o quadro. Apliquei (P2); reverter é uma linha em `NATUREZAS` |
| A9 | Ciclo: usar ou não, duração e capacidade | Depende do seu ritmo. Apliquei como opcional, com 5 cards (P3); a capacidade é uma suposição |
| A10 | Opções do campo Área | A lista é sua. Apliquei oito (P4); edite antes de criar o campo, porque trocar opções depois pode limpar valores |
| A11 | Uma resposta sua decidindo vários cards | Afeta como o seu aceite é registrado. Apliquei só para cards de planejamento (P5) |
| A12 | Atalhos de passagem para ciclos e rituais | Mexe na tabela de passagens do quadro. Mantive uma tabela só (P6) |
| A13 | `project-planning` no conjunto padrão de perfis | Apliquei (P7). Tirar o perfil não desfaz a natureza pelo título |
| A14 | Autorizar um teste num Project descartável | Só você autoriza escrever num Project. É o que falta antes de usar a camada num quadro real (P8) |
| A15 | Criar um papel de análise de produto para a área Dados | Papel novo exige registro de decisão. Não criei (P9) |
| A16 | Criar as views por API | Depende do teste de A14. Hoje são manuais (P10) |
| A17 | Tipos nativos de issue no lugar do prefixo do título | Depende do teste de A14 e de não colidir com o campo Type (P11) |
| A18 | Card de lançamento e o que o `accepted` dele autoriza | Apliquei o card `[L-NN]`, com `accepted` valendo só como "go" (P12) |
| A19 | Modelos do GitHub Projects como estruturas ou como Projects separados | Você pediu para usar os modelos; a forma eu apliquei por recomendação (P13) |
| A20 | Hook pedir confirmação ao criar campos no Project | Mudar o mod é decisão sua. Hoje só o contrato protege (P14) |
