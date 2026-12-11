# 13. Planejamento de projetos

Como o mesmo quadro do GitHub Projects passa a carregar **o que vem antes e em volta da entrega**: ideias, roteiro, ciclos, lançamentos, áreas e triagem. E como isso acontece **sem multiplicar quadros nem interrupções**: tudo fica no Project do produto, e você decide em um ponto só por período.

A estratégia tem quatro ideias:

1. **Um Project só:** cada estrutura de planejamento são campos e views a mais no quadro do produto. Os nove estados e a tabela de autoridade não mudam.
2. **A natureza vem do título:** o prefixo diz se o card é ideia, item de roteiro, ciclo, ritual, lançamento ou entrega. Cada natureza tem estados, dono e regras próprios.
3. **Um portão por período:** as decisões pedidas a você ficam na tabela de um único card, e uma resposta escrita resolve todas.
4. **A mesma auditoria cobra:** 29 regras novas entram no auditor do quadro, e o Scrum Master cobra de cada responsável o que falta.

Está implementada na [`v1`](../v1/README.md), como o perfil `project-planning`, que se apoia nos perfis `github-projects` e `kanban-board` (veja a [gestão por quadro Kanban](12-kanban.md)).

> **O que foi verificado.** As regras, o resumo e a proposta de configuração têm 38 testes próprios, todos sobre arquivos: um quadro fictício e listas de campos salvas. Os caminhos que falam com o GitHub foram exercitados só com um `gh` simulado dentro dos testes. **Nada foi testado contra o GitHub real:** nem a leitura do quadro, nem a criação de campos, nem os filtros das views, que você cria à mão. A camada também não foi usada numa sessão real de trabalho. As imagens de terminal mostram saídas reais sobre o quadro de exemplo.

---

## 1. Estruturas no mesmo Project

![Estruturas](assets/planejamento/p01-estruturas.svg)

Os modelos prontos do GitHub Projects (Kanban, Roadmap, Bug tracker e os demais) são projetos separados, cada um com o seu Status. Aqui a escolha foi a contrária: **um Project por produto**, e cada modelo vira uma **estrutura** dentro dele. Uma estrutura é um conjunto de campos, views e regras, descrito como dados em [`blueprints.json`](../v1/overlay/integrations/planning/blueprints.json).

| Estrutura | Para quê | Cards | Campos que usa | Views (obrigatória em negrito) |
|---|---|---|---|---|
| `delivery` | Construir e validar histórias: o quadro Kanban que já existia | entrega | Status, Etapa, Precisa de você, Gates, Agent, Priority, Natureza | **Quadro** (só muda o filtro) |
| `ideas` | Capturar, avaliar e decidir ideias antes de virarem trabalho | rascunho, ideia | Natureza, Priority, Área | **Ideias**, Caixa de entrada |
| `roadmap` | Horizontes Agora, Próximo, Depois e Algum dia; datas só no que foi comprometido | item de roteiro | Natureza, Horizonte, Início, Due date, Área, Priority | **Horizontes**, Roteiro |
| `areas` | Fatiar os cards pelo segmento que responde por eles | ideia, item de roteiro, entrega | Área | Por área |
| `cycle` | Objetivo, compromisso, revisão, retrospectiva e um portão humano por período | ciclo, ritual | Natureza | Planejamento |
| `triage` | Ver o que entrou e ainda não foi triado, e os bugs | entrega | Priority, Área, Type | Triagem, Bugs |
| `release` | Convergir cards numa data, com checklist, rollback e decisão de ir ou não ir | lançamento | Natureza, Due date, Início, Priority | Lançamentos, Calendário |
| `portfolio` | Vários produtos, cada um com o seu Project: fica para depois | nenhum | nenhum | nenhuma |

Os campos novos são quatro: `Natureza`, `Horizonte`, `Área` e `Início`. Os outros oito que as estruturas usam já vinham do `guilda` ou do quadro Kanban.

Uma estrutura passa a valer quando os campos dela existem no Project, e cada regra ligada a um campo só roda quando o campo está lá. Por isso dá para adotar **uma estrutura de cada vez**. O mínimo para começar são duas views novas (Ideias e Horizontes) e a troca do filtro da view Quadro.

