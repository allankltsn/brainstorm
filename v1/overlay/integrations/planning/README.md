# Planejamento de projetos

Peças do contrato `core/workflow/project-planning.md` (perfil `project-planning`). O perfil põe
várias estruturas de planejamento no MESMO GitHub Project do produto: ideias, roteiro, ciclos,
lançamentos, áreas e triagem. Cada estrutura é feita de campos e views a mais; os nove valores de
Status e a tabela de autoridade não mudam.

| Arquivo | Para quê |
|---|---|
| `blueprints.json` | As estruturas como dados: campos, views, passos manuais, donos e regras de cada uma |
| `areas.json` | Área de cada papel do catálogo, usada só para sugerir a Área de um card |
| `planning_rules.py` | As 29 regras P, sem IA. Não tem linha de comando: é carregado por `../kanban/audit_board.py` |
| `setup_planning.py` | Imprime a proposta de configuração (campos, views, passos manuais); só cria campos com `--aplicar` |
| `plan_digest.py` | Resumo do planejamento, só leitura: o que espera você, ideias, roteiro, ciclo, lançamentos, fluxo |
| `example-planning.json` | Quadro fictício com cards de planejamento e erros plantados, para demonstração e testes |

Os modelos de card estão em `core/templates/`: `idea-card.md`, `epic-card.md`, `cycle-card.md`,
`planning-session.md` e `release-card.md`. As ações são `/ideas`, `/roadmap` e `/cycle` (papel
`product-owner`), `/release` (papel `release`) e `/board` (papel `scrum-master`).

## Natureza do card

A natureza vem do prefixo do título, sempre. Mudar o título muda a natureza; um prefixo errado cai
em entrega e é cobrado pelas regras de entrega. O campo `Natureza` só espelha o título, e a
auditoria o corrige.

| Título | Natureza | Modelo | Dono do conteúdo |
|---|---|---|---|
| `[I-NNN] ...` | Ideia | `idea-card.md` | product-owner |
| `[E-NN] ...`, `[D-N] ...` | Roteiro | `epic-card.md` | product-owner |
| `[C-NN] ...` | Ciclo | `cycle-card.md` | principal |
| `[PL-NN] <Ritual>: <tema>` | Ritual | `planning-session.md` | principal |
| `[L-NN] ...` | Lançamento | `release-card.md` | release |
| qualquer outro | Entrega | `kanban-card.md` | como já era |

Rascunho (draft) do Project não é card: não tem número, estado nem despacho. É a caixa de entrada
do humano, e a auditoria só conta quantos existem.

## Estruturas

Resumo de `blueprints.json`. Uma estrutura está ativa quando os campos dela existem no Project;
as regras que dependem de um campo só valem quando o export traz a chave correspondente, então dá
para adotar uma estrutura de cada vez.

| Estrutura | Para quê | Cards | Campos | Views (obrigatória em negrito) | Ação |
|---|---|---|---|---|---|
| `delivery` | Construir e validar histórias (o quadro Kanban que já existe) | entrega | Status, Etapa, Precisa de você, Gates, Agent, Priority, Natureza | **Quadro** (editar o filtro) | `/board` |
| `ideas` | Capturar, avaliar e decidir ideias | rascunho, ideia | Natureza, Priority, Área | **Ideias**, Caixa de entrada | `/ideas` |
| `roadmap` | Horizontes Agora, Próximo, Depois e Algum dia; datas só no que foi comprometido | roteiro | Natureza, Horizonte, Início, Due date, Área, Priority | **Horizontes**, Roteiro | `/roadmap` |
| `areas` | Fatiar os cards pelo segmento que responde por eles | ideia, roteiro, entrega | Área | Por área | nenhuma |
| `cycle` | Objetivo, compromisso, revisão, retrospectiva e um portão humano por período | ciclo, ritual | Natureza | Planejamento | `/cycle` |
| `triage` | Ver o que entrou e ainda não foi triado | entrega (`[bug-N]`, cards em open) | Priority, Área, Type | Triagem, Bugs | `/ideas` sem argumentos |
| `release` | Convergir cards numa data, com checklist, rollback e decisão de ir ou não ir | lançamento | Natureza, Due date, Início, Priority | Lançamentos, Calendário | `/release` |
| `portfolio` | Vários produtos (fica para depois) | nenhum | nenhum | nenhuma | nenhuma |

