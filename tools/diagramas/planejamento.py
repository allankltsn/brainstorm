"""Diagramas e imagens de terminal do documento de planejamento de projetos."""
from lib import D, terminal

F = "planejamento"


def p01():
    d = D(F, "p01-estruturas", "Várias estruturas, um só Project",
          "Cada estrutura são campos e views a mais no quadro do produto; na última linha de cada caixa, os modelos do GitHub Projects que ela espelha",
          4, 4, cw=250, ch=100, gx=32, gy=42,
          note="As estruturas estão descritas como dados em blueprints.json. Nada disso foi testado contra o GitHub real, e as views são criadas à mão na interface.")
    d.node("pj", 0, 0, "Um GitHub Project por produto", "os nove valores de Status e a tabela de autoridade não mudam", "guilda", cs=4)
    d.group(0, 1, 4, 2, "Estruturas (blueprints.json)", "novo")
    estruturas = [
        ("delivery", "Entrega (delivery)", "o quadro Kanban que já existia, agora sem os cards de planejamento. Espelha: Kanban", "novo"),
        ("ideas", "Ideias (ideas)", "capturar, avaliar e decidir antes de virar trabalho. Espelha: Bug tracker", "novo"),
        ("roadmap", "Roteiro (roadmap)", "horizontes Agora, Próximo, Depois e Algum dia. Espelha: Roadmap, Feature release", "novo"),
        ("areas", "Áreas (areas)", "fatia pelo segmento que responde pelo card. Espelha: Product launch, Team planning", "novo"),
        ("cycle", "Ciclo (cycle)", "objetivo, compromisso, revisão e um portão por período. Espelha: Iterative development, Team planning, Team retrospective", "novo"),
        ("triage", "Triagem (triage)", "o que entrou e ainda não tem prioridade, e os bugs. Espelha: Bug tracker", "novo"),
        ("release", "Lançamento (release)", "cards que convergem numa data, com decisão de ir ou não ir. Espelha: Feature release, Product launch", "novo"),
        ("portfolio", "Portfólio (portfolio)", "vários produtos: fica para depois; não espelha nenhum modelo", "gap"),
    ]
    for i, (nid, a, b, kind) in enumerate(estruturas):
        d.node(nid, i % 4, 1 + i // 4, a, b, kind)
    d.node("campos", 0, 3, "Quatro campos novos", "Natureza (derivado do título), Horizonte, Área e Início", "data", cs=2)
    d.node("views", 2, 3, "Views feitas à mão, por você", "3 obrigatórias (Quadro, que só muda de filtro, Ideias e Horizontes) e 8 opcionais", "human", cs=2)
    return d.save()


def p02():
    d = D(F, "p02-naturezas", "A natureza do card vem do título",
          "O prefixo decide quais estados o card usa, quem responde pelo conteúdo e quais regras o auditor aplica",
          4, 7, cw=255, ch=64, gx=24, gy=14,
          note="Regras K neutras: K-01 a K-04, K-06, K-07, K-15 e K-20 a K-23. Todo card de planejamento recebe também P-01, P-02, P-04 e P-05. Um prefixo digitado errado cai em entrega.")
    linhas = [
        ("Título", "", "Natureza e estados", "", "Dono do conteúdo", "", "Regras", ""),
        ("[I-NNN]", "ideia", "Ideia", "open, pending, blocked, closed", "Product Owner", "", "K neutras, P-10, P-11", "P-50 depois de open"),
        ("[E-NN] e [D-N]", "épico e fase de descoberta", "Roteiro", "todos, menos rejected", "Product Owner", "", "K neutras, P-20 a P-28", "P-50"),
        ("[C-NN]", "ciclo", "Ciclo", "todos, menos rejected", "Principal", "objetivo e compromisso vêm do Product Owner", "K neutras, P-30 a P-34", "P-41, P-42"),
        ("[PL-NN]", "ritual de planejamento", "Ritual", "todos, menos rejected", "Principal", "", "K neutras, P-40 a P-42", ""),
        ("[L-NN]", "versão ou lançamento", "Lançamento", "todos, menos rejected", "release", "", "K neutras, P-60 a P-62", "P-24 a P-26, P-28"),
        ("qualquer outro", "[S-NNN], [task-N-papel], [bug-N], [spike-N]", "Entrega", "os nove estados", "como já era", "", "K-01 a K-25", "P-02, P-50, P-51"),
    ]
    for i, (a, a2, b, b2, c, c2, e, e2) in enumerate(linhas):
        d.node(f"a{i}", 0, i, a, a2, "data")
        d.node(f"b{i}", 1, i, b, b2, "novo" if 0 < i < 6 else "data")
        d.node(f"c{i}", 2, i, c, c2, {0: "data", 5: "novo", 6: "data"}.get(i, "guilda"))
        d.node(f"e{i}", 3, i, e, e2, "sec" if i else "data")
    return d.save()


def p03():
    d = D(F, "p03-ideia-ate-entrega", "Da ideia à entrega",
          "O rascunho é a sua caixa de entrada; a ideia só vira trabalho depois da sua decisão",
          5, 2, cw=190, ch=112, gx=44, gy=46,
          note="O vínculo entre a ideia e o card novo é uma referência (Origin e Promoted to), não uma sub-issue. A hierarquia épico, história e tarefa continua em sub-issues; o auditor lê a lista Children do card.")
    d.node("r", 0, 0, "Rascunho", "sua anotação solta no Project; não é card e nunca ancora um despacho", "human")
    d.node("t", 1, 0, "Triagem", "o principal cria a issue [I-NNN] e arquiva o rascunho", "guilda")
    d.node("i", 2, 0, "Ideia avaliada", "o Product Owner escreve problema, base de prioridade e recomendação; pending", "novo")
    d.node("g", 3, 0, "Portão", "uma linha na tabela de decisões do card de ciclo ou de ritual", "data")
    d.node("v", 4, 0, "Você decide", "promover, estacionar ou recusar", "human")
    d.node("p", 4, 1, "Promovida", "o principal cria o card novo com Origin e fecha a ideia", "guilda")
    d.node("e", 3, 1, "[E-NN] ou [S-NNN]", "item de roteiro quando é grande; história quando é pequena", "novo")
    d.node("h", 2, 1, "Histórias e tarefas", "cards de entrega, com os gates de sempre", "data")
    d.node("o", 0, 1, "Outras saídas", "estacionada: pending com a data de Revisit on. Recusada ou duplicata: closed com o motivo", "data", cs=2)
    for x, y in zip("rtig", "tigv"):
        d.edge(x, y)
    d.edge("v", "p", route="col")
    d.edge("p", "e")
    d.edge("e", "h")
    return d.save()


def p04():
    d = D(F, "p04-horizontes", "A view Horizontes e a fatia por Área",
          "Ilustração: itens fictícios, não dados reais. A coluna é o campo Horizonte; a etiqueta no canto é o campo Área",
          4, 4, cw=250, ch=72, gx=28, gy=20,
          note="Parado além da janela da coluna vira aviso (P-04). Mais de três itens vivos em Agora vira aviso (P-23). Item em andamento fora de Agora vira aviso (P-22). Data só no que foi comprometido.")
    colunas = [("Agora", "janela de 14 dias"), ("Próximo", "janela de 45 dias"),
               ("Depois", "janela de 90 dias"), ("Algum dia", "janela de 180 dias")]
    for i, (a, b) in enumerate(colunas):
        d.node(f"h{i}", i, 0, a, b, "human")
    itens = [
        (0, 1, "[E-01] Lembretes que trazem o aluno de volta", "in-progress; até 2026-12-18", "Produto"),
        (0, 2, "[E-02] Pagamento recorrente", "pending; até 2026-11-30", "Produto"),
        (0, 3, "[D-1] Requisitos do pagamento", "pending; até 2026-11-10", "Produto"),
        (1, 1, "[E-04] Plano família", "open; sem data", "Produto"),
        (1, 2, "[E-05] Página de indicação", "open; sem data", "Marketing"),
        (2, 1, "[E-06] Ranking entre amigos", "open; sem data", "Produto"),
        (2, 2, "[E-07] Painel de métricas", "open; sem data", "Dados"),
        (3, 1, "[E-08] Integração com relógio", "open; sem data", "Engenharia"),
    ]
    for n, (col, row, a, b, area) in enumerate(itens):
        d.node(f"i{n}", col, row, a, b, "data", badge=area)
    return d.save()


def p05():
    d = D(F, "p05-ciclo", "O ciclo e o seu portão único",
          "Um card por período reúne os fatos, as propostas e as decisões; você responde tudo em um comentário",
          5, 2, cw=190, ch=112, gx=44, gy=46,
          note="Custo típico: duas execuções de script e um despacho de agente. A capacidade padrão é de 5 cards que você consegue aceitar por ciclo (suposição). Cards de entrega continuam com aceite um a um.")
    d.node("a", 0, 0, "Auditoria e resumo", "audit_board.py e plan_digest.py juntam os fatos do período, sem IA", "novo", badge="script")
    d.node("b", 1, 0, "Revisão e retrospectiva", "o principal cola os fatos e propõe no máximo três mudanças", "guilda", badge="principal")
    d.node("c", 2, 0, "Próximo objetivo e compromisso", "um despacho ao Product Owner, dentro da capacidade", "guilda", badge="modelo")
    d.node("e", 3, 0, "Card do ciclo em completed", "tabela de decisões pedidas, cada linha com recomendação", "data")
    d.node("v", 4, 0, "Você responde", "um comentário que nomeia cada linha da tabela", "human", badge="você")
    d.node("r", 4, 1, "Registro", "o principal grava accepted em seu nome e copia cada resposta para o card afetado", "guilda", badge="principal")
    d.node("x", 3, 1, "Decisões aplicadas", "ideias promovidas ou recusadas, horizontes e datas gravados", "ok")
    d.node("n", 2, 1, "Próximo ciclo começa", "o card seguinte vai a pending e a in-progress; o anterior fecha", "ok")
    d.node("s", 0, 1, "Sem ciclo em andamento", "um card de ritual [PL-NN] faz o mesmo papel: portão e âncora do despacho", "data", cs=2)
    for x, y in zip("abce", "bcev"):
        d.edge(x, y)
    d.edge("v", "r", route="col")
    d.edge("r", "x")
    d.edge("x", "n")
    return d.save()


def p06():
    d = D(F, "p06-lancamento", "O card de lançamento",
          "Um card [L-NN] por versão ou lançamento: os cards que convergem, o checklist por Área, o rollback e a sua decisão",
          6, 3, cw=160, ch=108, gx=36, gy=44,
          note="Antes de pending o card está em open (proposto). Nunca passa por rejected. Abandonar fecha o card com a etiqueta abandonado e o motivo.")
    estados = [("s1", "pending", "escopo e data-alvo definidos; rollback escrito"),
               ("s2", "in-progress", "filhos em entrega; checklist em preparo"),
               ("s3", "in-review", "filhos aceitos ou fechados; checklist em verificação"),
               ("s4", "completed", "checklist todo em done ou n/a; espera você"),
               ("s5", "accepted", "você disse go"),
               ("s6", "closed", "publicado e conferido, ou abandonado")]
    for i, (nid, a, b) in enumerate(estados):
        d.node(nid, i, 0, a, b, "human" if nid == "s5" else "guilda")
    for x, y in zip(estados, estados[1:]):
        d.edge(x[0], y[0])
    d.node("ch", 0, 1, "Children", "os cards que precisam convergir na data", "data", cs=2)
    d.node("ck", 2, 1, "Go-live checklist", "uma linha por item, agrupada por Área, com dono e estado: pending, done ou n/a", "data", cs=2)
    d.node("rb", 4, 1, "Rollback", "como desfazer, quem faz e qual sinal dispara", "data")
    d.node("go", 5, 1, "Go decision", "quem decidiu, quando, go ou no-go", "human")
    d.node("lim", 0, 2, "accepted registra só a sua decisão de ir",
           "criar tag, publicar, fazer merge, migrar e implantar continuam exigindo a sua aprovação explícita, ação por ação", "sec", cs=6)
    return d.save()


def p07():
    d = D(F, "p07-regras", "O que as regras P conferem",
          "29 regras fixas, sem IA, no mesmo auditor do quadro; erros impedem a passagem, avisos são listados",
          3, 8, cw=330, ch=64, gx=28, gy=16,
          note="Card em completed espera você: aparece no resumo do planejamento e não é cobrado de nenhum agente.")
    linhas = [
        ("Todo card de planejamento", "cobra de quem moveu, do Scrum Master ou do dono do conteúdo",
         "Status permitido para a natureza, campo Natureza, card parado, card não auditado", "P-01, P-02, P-04, P-05"),
        ("Rascunhos", "cobra do Product Owner",
         "caixa de entrada cheia ou com rascunho antigo", "P-03"),
        ("Ideia", "cobra do Product Owner e do principal",
         "avaliação completa antes da decisão; decisão registrada ao fechar", "P-10, P-11"),
        ("Item de roteiro", "cobra do Product Owner e do principal",
         "resultado, métrica e escopo; decisão de compromisso; horizonte, datas e filhos", "P-20 a P-28"),
        ("Ciclo", "cobra do Product Owner e do principal",
         "um só em andamento; período, objetivo e compromisso; revisão e retrospectiva", "P-30 a P-34"),
        ("Ritual e decisões pedidas", "cobra do principal",
         "pauta e participantes; recomendação e resposta humana em cada linha", "P-40 a P-42"),
        ("Área e triagem", "cobra do Product Owner",
         "Área vazia (o script só sugere); card de entrega aberto sem prioridade", "P-50, P-51"),
        ("Lançamento", "cobra do papel release e do principal",
         "data-alvo e rollback; checklist completo; decisão de ir e conferência depois", "P-60 a P-62"),
    ]
    for i, (a, a2, b, c) in enumerate(linhas):
        d.node(f"a{i}", 0, i, a, a2, "novo")
        d.node(f"b{i}", 1, i, b, "", "data")
        d.node(f"c{i}", 2, i, c, "", "sec")
    return d.save()


# Imagens de terminal: trechos transcritos da saída real dos comandos sobre o quadro de exemplo.
# Linha longa é quebrada com recuo; o texto é o da saída. O caminho do arquivo de campos virou "campos.json".
def t01():
    return terminal(F, "t01-auditoria", "Auditoria do quadro de exemplo com planejamento (cards fictícios; trecho da saída real)", [
        ("$ python audit_board.py --arquivo ../planning/example-planning.json --agora 2026-11-16T00:00:00Z", "cmd"),
        ("Quadro auditado: 16 cards, 9 erro(s), 8 aviso(s), 1 correção(ões) mecânica(s) possível(is).", None),
        ("Planejamento: 5 ideia(s), 4 item(ns) de roteiro, 2 ciclo(s), 1 ritual(is), 2 lançamento(s);", None),
        ("    2 rascunho(s) na caixa de entrada (não são cards).", None),
        ("", None),
        ("Cobrar de: backend · be-2", "ask"),
        ("  [erro] P-01 exemplo/hub#35 [I-005] Integração com relógio", "err"),
        ("          Status 'in-progress' não vale para ideia: use open, pending, blocked, closed", None),
        ("", None),
        ("Cobrar de: principal", "ask"),
        ("  [erro] P-26 exemplo/hub#43 [E-02] Pagamento recorrente", "err"),
        ("          completed com filho(s) ainda não aceito(s): exemplo/hub#46", None),
        ("  [erro] P-41 exemplo/hub#51 [C-06] Ciclo de 02 a 08 de novembro", "err"),
        ("          1 de 1 decisão(ões) pedida(s) sem recomendação", None),
        ("", None),
        ("Cobrar de: product-owner", "ask"),
        ("  [erro] P-10 exemplo/hub#34 [I-004] Modo offline", "err"),
        ("          ideia avaliada sem: Priority basis, Recommendation", None),
        ("  [aviso] P-50 exemplo/hub#42 [S-042] Lembrete por mensagem", "dim"),
        ("          campo Área vazio (sugestão pela função backend: Engenharia; é conteúdo,", None),
        ("              o script não preenche)", None),
        ("  [aviso] P-03 rascunhos", "dim"),
        ("          2 rascunho(s) na caixa de entrada (limite 20), 1 com mais de 14 dias: faça a triagem", None),
        ("", None),
        ("Cobrar de: release", "ask"),
        ("  [erro] P-61 exemplo/hub#61 [L-02] Versão 1.3 com lembrete por push", "err"),
        ("          1 de 3 linha(s) do Go-live checklist sem Owner ou com State diferente de done e n/a", None),
        ("", None),
        ("Cobrar de: scrum-master", "ask"),
        ("  [aviso] P-02 exemplo/hub#33 [I-003] Ranking entre amigos", "dim"),
        ("          campo Natureza é 'vazio', deveria ser 'Ideia' (correção mecânica)", None),
        ("  ... (trecho; o relatório completo lista as 17 pendências)", "dim"),
    ])


def t02():
    return terminal(F, "t02-proposta", "Proposta de configuração: falta o campo Horizonte (lista de campos fictícia; trecho da saída real)", [
        ("$ python setup_planning.py --campos campos.json", "cmd"),
        ("Proposta de configuração do planejamento (nada foi alterado)", None),
        ("Campos lidos de: arquivo campos.json", None),
        ("Estruturas: delivery, ideas, roadmap, areas, cycle, triage, release", None),
        ("", None),
        ("Campos: 11 ok, 1 a criar, 0 divergente(s), 0 em falta", None),
        ("  ok: Status", "ok"),
        ("  ...", "dim"),
        ("  ok: Natureza", "ok"),
        ("  criar: Horizonte (SINGLE_SELECT: Agora, Próximo, Depois, Algum dia), para roadmap", "ask"),
        ("  ok: Área", "ok"),
        ("  ok: Início", "ok"),
        ("", None),
        ("Views, criadas à mão na interface (o gh project não tem comando de view, e este script", None),
        ("    não lê as views que já existem):", None),
        ("  ...", "dim"),
        ("  - Ideias (ideas, obrigatória): tabela; filtro `natureza:Ideia`; agrupar por Status;", None),
        ("      ordenar por Priority; campos visíveis: Status, Priority, Área", None),
        ("  - Caixa de entrada (ideas, opcional): tabela; filtro `is:draft`", None),
        ("      não conferido no GitHub: qualificador is:draft", "dim"),
        ("  - Horizontes (roadmap, obrigatória): quadro; filtro `natureza:Roteiro`; colunas por Horizonte;", None),
        ("      ordenar por Priority; campos visíveis: Status, Área, Due date", None),
        ("  ...", "dim"),
        ("", None),
        ("Proposta de configuração: só aplique depois da autorização (workflow/github-projects.md).", "ask"),
        ("Nada aqui foi testado contra o GitHub real: confira o resultado no primeiro uso.", "ask"),
        ("  ... (trecho; a saída completa lista os 12 campos, as 11 views e os passos manuais)", "dim"),
    ])


def t03():
    return terminal(F, "t03-resumo", "Resumo do planejamento sobre o quadro de exemplo (cards fictícios; trecho da saída real)", [
        ("$ python plan_digest.py --arquivo example-planning.json --agora 2026-11-16T00:00:00Z", "cmd"),
        ("# Resumo do planejamento em 2026-11-16", None),
        ("", None),
        ("16 cards: 5 ideia(s), 4 item(ns) de roteiro, 2 ciclo(s), 1 ritual(is), 2 lançamento(s) e 2 de entrega;", None),
        ("    2 rascunho(s) na caixa de entrada.", None),
        ("", None),
        ("## Precisa de você", "ask"),
        ("3 card(s) esperando você (completed ou blocked), do mais antigo para o mais novo:", None),
        ("- exemplo/hub#51 [C-06] Ciclo de 02 a 08 de novembro: completed desde 2026-11-10 (há 5 dia(s));", None),
        ("    pede: responder as decisões da tabela em um comentário; 1 decisão(ões) sem a sua resposta", None),
        ("- exemplo/hub#43 [E-02] Pagamento recorrente: completed desde 2026-11-13 (há 2 dia(s));", None),
        ("    pede: aceitar o resultado", None),
        ("- exemplo/hub#61 [L-02] Versão 1.3 com lembrete por push: completed desde 2026-11-15", None),
        ("    (há menos de 1 dia); pede: decidir se a versão sai (go ou no-go)", None),
        ("  ...", "dim"),
        ("", None),
        ("## Ciclo", "ask"),
        ("- Atual: exemplo/hub#50 [C-07] Ciclo de 09 a 15 de novembro (in-progress)", None),
        ("- Período: 2026-11-09 a 2026-11-15, terminou há 1 dia(s)", None),
        ("- Objetivo: As duas histórias de lembrete aceitas.", None),
        ("- Compromisso: 1 de 2 card(s) aceito(s)", None),
        ("  - exemplo/hub#41 [S-041] Lembrete por push: accepted", None),
        ("  - exemplo/hub#42 [S-042] Lembrete por mensagem: in-progress", None),
        ("  ...", "dim"),
        ("", None),
        ("## Fluxo", "ask"),
        ("Período: 2026-11-09 a 2026-11-15 (Period do ciclo exemplo/hub#50).", None),
        ("- Aceitos (-> accepted): 1 (exemplo/hub#41)", None),
        ("- Rodadas de retrabalho (-> rejected): 0", None),
        ("  ... (trecho; o resumo completo tem oito seções)", "dim"),
    ])


ALL = [p01, p02, p03, p04, p05, p06, p07, t01, t02, t03]