### Os oito modelos do GitHub Projects

Você pediu para usar todos os modelos do GitHub Projects que fizessem sentido para o escopo. Os oito estão mapeados, cada um como estrutura dentro do mesmo Project:

| Modelo do GitHub Projects | Estrutura aqui | O que entra | O que fica de fora e por quê |
|---|---|---|---|
| Team planning | `cycle`, `areas` | Ciclo com objetivo e compromisso; fatia por Área; capacidade como número de cards que você consegue aceitar por ciclo | Campo de iteração e capacidade por pessoa: agentes não são usuários do GitHub, e o `gh project` não cria campo de iteração |
| Feature release | `roadmap`, `release` | Itens de roteiro com datas quando comprometidos; card de lançamento com os cards que precisam convergir | O Status Todo, In Progress, Done e as automações: o contrato usa os nove estados e move por autoridade |
| Kanban | `delivery` | O quadro por Etapa que já existia | O limite de coluna da interface: o GitHub mostra, mas não impõe. Quem conta o trabalho em andamento é a regra K-25 |
| Bug tracker | `triage`, `ideas` | As views Triagem e Bugs; o mesmo padrão de triagem aplicado à caixa de entrada de ideias | Um Project só de bugs: `[bug-N]` é card de entrega no mesmo Project e mantém os gates |
| Iterative development | `cycle` | Um card por período, com revisão, retrospectiva e o próximo compromisso | O campo Sprint e as views por iteração: ficam para um segundo nível, criado na interface |
| Product launch | `release`, `areas` | Checklist de entrada em produção agrupado por Área, data-alvo e decisão de ir ou não ir | Um Project por lançamento: aqui o lançamento é um card `[L-NN]` no Project do produto |
| Roadmap | `roadmap` | Horizontes em quadro e a linha do tempo com Início e Due date | Data em todo item: só o que foi comprometido recebe data |
| Team retrospective | `cycle` | O bloco Retro do card de ciclo e rituais `[PL-NN] Retro: <tema>` | Quadro de colunas para notas soltas: a retrospectiva parte dos fatos do resumo e propõe no máximo três mudanças |

Os nomes e o conteúdo dos oito modelos vêm do que se conhece deles. **Não foram lidos da API nem conferidos na interface**, então a última coluna descreve o que se espera encontrar em cada modelo, não o que foi observado.

---

## 2. Naturezas de card e ciclo de vida

![Naturezas](assets/planejamento/p02-naturezas.svg)

A natureza é decidida pelo **prefixo do título**, sempre. Mudar o título muda a natureza, e um prefixo digitado errado cai em entrega. O campo `Natureza` só espelha o título no quadro, para os filtros das views; a auditoria o corrige.

| Título | Natureza | O que é | Dono do conteúdo | Modelo de card |
|---|---|---|---|---|
| `[I-NNN]` | Ideia | Uma ideia capturada, avaliada e decidida | Product Owner | [`idea-card.md`](../v1/overlay/core/templates/idea-card.md) |
| `[E-NN]`, `[D-N]` | Roteiro | Épico ou fase de descoberta: um contêiner que converge outros cards | Product Owner | [`epic-card.md`](../v1/overlay/core/templates/epic-card.md) |
| `[C-NN]` | Ciclo | Um período de trabalho, com objetivo e compromisso | Principal | [`cycle-card.md`](../v1/overlay/core/templates/cycle-card.md) |
| `[PL-NN]` | Ritual | Uma sessão de planejamento: ideação, revisão do roteiro, triagem, retrospectiva | Principal | [`planning-session.md`](../v1/overlay/core/templates/planning-session.md) |
| `[L-NN]` | Lançamento | Uma versão ou um lançamento com data | `release` | [`release-card.md`](../v1/overlay/core/templates/release-card.md) |
| qualquer outro | Entrega | História, tarefa, bug ou spike, como já era | como já era | [`kanban-card.md`](../v1/overlay/core/templates/kanban-card.md) |

Todos seguem as duas camadas do documento anterior: o resumo de cinco linhas em português e, abaixo dele, a ficha com seções de nomes fixos em inglês, que é o que o auditor lê. **Rascunho não é card:** não tem número, estado nem diário. É a sua caixa de entrada, e a auditoria só conta quantos existem.