O mínimo para começar são duas views novas (Ideias e Horizontes) e a edição do filtro da view
Quadro. Os filtros de cada view estão em `blueprints.json`, com o que ainda não foi conferido na
lista `unverified` de cada uma.

### Modelos do GitHub Projects

Os oito modelos embutidos do GitHub são projetos separados, com Status próprio. Aqui cada um vira
uma estrutura dentro do mesmo Project. A última coluna descreve o que os modelos oferecem pelo que
se conhece deles: o conteúdo dos modelos não foi lido da API nem conferido na interface.

| Modelo do GitHub | Estrutura aqui | O que entra | O que fica de fora e por quê |
|---|---|---|---|
| Team planning | `cycle`, `areas` | Ciclo com objetivo e compromisso; fatia por Área; capacidade como número de cards que você consegue aceitar por ciclo | Campo de iteração e capacidade por pessoa: agentes não são usuários do GitHub, e o `gh project` não cria campo de iteração (nível 2, depois) |
| Feature release | `roadmap`, `release` | Itens de roteiro com datas quando comprometidos; card de lançamento com os filhos que precisam convergir | O Status Todo, In Progress, Done e os workflows automáticos: o contrato usa os nove estados e move por autoridade |
| Kanban | `delivery` | O quadro por Etapa que já existe | Limite de coluna da interface: o GitHub não o impõe; a regra K-25 conta o trabalho em andamento |
| Bug tracker | `triage`, `ideas` | Views Triagem e Bugs; o padrão de triagem aplicado à caixa de entrada de ideias | Um Project só de bugs: `[bug-N]` é card de entrega no mesmo Project e mantém os gates |
| Iterative development | `cycle` | Um card por período, com revisão, retrospectiva e o próximo compromisso | Campo Sprint e views por iteração: nível 2, criado na interface |
| Product launch | `release`, `areas` | Checklist de entrada em produção agrupado por Área, data alvo, decisão de ir ou não ir | Um Project por lançamento: aqui o lançamento é um card `[L-NN]` no Project do produto |
| Roadmap | `roadmap` | Horizontes em quadro e a linha do tempo com Início e Due date | Data em todo item: só o que foi comprometido recebe data |
| Team retrospective | `cycle` | Bloco Retro do card de ciclo e rituais `[PL-NN] Retro: <tema>` | Quadro de colunas para notas soltas: a retrospectiva parte dos fatos do resumo e propõe no máximo três mudanças |

## Propor a configuração

```bash
python setup_planning.py --listar                                    # lista as estruturas de blueprints.json
python setup_planning.py --owner <dono> --projeto <número>           # proposta (não altera nada)
python setup_planning.py --campos campos.json                        # o mesmo, a partir de um arquivo
python setup_planning.py --owner <dono> --projeto <número> --estrutura ideas,roadmap
python setup_planning.py --checklist                                 # só as views e os passos manuais
python setup_planning.py --owner <dono> --projeto <número> --aplicar     # cria os campos que faltam
python setup_planning.py ... --json                                  # saída para máquinas
```

Sem `--aplicar` o script só imprime a proposta. Para cada campo que as estruturas usam diz `criar`
(campo de planejamento que falta), `ok`, `divergente` (opções faltando ou sobrando, ou campo de
seleção sem opções) ou `falta` (campo de origem guilda ou kanban que não existe). Depois lista as
views a criar à mão, com o filtro de cada uma e o que ainda não foi conferido, e os passos manuais.
O script não lê as views que já existem. Sem `--estrutura` valem todas as estruturas com
`"state": "now"`; com `--estrutura` entram também as que elas exigem (`requires`), marcadas como
`(exigida)`. `--listar` e `--checklist` não precisam da lista de campos.

Um campo `falta` de origem kanban é criado por `../kanban/setup-kanban-fields.sh`. Um de origem
guilda vem de `../github-projects/setup-project.sh`, que cria um Project novo: num Project que já
existe, crie o campo à mão. Nomes de campos e de opções são comparados sem acento nem caixa, como
no auditor. Só campos de seleção têm o tipo conferido.

`--campos` lê a saída salva de `gh project field-list <número> --owner <dono> --format json`,
para uso sem rede. `--aplicar` só funciona ao vivo e só cria campos de origem `planning` que
faltam (Natureza, Horizonte, Área, Início), pelo `gh project field-create`. Nunca apaga, renomeia
ou edita opções, nunca cria campo de iteração e nunca cria views.

Código de saída: `0` nada a criar e nada divergente, `1` há algo pendente ou divergente, `2` falha
de leitura ou de uso (inclui `--aplicar` com `--campos` e estrutura desconhecida). `--listar` e
`--checklist` saem com `0`.

Mudar a configuração do Project é decisão sua: o principal mostra a proposta e só roda `--aplicar`
depois da sua autorização (`core/workflow/github-projects.md`). Crie todas as opções de uma vez:
trocar a lista de opções de um campo depois pode limpar os valores já gravados nos cards.

## Auditar

A entrada da auditoria é uma só, a do quadro Kanban:

```bash
python ../kanban/audit_board.py --owner <dono> --projeto <número>
python ../kanban/audit_board.py --arquivo example-planning.json --agora 2026-11-16T00:00:00Z
python ../kanban/audit_board.py ... --capacidade 5 --agora-max 3 --rascunhos-max 20
python ../kanban/audit_board.py --owner <dono> --projeto <número> --aplicar   # corrige só campos derivados
```

Cards de planejamento recebem as regras K neutras (K-01 a K-04, K-06, K-07, K-15, K-20 a K-23) e
as regras P abaixo; não recebem as regras de entrega (Definition of Ready, Staffing, evidência,
gates num SHA, Definition of Done, K-24 e K-25). Cards de entrega são auditados como sempre, mais
P-02, P-50 e P-51 quando o export traz as chaves. `--aplicar` corrige Etapa, Precisa de você,
Gates e Natureza; Área, Horizonte, datas, decisões e recomendações são conteúdo e são cobradas do
responsável, mesmo quando o script imprime uma sugestão.

## Resumo do planejamento

```bash
python plan_digest.py --owner <dono> --projeto <número>
python plan_digest.py --arquivo example-planning.json --agora 2026-11-16T00:00:00Z
python plan_digest.py ... --secao precisa --secao roteiro      # só algumas seções
python plan_digest.py ... --desde 2026-11-09 --ate 2026-11-15  # período da seção Fluxo
python plan_digest.py ... --proximo-id I                       # só o próximo id livre (I, E, D, C, PL, L, S)
python plan_digest.py ... --json
```

Só lê. Imprime em Markdown as seções abaixo; `--secao` (pode repetir) escolhe pelo nome da
primeira coluna e tira o cabeçalho. Número que não pode ser calculado sai como "não medido".
Código de saída: `0` ok, `2` falha de leitura ou de uso.

| `--secao` | Seção | O que traz |
|---|---|---|
| `precisa` | Precisa de você | Cards em completed e blocked, do mais antigo para o mais novo, com a data do último movimento, o que o Resumo pede e as decisões sem resposta |
| `ideias` | Ideias | Rascunhos com a idade, ideias em open, ideias em pending pela recomendação, ideias em estado que ideia não usa e as fechadas no período |
| `roteiro` | Roteiro | Itens vivos por Horizonte, filhos aceitos sobre o total, Due date vencida e item parado além da janela da P-04 |
| `ciclo` | Ciclo | Card atual (em in-progress; sem ele, em in-review), período, dias restantes, objetivo e compromisso aceito sobre o total |
| `lancamentos` | Lançamentos | Cards de lançamento vivos pela data alvo, dias restantes, filhos e linhas prontas do checklist |
| `areas` | Áreas | Ideias, itens de roteiro e cards de entrega vivos por Área, só quando a chave `area` existe |
| `triagem` | Triagem | Cards de entrega em open sem Priority ou sem Área |
| `fluxo` | Fluxo | No período: aceites (`-> accepted`), rodadas de retrabalho (`-> rejected`), horas em completed ou blocked até o movimento seguinte e o compromisso do ciclo levado adiante |