Os cards de planejamento usam os mesmos nove estados e as mesmas passagens. O que muda é o significado de cada estado:

| Status | Ideia | Item de roteiro | Ciclo | Ritual | Lançamento |
|---|---|---|---|---|---|
| `open` | capturada; basta o título | no roteiro, com Horizonte | proposto | declarado | proposto |
| `pending` | avaliada, ou estacionada com data de revisão | comprometido por você | objetivo e compromisso aprovados | pauta pronta | escopo e data-alvo definidos; rollback escrito |
| `in-progress` | não usa | um filho em andamento | período atual; no máximo um | rodada em andamento | filhos em entrega |
| `in-review` | não usa | filhos concluídos; resultado em conferência | revisão e retrospectiva sendo escritas | principal consolidando | filhos concluídos; checklist em verificação |
| `blocked` | precisa de uma resposta | impedimento ou decisão | impedimento | impedimento | impedimento |
| `completed` | não usa | resultado conferido; espera você | revisão, retrospectiva e decisões prontas; espera você | saídas e decisões prontas; espera você | checklist pronto; espera o seu sim ou não |
| `accepted` | não usa | você aceitou o resultado | você respondeu todas as linhas | você respondeu todas as linhas | você disse "go" |
| `closed` | promovida, recusada ou duplicata, com a decisão registrada | concluído ou abandonado | decisões aplicadas | saídas gravadas | publicado e conferido, ou abandonado |

`rejected` não vale para nenhum card de planejamento. O principal move esses cards; **só você** leva a `accepted`, e o diário registra a passagem como `humano <nome>`.

O auditor trata as duas famílias de forma diferente. Cards de planejamento recebem só as regras K que valem para qualquer card (Status, título, Etapa, Precisa de você, resumo, bloqueio, aceite e diário) e as regras P. Não recebem Definition of Ready, evidência, gates num SHA nem Definition of Done, que só fazem sentido para o que é construído.

**Mudança de comportamento:** isso vale também para quem já usava o quadro. Cards `[E-NN]` e `[D-N]` deixam de ser cobrados pelas regras de entrega, com ou sem o perfil `project-planning`.

---

## 3. Da ideia à entrega

![Da ideia à entrega](assets/planejamento/p03-ideia-ate-entrega.svg)

1. **Capturar.** Você anota a ideia como rascunho (draft) no Project, em uma linha. Se ditar a ideia na conversa, o principal cria o rascunho. Nenhum agente trabalha sobre um rascunho.
2. **Triar.** Na ação `/ideas`, o principal roda o resumo do planejamento, transforma em issue `[I-NNN]` os rascunhos que você escolher e arquiva esses rascunhos. Em `open`, a ideia custa só o título.
3. **Avaliar.** Um único despacho ao Product Owner avalia o lote: problema, evidências e suposições, base de prioridade (ICE, RICE, WSJF, MoSCoW ou valor contra esforço) e uma recomendação. A ideia vai a `pending`.
4. **Decidir.** Cada ideia avaliada vira uma linha na tabela de decisões do card de ciclo ou de um card de ritual. Você responde: promover, estacionar até uma data ou recusar. O principal só fecha sozinho duplicatas exatas.
5. **Promover.** O principal cria o card novo, `[E-NN]` quando é grande ou `[S-NNN]` quando é pequeno, com `Origin: dono/repo#N`. Depois grava `Promoted to:` na ideia e a fecha.

A ligação entre a ideia e o card novo é uma referência, não uma sub-issue. Daí em diante vale a hierarquia de sempre: épico, história e tarefa, em sub-issues. O auditor lê essa hierarquia da lista `Children` do contêiner, sem depender das sub-issues do GitHub.

### Rodada de ideação

Com um tema (`/ideas <tema>`), a ação muda de modo. O principal combina com você o tema e as restrições. De duas a quatro perspectivas recebem o mesmo briefing em paralelo, e cada uma devolve no máximo sete ideias de uma linha, sem avaliar e sem ver as outras. O principal só junta duplicatas, e você escolhe. As escolhidas viram `[I-NNN]` em `open`; as demais ficam num comentário do card que serviu de âncora.

Isto é ideação de produto, antes de existir um card. Não substitui o brainstorming de design de um item já aprovado.

### Triagem do que entrou

A estrutura `triage` reaproveita o mesmo ritual. A view Triagem mostra os cards de entrega em `open` sem prioridade, e a view Bugs mostra os bugs por prioridade. Um card `[bug-N]` continua sendo card de entrega: a correção é código e mantém os gates.

---

## 4. Roteiro e áreas

![Horizontes](assets/planejamento/p04-horizontes.svg)

O roteiro separa **intenção** de **compromisso**. O campo `Horizonte` diz onde o item está (Agora, Próximo, Depois, Algum dia) sem prometer data. `Início` e `Due date` só entram no que você comprometeu.

Comprometer um item é a passagem de `open` para `pending`, e é decisão sua. Antes dela há uma checagem independente, feita por uma instância diferente da que escreveu o item: o arquiteto confere viabilidade e ordem, e o `product-finance` entra só quando há dinheiro em jogo. Eles conferem; não aprovam. A decisão fica no bloco `Roadmap decision` do card: quem decidiu, quando, em qual card de portão e quem checou.

Cada horizonte tem a sua janela de atenção. Um item parado além dela vira aviso:

| Onde o item está | Janela sem atualização |
|---|---|
| Agora, em `open` ou `pending` | 14 dias |
| Próximo | 45 dias |
| Depois | 90 dias |
| Algum dia | 180 dias |
| Sem Horizonte | 30 dias |
| Em andamento; em conferência | 14 dias; 7 dias |

Dois avisos mantêm o Agora honesto: mais de três itens vivos nessa coluna, e item em andamento fora dela. O item de roteiro é um contêiner: só chega a `completed` com os filhos aceitos e com a conferência do resultado escrita (ou "not measured", com o motivo).

### Áreas

O campo `Área` fatia o quadro pelo segmento que **responde** pelo card: Produto, Design, Marketing, Engenharia, Infra, Segurança, Dados ou Operação. É uma área por card; quem contribui aparece na seção Staffing.

A Área é conteúdo. O auditor imprime uma sugestão a partir da função do campo `Agent`, usando o mapa dos 32 papéis em [`areas.json`](../v1/overlay/integrations/planning/areas.json), mas nunca preenche. Ciclos, rituais e lançamentos não têm Área, porque atravessam várias.

Duas ressalvas. A área Dados não tem papel próprio no catálogo. E a Área só fatia: ela não muda os gates de um card.

---

## 5. O ciclo e o seu portão único

![Ciclo](assets/planejamento/p05-ciclo.svg)

O card de ciclo `[C-NN]` reúne, num lugar só, o que você precisa decidir no período. Ele traz o período (a linha `Period:` define a duração; a sugestão é uma semana), o objetivo, o compromisso, a revisão, a retrospectiva e uma **tabela de decisões pedidas**, cada linha com uma recomendação.

A ação `/cycle` fecha um ciclo e prepara o seguinte:

1. O principal roda a auditoria e o resumo do planejamento. São dois scripts, sem IA.
2. O principal move o card para `in-review`, cola os fatos na revisão e escreve a retrospectiva: fatos, causas e no máximo três mudanças, as menores que ajudariam. Nada é aplicado antes da sua resposta.
3. Um despacho ao Product Owner propõe o próximo objetivo e um compromisso dentro da capacidade.
4. O principal cria o card do próximo ciclo em `open` e move o atual para `completed`.
5. **Você responde em um comentário**, linha por linha.
6. O principal registra `accepted` em seu nome, aplica as decisões, fecha o card e inicia o próximo ciclo.

### Uma resposta para vários cards

Uma resposta escrita no card de portão pode decidir vários cards de planejamento, desde que **nomeie cada linha**. O principal então grava em cada card afetado quem decidiu, a data, o escopo, a decisão e o link para o comentário. Cards de entrega ficam fora disso: o aceite deles continua um a um.

O ciclo é opcional. Sem um ciclo em andamento, um card de ritual `[PL-NN]` faz o mesmo papel de portão.