O período da seção Fluxo, e das ideias fechadas, é o de `--desde` e `--ate`; sem eles, o `Period`
do ciclo atual; sem ciclo, os últimos 7 dias. As datas saem das linhas `LOG STATUS`: card com
`"log": null` não entra na conta, e o resumo diz quantos são. `--proximo-id` devolve o maior número
visto nos títulos mais um, com zeros à esquerda (`I-006`, `E-04`, `C-08`, `PL-02`, `L-03`); ao vivo
lê só a lista de itens, sem os comentários.

O principal roda o resumo no início da sessão e antes de `/ideas`, `/roadmap` e `/cycle`. Não há
despacho de agente para isso.

## Chaves do export

O formato é o de `../kanban/README.md`, com chaves opcionais. Cada regra ligada a um campo só vale
quando o card traz a chave; no modo ao vivo a chave entra quando o Project tem o campo.

```json
{"rascunhos": [{"title": "ideia solta", "created_at": "2026-10-20T12:00:00Z", "item_id": "PVTI_x"}],
 "cards": [{"repo": "exemplo/hub", "number": 40, "title": "[E-01] Título", "status": "in-progress",
            "natureza": "Roteiro", "horizonte": "Agora", "area": "Engenharia", "priority": "high",
            "inicio": "2026-11-02", "due": "2026-11-30", "type": "epic", "labels": [],
            "updated_at": "2026-11-15T09:00:00Z", "body": "<corpo da issue>", "log": ["<comentários>"]}]}
```

| Chave | Campo do Project | Liga |
|---|---|---|
| `natureza` | Natureza | P-02 |
| `horizonte` | Horizonte | P-22, P-23 e a janela de P-04 do item de roteiro |
| `area` | Área | P-50 |
| `priority` | Priority | P-51 |
| `inicio`, `due` | Início, Due date | P-24; `due` também serve de data alvo na P-60 |
| `labels` | etiquetas da issue | `abandonado` dispensa a P-62 |
| `rascunhos` (no topo) | itens em rascunho | P-03 |
| `log: null` | comentários não lidos | K-21 a K-23 não são conferidas nesse card, e o relatório diz quantos são |

## Regras P

Erros bloqueiam; avisos são listados. "Cobra de" é quem deve resolver.