A capacidade padrão é de 5 cards por ciclo: o número que você consegue aceitar, não o que os agentes conseguem produzir. É uma suposição, ajustável na linha de comando.

### O resumo do planejamento

O resumo é um script que só lê o quadro. Ele mostra o que espera você, as ideias, o roteiro, o ciclo, os lançamentos, as áreas, a triagem e o fluxo do período. Onde o quadro não permite calcular um número, ele escreve "não medido".

![Resumo](assets/planejamento/t03-resumo.svg)

---

## 6. Lançamentos

![Lançamento](assets/planejamento/p06-lancamento.svg)

Um card `[L-NN]` por versão ou lançamento faz vários cards convergirem numa data. É a estrutura que espelha os modelos Feature release e Product launch. O papel `release` escreve o conteúdo, pela ação `/release`, e o principal grava.

| Seção do card | O que traz |
|---|---|
| Release | Versão, data-alvo e tipo: `release` ou `launch` |
| Children | Os cards que precisam convergir |
| Go-live checklist | Uma linha por item, agrupada por Área, com dono e estado (`pending`, `done` ou `n/a`). Assim um lançamento de produto cobre Marketing, Operação, Segurança e as demais |
| Rollback | Como desfazer, quem faz e qual sinal dispara |
| Go decision | Quem decidiu, quando, `go` ou `no-go` |
| Post-release check | O que foi observado depois, com o link da evidência |

O checklist de release e o plano de lançamento que a v1 já tinha continuam sendo artefatos próprios. O card aponta para eles; não os copia.

O auditor cobra a data-alvo e o rollback a partir de `pending`, o checklist completo antes da sua decisão, e a conferência depois de publicar. Como contêiner, o card também só avança com os filhos aceitos.

**`accepted` registra só a sua decisão de ir.** Criar tag, publicar, fazer merge, migrar e implantar continuam exigindo a sua aprovação explícita, ação por ação, como o papel `release` já exigia.

---

## 7. Quem faz o quê

| Papel | Faz | Nunca faz |
|---|---|---|
| **Product Owner** | Avalia ideias, escreve itens de roteiro, propõe prioridade, Área, horizonte e datas, propõe objetivo e compromisso do ciclo. Devolve corpos de card e linhas de decisão | Gravar no quadro, mover Status, decidir |
| **`release`** | Escreve o card de lançamento: filhos, checklist e rollback | Publicar sem aprovação |
| **Arquiteto e `product-finance`** | A checagem independente antes de um compromisso | Aprovar |
| **Scrum Master** | Roda a auditoria e cobra cada responsável. O script corrige o campo `Natureza` | Preencher conteúdo, mesmo quando o script imprime uma sugestão |
| **Principal** | Cria os cards, grava corpos, campos e diário, roda o resumo, escreve revisão e retrospectiva, aplica as suas decisões e propõe a configuração | Escrever conteúdo de produto; filtrar ideias pelo mérito |
| **Você** | Promove ou recusa uma ideia, compromete um item de roteiro, aceita um resultado, diz "go" num lançamento, responde cada linha do portão e autoriza qualquer mudança de configuração | |

Não criei papel novo: o catálogo continua com 32. São três ações novas no Product Owner (`/ideas`, `/roadmap` e `/cycle`), e as ações `/release` e `/board` passaram a conhecer os cards de planejamento.

### Despacho continua exigindo card

O hook que nega despachar um agente sem card não mudou. O que a camada define é qual card citar quando o trabalho ainda não tem um:

1. O card sobre o qual o trabalho é feito.
2. Se não houver, o card do ciclo em andamento.
3. Se não houver, um card de ritual `[PL-NN]`, que o principal cria antes.

Um rascunho nunca serve de âncora.

---

## 8. O que o auditor confere

![Regras](assets/planejamento/p07-regras.svg)

As regras P rodam no mesmo auditor do quadro, pelo mesmo comando. São 29, somadas às 25 regras K do documento anterior.

| Regra | Confere | Cobra de |
|---|---|---|
| P-01 | O Status é um dos que a natureza usa | Quem moveu |
| P-02 | O campo Natureza bate com o prefixo do título (mecânico) | Scrum Master |
| P-03 | Rascunhos demais (mais de 20) ou antigos (mais de 14 dias) | Product Owner |
| P-04 | Card de planejamento parado além da janela da natureza | Dono do conteúdo |
| P-05 | Card que não pôde ser conferido: filho ou compromisso fora do quadro lido | Scrum Master |
| P-10, P-11 | Ideia avaliada traz problema, base de prioridade e recomendação; ideia fechada traz a decisão registrada | Product Owner; Principal |
| P-20, P-21 | Item comprometido traz resultado, métrica e escopo; a decisão de compromisso está registrada, com a checagem independente | Product Owner; Principal |
| P-22, P-23 | Horizonte presente e coerente com o estado; no máximo três itens vivos em Agora | Product Owner |
| P-24 | Início antes de Due date; data vencida | Product Owner ou `release` |
| P-25 a P-28 | Contêiner lista os filhos; só conclui com os filhos aceitos e o resultado conferido; aviso quando todos os filhos terminaram | Product Owner ou `release`; Principal |
| P-30 a P-34 | Um ciclo em andamento por vez; período, objetivo e compromisso; capacidade; revisão e retrospectiva; período vencido | Product Owner; Principal |
| P-40 | Ritual com tipo válido, objetivo, insumos e participantes | Principal |
| P-41, P-42 | Toda decisão pedida tem recomendação; depois, tem a sua resposta | Principal |
| P-50, P-51 | Área vazia (o script só sugere); card de entrega aberto há mais de 7 dias sem prioridade | Product Owner |
| P-60 a P-62 | Lançamento com data-alvo e rollback; checklist completo; decisão de ir registrada e conferência depois de publicar | `release`; Principal |

Erros impedem a passagem; avisos são listados. Um card em `completed` espera você: aparece no resumo e não é cobrado de nenhum agente.

O mecânico ganhou um quarto campo. Além de Etapa, Precisa de você e Gates, o script corrige `Natureza`. Horizonte, Área, datas, decisões e recomendações são conteúdo e continuam sendo cobrados do responsável.

O quadro de exemplo tem 16 cards e 2 rascunhos fictícios, com erros plantados:

![Auditoria](assets/planejamento/t01-auditoria.svg)

A tabela completa, com a gravidade de cada regra e as janelas de cada natureza, está em [`v1/overlay/integrations/planning/README.md`](../v1/overlay/integrations/planning/README.md).

---

## 9. Como usar

```sh
# Instalar a v1 já traz o perfil project-planning
python3 v1/scripts/guilda_v1.py montar
python3 v1/scripts/guilda_v1.py instalar /caminho/do/projeto

# Ver a proposta de configuração (não altera nada)
python .engineering/integrations/planning/setup_planning.py --owner <dono> --projeto <número>

# Depois da sua autorização, criar os campos que faltam
python .engineering/integrations/planning/setup_planning.py --owner <dono> --projeto <número> --aplicar

# Auditar: é o mesmo comando do quadro Kanban
python .engineering/integrations/kanban/audit_board.py --owner <dono> --projeto <número>

# Resumo do planejamento
python .engineering/integrations/planning/plan_digest.py --owner <dono> --projeto <número>
```

Dentro do Claude Code, as ações são `/ideas`, `/roadmap`, `/cycle`, `/release` e `/board`.

### A proposta de configuração

Mudar a configuração do Project é decisão sua. Por isso o script de configuração, por padrão, **só imprime uma proposta**. Para cada campo ele diz `ok`, `criar` (campo de planejamento que falta), `divergente` (opções faltando ou sobrando) ou `falta` (campo do `guilda` ou do quadro Kanban que não existe).

![Proposta](assets/planejamento/t02-proposta.svg)

Com `--aplicar`, ele cria apenas os quatro campos de planejamento que faltarem. Nunca apaga, renomeia ou edita opções, e nunca cria views.

### As views, feitas à mão

O `gh project` não tem comando de view. A proposta lista as onze, com o filtro de cada uma, e você as cria na interface. Três são obrigatórias.