| Regra | Vale para | Confere | Cobra de | Gravidade | Só quando |
|---|---|---|---|---|---|
| P-01 | cards de planejamento | Status permitido para a natureza (ideia: open, pending, blocked, closed; as outras: todos menos rejected) | quem moveu (última instância do LOG STATUS; sem diário, principal) | erro | sempre |
| P-02 | todo card | Campo Natureza igual à natureza do título (correção mecânica) | scrum-master | aviso | chave `natureza` |
| P-03 | rascunhos | Mais de `--rascunhos-max` (20) rascunhos, ou algum com mais de 14 dias quando a data é conhecida | product-owner | aviso | há rascunhos no export |
| P-04 | cards de planejamento | Parado além das janelas abaixo (substitui a K-24); ideia estacionada fica isenta até `Revisit on` | dono do conteúdo: product-owner (ideia, roteiro), principal (ciclo, ritual), release (lançamento) | aviso | `updated_at` presente |
| P-05 | cards de planejamento | Não auditado: filho ou card do compromisso fora do quadro auditado, ou o módulo de regras não pôde ser carregado | scrum-master | aviso | sempre |
| P-10 | ideia em pending ou blocked | Problem, Priority basis e Recommendation preenchidos | product-owner | erro | sempre |
| P-11 | ideia em closed | Bloco Decision: Decided by, Date, Decision (promote, decline ou duplicate) e `Promoted to`, `Duplicate of` ou Reason conforme a decisão | principal | erro | sempre |
| P-20 | item de roteiro de pending a accepted | Outcome, Success metric e Scope preenchidos | product-owner | erro | sempre |
| P-21 | item de roteiro de pending a accepted | Roadmap decision: Decided by, Date, Decided in (erro); `Checked by` vazio (aviso) | principal | erro ou aviso | sempre |
| P-22 | item de roteiro | Em open ou pending sem Horizonte; em in-progress ou in-review com Horizonte diferente de Agora | product-owner | aviso | chave `horizonte` |
| P-23 | itens de roteiro | Mais de `--agora-max` (3) itens vivos no horizonte Agora | product-owner | aviso | chave `horizonte` |
| P-24 | item de roteiro e lançamento | Início depois de Due date (erro); Due date vencida sem estar em completed, accepted ou closed (aviso) | product-owner (roteiro), release (lançamento) | erro ou aviso | chaves `inicio`, `due` |
| P-25 | item de roteiro e lançamento, de in-progress a accepted | Nenhuma referência na seção Children | product-owner (roteiro), release (lançamento) | erro | sempre |
| P-26 | item de roteiro e lançamento em in-review, completed ou accepted | Um filho encontrado no quadro não está accepted nem closed | principal | erro | sempre |
| P-27 | item de roteiro em completed ou accepted | Outcome check preenchido | principal | erro | sempre |
| P-28 | item de roteiro e lançamento em in-progress | Todos os filhos accepted ou closed: mover para in-review | principal | aviso | todos os filhos no export |
| P-30 | ciclos | Mais de um ciclo em in-progress | principal | erro | sempre |
| P-31 | ciclo de pending a accepted | Period válido, Goal e ao menos uma referência em Commitment | product-owner | erro | sempre |
| P-32 | ciclo em pending ou in-progress | Compromisso acima de `--capacidade` (5) | product-owner | aviso | sempre |
| P-33 | ciclo em completed ou accepted | Review e Retro preenchidos | principal | erro | sempre |
| P-34 | ciclo em in-progress | Mais de 2 dias depois do fim do Period | principal | aviso | sempre |
| P-40 | ritual depois de open (menos closed) | `Ritual:` válido; Goal e Inputs preenchidos; ao menos um participante com função e instância | principal | erro | sempre |
| P-41 | ritual e ciclo em completed ou accepted | Toda linha de Decisions requested tem recomendação; o ritual também precisa de Outputs | principal | erro | sempre |
| P-42 | ritual e ciclo em accepted ou closed | Toda linha de decisão tem a resposta humana | principal | erro | sempre |
| P-50 | item de roteiro; ideia e card de entrega depois de open; nenhum em closed | Área vazia; a mensagem traz a sugestão de `areas.json`; nunca é corrigida | product-owner | aviso | chave `area` |
| P-51 | card de entrega em open | Sem Priority e sem atualização há mais de 7 dias (não triado) | product-owner | aviso | chave `priority` |
| P-60 | lançamento de pending a accepted | Linha Release com Target date válida (ou a chave `due`) e Rollback preenchido | release | erro | sempre |
| P-61 | lançamento em completed ou accepted | Toda linha do Go-live checklist tem Owner e State `done` ou `n/a` (ao menos uma linha) | release | erro | sempre |
| P-62 | lançamento em accepted ou closed, sem a etiqueta `abandonado` | Go decision: Decided by, Date, Decision (go ou no-go); closed com go também precisa de Post-release check; accepted com no-go é erro | principal | erro | sempre |

Janelas da P-04, em dias sem atualização:

| Natureza | Estado | Janela |
|---|---|---|
| Ideia | open | 30 |
| Ideia | pending | 90; com `Revisit on` preenchido, só depois dessa data |
| Roteiro | open, pending | 14 (Agora), 45 (Próximo), 90 (Depois), 180 (Algum dia), 30 sem Horizonte |
| Roteiro | in-progress; in-review | 14; 7 |
| Ciclo | in-review | 7 |
| Ritual | pending, in-progress, in-review | 7 |
| Lançamento | open, pending; in-progress, in-review | 30; 7 |
| qualquer uma | blocked | 7 |

Card em completed espera você: aparece no resumo e não é cobrado de nenhum agente. Correções
mecânicas depois desta camada: Etapa, Precisa de você, Gates e Natureza.

## Receitas gh