| View | Estrutura | Formato | Filtro | Ainda não conferido no GitHub |
|---|---|---|---|---|
| **Quadro** (editar a que existe) | `delivery` | quadro por Etapa | exclui as cinco naturezas de planejamento | várias negações no mesmo filtro; valor com acento |
| **Ideias** | `ideas` | tabela agrupada por Status | `natureza:Ideia` | |
| Caixa de entrada | `ideas` | tabela | `is:draft` | o qualificador `is:draft` |
| **Horizontes** | `roadmap` | quadro por Horizonte | `natureza:Roteiro` | |
| Roteiro | `roadmap` | linha do tempo | `natureza:Roteiro` | a escolha de Início e Due date como datas |
| Por área | `areas` | tabela agrupada por Área | exclui ciclos, rituais e lançamentos | várias negações; valor com acento |
| Planejamento | `cycle` | tabela agrupada por Status | `natureza:Ciclo,Ritual` | a vírgula como "ou" |
| Triagem | `triage` | tabela | `status:open no:priority`, mais a exclusão do Quadro | o qualificador `no:`; várias negações; valor com acento |
| Bugs | `triage` | quadro por Priority | `type:bug`, mais a exclusão do Quadro | o filtro pelo campo Type quando a conta também tem tipos de issue; várias negações; valor com acento |
| Lançamentos | `release` | tabela ordenada por Due date | `natureza:Lançamento` | valor com acento |
| Calendário | `release` | linha do tempo | `natureza:Lançamento` | a escolha das datas; valor com acento |

Só as formas `campo:valor` e `-campo:valor` aparecem na ajuda do `gh`. Tudo o que está na última coluna precisa ser conferido num Project de teste. O filtro do Quadro usa exclusão de propósito: assim os cards com `Natureza` ainda vazia continuam visíveis. As views Precisa de mim e Operação não mudam.

### Para experimentar sem um Project

```sh
python3 v1/overlay/integrations/kanban/audit_board.py \
  --arquivo v1/overlay/integrations/planning/example-planning.json --agora 2026-11-16T00:00:00Z

python3 v1/overlay/integrations/planning/plan_digest.py \
  --arquivo v1/overlay/integrations/planning/example-planning.json --agora 2026-11-16T00:00:00Z

python3 v1/overlay/integrations/planning/setup_planning.py --listar
```

A data fixa em `--agora` reproduz as saídas deste documento, porque várias regras dependem de quanto tempo passou.

---

## 10. Padrões aplicados, que você pode reverter

Uma decisão já veio de você: usar todos os modelos do GitHub Projects que fizessem sentido. Os pontos abaixo, não. **Você ainda não decidiu nenhum deles.** Para a camada funcionar, apliquei em cada um a opção que recomendo, e todos podem ser revertidos.

| # | Decisão | Padrão aplicado | Como reverter |
|---|---|---|---|
| 1 | Onde nasce uma ideia | Rascunho é só a sua caixa de entrada; a ideia vira issue na triagem | Tirar os rascunhos do contrato e da ação `/ideas`; a regra P-03 fica sem efeito |
| 2 | Épicos e fases `[D-N]` como contêineres | Ficam fora das regras de entrega | Mudar uma linha no auditor; eles voltam a ser cobrados como entrega |
| 3 | Ciclo | Opcional; duração pela linha `Period:`; capacidade de 5 cards | Não criar cards `[C-NN]` e usar rituais `[PL-NN]`; mudar `--capacidade` |
| 4 | Áreas | Oito opções, uma por card | Editar `blueprints.json` e `areas.json` antes de criar o campo. Depois de criado, trocar opções pode limpar valores |
| 5 | Uma resposta para vários cards | Vale para cards de planejamento, nomeando cada linha; entrega continua um a um | Estender a regra aos cards de entrega, ou proibir para todos |
| 6 | Tabela de passagens | Uma só; ciclos e rituais passam por `pending` e `in-review` | Criar atalhos por natureza nas regras |
| 7 | Conjunto padrão de perfis | `project-planning` entra por padrão | Tirar o perfil da lista. A natureza pelo título continua valendo |
| 8 | Teste no GitHub real | Não foi feito: depende da sua autorização | Autorizar um Project descartável |
| 9 | Papel novo | Nenhum. Um analista de produto para a área Dados fica para depois | Criar o papel, com entrada no catálogo e na tabela de resolução |
| 10 | Views | Lista manual impressa pelo script | Depois do teste real, criar as views por API |
| 11 | Tipos nativos de issue no lugar do prefixo | Não por ora | Rever depois do teste real |
| 12 | Lançamentos | Card `[L-NN]` no mesmo Project; `accepted` registra só o "go" | Não usar a estrutura `release`: sem cards `[L-NN]`, as regras P-60 a P-62 não disparam |
| 13 | Forma de usar os modelos do GitHub | Os oito viram estruturas no mesmo Project; nenhum Project é criado a partir de um modelo | Criar um Project por modelo, o que quebra a regra de um Project por produto |
| 14 | Bloqueio técnico na criação de campos | Nenhum: só o contrato exige a sua autorização antes do `--aplicar` | Incluir `gh project field-create` na lista de comandos em que o hook pede confirmação |