As opções abaixo existem na ajuda do `gh` 2.89.0; nenhuma foi executada contra um Project real.

Anotar uma ideia ditada como rascunho:

```bash
gh project item-create <número> --owner <dono> --title "<ideia em uma linha>"
```

Transformar um rascunho em ideia (na triagem, pelo principal):

```bash
python plan_digest.py --owner <dono> --projeto <número> --proximo-id I
gh issue create --repo <dono>/<hub> --title "[I-NNN] <título>" --body-file <arquivo>
gh project item-add <número> --owner <dono> --url <URL da issue>
gh project item-archive <número> --owner <dono> --id <id do rascunho>
```

Criar um card de ritual, para servir de portão e de âncora do despacho quando não há ciclo em
andamento:

```bash
python plan_digest.py --owner <dono> --projeto <número> --proximo-id PL
gh issue create --repo <dono>/<hub> --title "[PL-NN] Ideação: <tema>" --body-file <arquivo>
gh project item-add <número> --owner <dono> --url <URL da issue>
```

Gravar uma data (Início ou Due date) num card:

```bash
gh project item-edit --id <id do item> --project-id <id do project> --field-id <id do campo> --date 2026-12-01
```

Os ids saem de `gh project view`, `gh project field-list` e `gh project item-list`, todos com
`--format json`. Cada chamada de `item-edit` grava um campo só. O vínculo de sub-issue entre o
épico e as histórias é feito na interface ou por `gh api`; a auditoria lê a hierarquia da seção
Children do card.

## Limites

- **Nada aqui foi testado contra o GitHub real.** Isso inclui a leitura de rascunhos, datas e
  valores de seleção pelo `gh project item-list`, a criação de campos, o `--aplicar`, os nomes com
  acento nos filtros e todo filtro além das formas `campo:valor` e `-campo:valor`, as únicas que
  aparecem na ajuda do `gh`. O modo por arquivo tem testes.
- As views são criadas à mão. Uma estrutura só existe de fato quando você cria as views dela.
- A auditoria confere estrutura, não verdade. O GitHub não impede ninguém de mover um card.
- A natureza segue o prefixo do título, e o campo Natureza pode divergir entre uma auditoria e
  outra.
- Mudança de comportamento: cards `[E-NN]` e `[D-N]` deixam de receber as regras de entrega, com
  ou sem o perfil.
- A hierarquia é lida da lista Children, não das sub-issues nativas. Uma lista que discorda do
  GitHub não é detectada.
- No modo ao vivo a idade do rascunho é desconhecida, então a P-03 só conta a quantidade.
- `--proximo-id` só vê os itens que o quadro devolve. Um card arquivado no Project não entra na
  conta, e o id dele pode ser sugerido de novo: confira antes de criar a issue.
- O resumo repete o que está escrito no quadro. As horas esperando você somam o tempo em completed
  e blocked pelo diário, mesmo quando o bloqueio não dependia de você.
- No modo ao vivo os comentários de cards em closed não são lidos, e as transições deles não são
  auditadas. O relatório diz quantos são.
- `accepted` num card de lançamento registra só a decisão de ir. Criar tag, publicar, fazer merge,
  migrar e implantar continuam exigindo a sua aprovação explícita para cada ação.
- Cards de entrega que não são código (marketing, design, dados) ainda não chegam a completed de
  forma honesta: a K-16 exige review, security e qa no mesmo SHA. A Área só fatia.
- Sub-issues de tarefa escritas com `templates/issue.md` do guilda ainda falham na K-06 e nas
  K-08 a K-10.
- A prévia de status de issue do GitHub pode sincronizar o Status pelo nome da opção e mover
  cards sem um ator. Não foi conferido.
- Ciclos e rituais passam por pending e in-review como qualquer card; é escrituração do principal.
- A área Dados não tem papel canônico no catálogo.
- A capacidade de 5 cards por ciclo e todas as janelas são suposições. Os textos das ações não
  foram avaliados em trabalho real, e a camada não foi usada numa sessão real.
- Os nomes `/ideas`, `/roadmap` e `/cycle` não foram conferidos contra comandos embutidos do
  Claude Code.