Estão registrados como P1 a P14 em [`v1/docs/decisoes.md`](../v1/docs/decisoes.md), e a decisão de cada um continua na lista em aberto do mesmo arquivo.

---

## Limites

- **Nada foi testado contra o GitHub real.** Isso inclui ler rascunhos, datas e campos de seleção pelo `gh`, criar campos, o `--aplicar`, os nomes com acento e todo filtro além de `campo:valor` e `-campo:valor`. O modo por arquivo tem testes.
- **As views são manuais.** Uma estrutura só existe de fato quando você cria as views dela, e o script não lê as views que já existem.
- **A auditoria confere estrutura e coerência, não verdade.** O GitHub também não impede ninguém de mover um card.
- **A natureza segue o título.** Entre duas auditorias, o campo `Natureza` pode divergir do prefixo.
- **A hierarquia é lida da lista `Children`,** não das sub-issues nativas. Uma lista que discorda do GitHub não é detectada.
- **No modo ao vivo, a idade do rascunho é desconhecida,** então a regra P-03 só conta a quantidade. Os comentários de cards em `closed` também não são lidos, e as passagens deles não são auditadas; o relatório diz quantos são.
- **O próximo ID livre não enxerga cards arquivados.** Confira antes de criar a issue.
- **As horas esperando você incluem todo o tempo em `blocked`,** mesmo quando o bloqueio não dependia de você. O diário não distingue os dois casos.
- **Cards de entrega que não são código ainda não concluem de forma honesta.** Marketing, design e dados esbarram na regra K-16, que exige revisão, segurança e QA no mesmo SHA. A Área só fatia.
- **Sub-issues de tarefa escritas com o modelo de issue do `guilda`** ainda falham nas regras K-06 e K-08 a K-10 (resumo, Definition of Ready, critérios e escopo).
- **Uma sincronização nova do GitHub pode mover cards sozinha.** A prévia de status de issue pode casar o Status pelo nome da opção. Não foi conferido.
- **A criação de campos depende só do contrato.** O hook de proteção não pede confirmação para `gh project field-create`.
- **Ciclos e rituais passam por `pending` e `in-review` como qualquer card,** o que é escrituração a mais para o principal.
- **Os nomes `/ideas`, `/roadmap` e `/cycle`** não foram conferidos contra comandos embutidos do Claude Code.
- **Custo de contexto.** O contrato novo tem cerca de 6 KB e é instalado em todo projeto da v1; a instrução do perfil tem cerca de 1,7 KB. Um agente que segue a regra do `guilda` de ler os contratos e os perfis selecionados lê os dois a cada despacho. As três ações novas somam cerca de 400 caracteres de descrição em toda sessão. Nenhum agente novo é carregado.
- **A capacidade de 5 cards e todas as janelas são suposições.** Os textos das ações não foram avaliados em trabalho real, e a camada ainda não foi usada numa sessão real de trabalho.

Detalhes do contrato em [`project-planning.md`](../v1/overlay/core/workflow/project-planning.md) e das regras, receitas e formatos em [`v1/overlay/integrations/planning/README.md`](../v1/overlay/integrations/planning/README.md).

Voltar ao [início](../README.md).
