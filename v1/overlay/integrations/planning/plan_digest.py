#!/usr/bin/env python3
"""Resumo do planejamento (workflow/project-planning.md): o que o quadro diz hoje. Só lê, sem IA.

    python plan_digest.py --arquivo quadro.json                     # a partir de um export (formato em ../kanban/README.md)
    python plan_digest.py --owner DONO --projeto N                  # lê o quadro com o gh (precisa de gh autenticado)
    python plan_digest.py ... --secao precisa --secao roteiro       # só algumas seções
    python plan_digest.py ... --desde 2026-11-09 --ate 2026-11-15   # período da seção Fluxo
    python plan_digest.py ... --proximo-id I                        # só o próximo id livre, ex.: I-006 (I, E, D, C, PL, L, S)
    python plan_digest.py ... --json                                # saída para máquinas

Seções (--secao): precisa, ideias, roteiro, ciclo, lancamentos, areas, triagem, fluxo. O período da seção Fluxo é o de
--desde/--ate; sem eles, o Period do ciclo em andamento (ou em revisão); sem ciclo, os últimos 7 dias. Tudo sai do que
está escrito no quadro: campos, corpo dos cards e linhas LOG STATUS. Número que o quadro não permite calcular sai como
"não medido". O próximo id só vê os itens que o quadro devolve: item arquivado não entra na conta.

Usa os leitores de ../kanban/audit_board.py e de planning_rules.py, carregados pelo caminho.
Código de saída: 0 ok, 2 em falha de leitura ou de uso. Só biblioteca padrão.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

AQUI = Path(__file__).resolve().parent
SECOES = ("precisa", "ideias", "roteiro", "ciclo", "lancamentos", "areas", "triagem", "fluxo")
HORIZONTES = (("agora", "Agora"), ("proximo", "Próximo"), ("depois", "Depois"), ("algumdia", "Algum dia"))
RECOMENDACOES = (("promote as epic", "promover a épico"), ("promote as story", "promover a história"),
                 ("park", "estacionar"), ("decline", "recusar"))
SEM_RECOMENDACAO = "sem recomendação"
LARGURA = {"I": 3, "S": 3, "E": 2, "C": 2, "PL": 2, "L": 2, "D": 1}   # prefixo do id e número mínimo de dígitos
NAO_MEDIDO = "não medido"
k = pr = None   # audit_board.py e planning_rules.py, carregados por modulos()


def carregar(nome: str, caminho: Path):
    """Carrega um módulo pelo caminho, sem deixar __pycache__ ao lado dele."""
    import importlib.util
    antes = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(nome, caminho)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.dont_write_bytecode = antes


def modulos():
    global k, pr
    if k is None:
        k = carregar("audit_board", AQUI.parent / "kanban" / "audit_board.py")
        pr = carregar("planning_rules", AQUI / "planning_rules.py")


# ---------- leitura ----------
def momento(s):
    """Data e hora de um texto ISO, sempre com fuso (sem fuso vale UTC); None se não for uma data."""
    t = k.hora(s)
    return t.replace(tzinfo=dt.timezone.utc) if t and t.tzinfo is None else t


def quadro(cards: list[dict], rascunhos: list, agora: dt.datetime):
    """Os cards com o que as seções usam: referência, natureza, seções do corpo e eventos do diário."""
    xs = []
    for c in cards:
        titulo = c.get("title") or ""
        xs.append(SimpleNamespace(c=c, ref=c.get("ref") or f"{c.get('repo', '?')}#{c.get('number', '?')}", titulo=titulo,
                                  st=(c.get("status") or "").lower(), nat=k.natureza(titulo), s=k.secoes(c.get("body") or ""),
                                  evs=k.eventos_status(c), lido=not ("log" in c and c["log"] is None)))
    return SimpleNamespace(cards=xs, por_ref={x.ref: x for x in xs}, agora=agora, hoje=agora.date(),
                           rascunhos=[r for r in rascunhos or [] if isinstance(r, dict)])


def item(x) -> dict:
    return {"card": x.ref, "titulo": x.titulo, "status": x.st}


def dias_desde(q, t) -> int | None:
    return None if t is None else int((q.agora - t).total_seconds() // 86400)


def entrada(x):
    """Quando o card entrou no Status atual, pelo último LOG STATUS; None se o diário não diz."""
    e = x.evs[-1] if x.evs else None
    return momento(e["utc"]) if e and e["para"] == x.st else None


def parado(q, x):
    """(dias sem atualização, janela) quando o card passou da janela da regra P-04; None dentro dela ou sem a data."""
    t = momento(x.c.get("updated_at"))
    limite = pr.JANELA_BLOQUEADO if x.st == "blocked" else pr.JANELA.get((x.nat, x.st))
    if x.nat == "roteiro" and x.st in ("open", "pending"):
        limite = pr.JANELA_HORIZONTE.get(k.chave(x.c.get("horizonte") or ""), pr.JANELA_SEM_HORIZONTE)
    if t is None or limite is None or (q.agora - t).total_seconds() / 86400 <= limite:
        return None
    return dias_desde(q, t), limite


def progresso(q, x, secao: str) -> dict:
    """Cards citados numa seção (Children ou Commitment): quantos estão aceitos ou fechados e quantos estão fora do quadro."""
    itens = []
    for r in pr.refs(x.s.get(secao, ""), x.c.get("repo", "?")):
        if r != x.ref:
            y = q.por_ref.get(r)
            itens.append({"card": r, "titulo": y.titulo if y else "", "status": y.st if y else None})
    return {"total": len(itens), "feitos": sum(1 for i in itens if i["status"] in pr.FEITO),
            "fora": sum(1 for i in itens if i["status"] is None), "itens": itens}


def ciclo_atual(q):
    """O ciclo em andamento (o de período mais recente, se houver mais de um); sem ele, o que está em revisão."""
    for st in ("in-progress", "in-review"):
        cs = [x for x in q.cards if x.nat == "ciclo" and x.st == st]
        if cs:
            return max(cs, key=lambda x: (pr.periodo(x.s.get("period", "")) or (dt.date.min,))[0])
    return None


def janela(q, desde, ate):
    """Período da seção Fluxo: (início, fim exclusivo, origem, ciclo). Vale a linha de comando, depois o ciclo, depois 7 dias."""
    def meia_noite(d):
        return dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc)
    if desde or ate:
        fim = ate or q.hoje
        return meia_noite(desde or fim - dt.timedelta(days=6)), meia_noite(fim) + dt.timedelta(days=1), "informado em --desde e --ate", None
    ciclo = ciclo_atual(q)
    per = pr.periodo(ciclo.s.get("period", "")) if ciclo else None
    if per:
        return meia_noite(per[0]), meia_noite(per[1]) + dt.timedelta(days=1), f"Period do ciclo {ciclo.ref}", ciclo
    return q.agora - dt.timedelta(days=7), q.agora, "últimos 7 dias", None


# ---------- seções: os dados ----------
def sec_precisa(q) -> list[dict]:
    out = []
    for x in q.cards:
        if x.st not in k.PRECISA:
            continue
        t = entrada(x)
        m = re.search(r"\*\*Precisa de você:?\*\*:?\s*(?:sim\b)?[\s:,-]*(.*)", x.s.get("resumo", ""), re.I)
        pede = m.group(1).strip() if m and k.preenchido(m.group(1)) else ""
        if re.match(r"(?i)n[ãa]o\b", pede):   # o Resumo contradiz o Status (regra K-07): não há pedido a repetir
            pede = ""
        sem_resposta = [l for l in pr.decisoes(k, x.s) if not k.preenchido(l.get("humandecision", ""))] if x.nat in ("ciclo", "ritual") else []
        b = x.s.get("blocked", "") if x.st == "blocked" else ""
        out.append({**item(x), "desde": t.isoformat() if t else None, "dias": dias_desde(q, t), "pede": pede,
                    "decisoes_sem_resposta": len(sem_resposta),
                    "motivo": pr.rotulo(k, b, "Reason"), "destrava": pr.rotulo(k, b, "Unblocks")})
    return sorted(out, key=lambda i: (i["desde"] is None, i["desde"] or "", i["card"]))


def recomendacao(x) -> str:
    t = re.sub(r"<[^>]*>", "", x.s.get("recommendation", "")).strip().lower()
    return next((nome for ini, nome in RECOMENDACOES if t.startswith(ini)), SEM_RECOMENDACAO)


def sec_ideias(q, t0, t1) -> dict:
    ideias = [x for x in q.cards if x.nat == "ideia"]
    rascunhos = [{"titulo": r.get("title") or "", "dias": dias_desde(q, momento(r.get("created_at")))} for r in q.rascunhos]
    avaliadas: dict[str, list] = {}
    for x in ideias:
        if x.st == "pending":
            rever = pr.rotulo(k, x.s.get("decision", ""), "Revisit on")
            avaliadas.setdefault(recomendacao(x), []).append({**item(x), "rever_em": rever})
    fechadas, sem_data = [], 0
    for x in ideias:
        if x.st == "closed":
            t = entrada(x)
            if t is None:
                sem_data += 1
            elif t0 <= t < t1:
                fechadas.append({**item(x), "decisao": pr.rotulo(k, x.s.get("decision", ""), "Decision"), "em": t.isoformat()})
    return {"rascunhos": rascunhos,
            "abertas": [{**item(x), "dias": dias_desde(q, momento(x.c.get("updated_at")))} for x in ideias if x.st == "open"],
            "avaliadas": avaliadas,
            "bloqueadas": [item(x) for x in ideias if x.st == "blocked"],
            "em_estado_invalido": [item(x) for x in ideias if x.st not in pr.PERMITIDOS["ideia"]],
            "fechadas_no_periodo": fechadas, "fechadas_sem_data": sem_data}


def sec_roteiro(q) -> dict:
    itens = [x for x in q.cards if x.nat == "roteiro"]
    grupos: dict[str, list] = {nome: [] for _, nome in HORIZONTES}
    grupos["sem Horizonte"] = []
    for x in itens:
        if x.st == "closed":
            continue
        due = pr.data(x.c.get("due"))
        vencido = bool(due and due < q.hoje and x.st not in ("completed", "accepted", "closed"))
        nome = dict(HORIZONTES).get(k.chave(x.c.get("horizonte") or ""), "sem Horizonte")
        grupos[nome].append({**item(x), "filhos": progresso(q, x, "children"), "due": str(due) if due else "",
                             "vencido": vencido, "dias_vencido": (q.hoje - due).days if vencido else None, "parado": parado(q, x)})
    return {"tem_campo": any("horizonte" in x.c for x in itens), "horizontes": grupos,
            "fechados": sum(1 for x in itens if x.st == "closed")}


def sec_ciclo(q) -> dict:
    ciclos = [x for x in q.cards if x.nat == "ciclo"]
    x = ciclo_atual(q)
    atual = None
    if x:
        per = pr.periodo(x.s.get("period", ""))
        objetivo = next((l.strip() for l in x.s.get("goal", "").split("\n") if l.strip()), "")
        atual = {**item(x), "periodo": [str(per[0]), str(per[1])] if per else None,
                 "dias_restantes": (per[1] - q.hoje).days if per else None,
                 "objetivo": objetivo if k.preenchido(objetivo) else "", "compromisso": progresso(q, x, "commitment")}
    return {"atual": atual, "em_andamento": sum(1 for c in ciclos if c.st == "in-progress"),
            "outros": [item(c) for c in ciclos if c is not x and c.st != "closed"]}


def sec_lancamentos(q) -> list[dict]:
    out = []
    for x in q.cards:
        if x.nat != "lancamento" or x.st == "closed":
            continue
        alvo, lista = pr.alvo(k, x.c, x.s), pr.checklist(k, x.s)
        out.append({**item(x), "alvo": str(alvo) if alvo else "", "dias_restantes": (alvo - q.hoje).days if alvo else None,
                    "filhos": progresso(q, x, "children"), "checklist": {"total": len(lista), "prontos": sum(1 for l in lista if l["ok"])},
                    "decisao": pr.rotulo(k, x.s.get("godecision", ""), "Decision")})
    return sorted(out, key=lambda i: (not i["alvo"], i["alvo"], i["card"]))


def sec_areas(q) -> dict:
    """Cards vivos por Área. Ciclo, ritual e lançamento ficam de fora: atravessam as áreas (a P-50 também não os cobra)."""
    xs = [x for x in q.cards if "area" in x.c and x.nat in ("ideia", "roteiro", "entrega")]
    por: dict[str, int] = {}
    for x in xs:
        if x.st not in pr.FEITO:
            nome = str(x.c.get("area") or "").strip() or "sem Área"
            por[nome] = por.get(nome, 0) + 1
    try:
        ordem = json.loads((AQUI / "areas.json").read_text(encoding="utf-8")).get("areas", [])
    except (OSError, ValueError, AttributeError):
        ordem = []
    nomes = [a for a in ordem if a in por] + sorted(a for a in por if a not in ordem and a != "sem Área") + [a for a in ("sem Área",) if a in por]
    return {"tem_campo": bool(xs), "por_area": {a: por[a] for a in nomes}}


def sec_triagem(q) -> dict:
    entregas = [x for x in q.cards if x.nat == "entrega"]
    itens = []
    for x in entregas:
        falta = [nome for chave_, nome in (("priority", "Priority"), ("area", "Área")) if chave_ in x.c and not str(x.c.get(chave_) or "").strip()]
        if x.st == "open" and falta:
            itens.append({**item(x), "falta": falta, "dias": dias_desde(q, momento(x.c.get("updated_at")))})
    return {"tem_campo": any("priority" in x.c or "area" in x.c for x in entregas), "itens": itens}


def sec_fluxo(q, t0, t1, origem: str, ciclo) -> dict:
    def eventos(para):
        achados = [(x.ref, momento(e["utc"])) for x in q.cards for e in x.evs if e["para"] == para]
        return sorted(ref for ref, t in achados if t and t0 <= t < t1)
    horas, esperando, sem_hora = 0.0, set(), 0
    fim = min(t1, q.agora)
    for x in q.cards:
        for i, e in enumerate(x.evs):
            if e["para"] in k.PRECISA:   # completed ou blocked: esperando o humano até o movimento seguinte, ou até agora
                a = momento(e["utc"])
                b = momento(x.evs[i + 1]["utc"]) if i + 1 < len(x.evs) else q.agora
                if not a or not b:
                    sem_hora += 1
                elif min(b, fim) > max(a, t0):
                    horas += (min(b, fim) - max(a, t0)).total_seconds() / 3600
                    esperando.add(x.ref)
    lidos = sum(1 for x in q.cards if x.lido)
    comp = progresso(q, ciclo, "commitment") if ciclo else None
    adiante = [i["card"] for i in comp["itens"] if i["status"] is not None and i["status"] not in pr.FEITO] if comp else []
    return {"medido": lidos > 0, "diario_nao_lido": len(q.cards) - lidos, "movimentos_sem_hora": sem_hora,
            "aceitos": eventos("accepted"), "retrabalho": eventos("rejected"),
            "horas_esperando": round(horas), "cards_esperando": sorted(esperando),
            "compromisso": comp and {"ciclo": ciclo.ref, "total": comp["total"], "aceitos": comp["feitos"], "fora": comp["fora"],
                                     "levados_adiante": adiante}}


def montar(cards, rascunhos, agora, secoes=SECOES, desde=None, ate=None) -> dict:
    """O resumo como dados (é o que o --json imprime)."""
    q = quadro(cards, rascunhos, agora)
    t0, t1, origem, ciclo = janela(q, desde, ate)
    feitas = {"precisa": lambda: sec_precisa(q), "ideias": lambda: sec_ideias(q, t0, t1), "roteiro": lambda: sec_roteiro(q),
              "ciclo": lambda: sec_ciclo(q), "lancamentos": lambda: sec_lancamentos(q), "areas": lambda: sec_areas(q),
              "triagem": lambda: sec_triagem(q), "fluxo": lambda: sec_fluxo(q, t0, t1, origem, ciclo)}
    n = k.contagem(cards, q.rascunhos)
    return {"agora": agora.isoformat(), "cards": len(cards), **n, "entrega": len(cards) - sum(n["planejamento"].values()),
            "periodo": {"de": str(t0.date()), "ate": str((t1 - dt.timedelta(microseconds=1)).date()), "origem": origem},
            "secoes": {s: feitas[s]() for s in SECOES if s in secoes}}


# ---------- seções: o texto ----------
def nome(i: dict) -> str:
    return f"{i['card']} {i['titulo']}".rstrip()


def ha(dias) -> str:
    return NAO_MEDIDO if dias is None else "há menos de 1 dia" if dias <= 0 else f"há {dias} dia(s)"


def restam(dias) -> str:
    if dias is None:
        return NAO_MEDIDO
    return "é hoje" if dias == 0 else f"faltam {dias} dia(s)" if dias > 0 else f"passou há {-dias} dia(s)"


def filhos(p: dict) -> str:
    if not p["total"]:
        return "sem filhos"
    return f"filhos {p['feitos']}/{p['total']} aceitos" + (f" ({p['fora']} fora do quadro, não conferido(s))" if p["fora"] else "")


def compromisso(p: dict) -> str:
    if not p["total"]:
        return "nenhum card listado"
    return f"{p['feitos']} de {p['total']} card(s) aceito(s)" + (f" ({p['fora']} fora do quadro, não conferido(s))" if p["fora"] else "")


def txt_precisa(d) -> list[str]:
    if not d:
        return ["Nenhum card espera você."]
    linhas = [f"{len(d)} card(s) esperando você (completed ou blocked), do mais antigo para o mais novo:"]
    for i in d:
        desde = f"desde {i['desde'][:10]} ({ha(i['dias'])})" if i["desde"] else f"data do movimento: {NAO_MEDIDO}"
        partes = [f"{i['status']} {desde}"]
        if i["motivo"] or i["destrava"]:
            partes.append(f"motivo: {i['motivo'] or NAO_MEDIDO}; destrava: {i['destrava'] or NAO_MEDIDO}")
        if i["pede"]:
            partes.append(f"pede: {i['pede']}")
        if i["decisoes_sem_resposta"]:
            partes.append(f"{i['decisoes_sem_resposta']} decisão(ões) sem a sua resposta")
        linhas.append(f"- {nome(i)}: " + "; ".join(partes))
    return linhas


def txt_ideias(d, periodo) -> list[str]:
    periodo = f"{periodo['de']} a {periodo['ate']}"
    linhas = [f"- Caixa de entrada: {len(d['rascunhos'])} rascunho(s) (não são cards)"]
    linhas += [f"  - {r['titulo']} ({'idade ' + NAO_MEDIDO if r['dias'] is None else ha(r['dias'])})" for r in d["rascunhos"]]
    linhas.append(f"- Em open, sem avaliação: {len(d['abertas'])}")
    linhas += [f"  - {nome(i)} (sem atualização {ha(i['dias'])})" for i in d["abertas"]]
    linhas.append(f"- Em pending, avaliadas ou estacionadas: {sum(len(v) for v in d['avaliadas'].values())}")
    for rec in [n for _, n in RECOMENDACOES] + [SEM_RECOMENDACAO]:
        for i in d["avaliadas"].get(rec, []):
            linhas.append(f"  - {rec}: {nome(i)}" + (f" (rever em {i['rever_em']})" if i["rever_em"] else ""))
    if d["bloqueadas"]:
        linhas.append(f"- Em blocked: {len(d['bloqueadas'])}")
        linhas += [f"  - {nome(i)}" for i in d["bloqueadas"]]
    if d["em_estado_invalido"]:
        linhas.append(f"- Em estado que ideia não usa: {len(d['em_estado_invalido'])}")
        linhas += [f"  - {nome(i)}: {i['status']}" for i in d["em_estado_invalido"]]
    linhas.append(f"- Fechadas no período ({periodo}): {len(d['fechadas_no_periodo'])}"
                  + (f"; {d['fechadas_sem_data']} fechada(s) sem data no diário ({NAO_MEDIDO})" if d["fechadas_sem_data"] else ""))
    linhas += [f"  - {nome(i)}: {i['decisao'] or 'decisão não registrada'}" for i in d["fechadas_no_periodo"]]
    return linhas


def txt_roteiro(d) -> list[str]:
    if not any(d["horizontes"].values()):
        return ["Nenhum item de roteiro vivo no quadro."] + ([f"- Fechados: {d['fechados']}"] if d["fechados"] else [])
    linhas = [] if d["tem_campo"] else ["O export não traz o campo Horizonte: os itens aparecem em 'sem Horizonte'."]
    for hz, itens in d["horizontes"].items():
        if not itens and (hz == "sem Horizonte" or not d["tem_campo"]):
            continue
        linhas.append(f"- {hz}: {len(itens)}")
        for i in itens:
            data = f"; Due date {i['due']}" + (f" vencida há {i['dias_vencido']} dia(s)" if i["vencido"] else "") if i["due"] else ""
            velho = f"; parado há {i['parado'][0]} dia(s) (janela de {i['parado'][1]})" if i["parado"] else ""
            linhas.append(f"  - {nome(i)}: {i['status']}; {filhos(i['filhos'])}{data}{velho}")
    if d["fechados"]:
        linhas.append(f"- Fechados: {d['fechados']}")
    return linhas


def txt_ciclo(d) -> list[str]:
    a = d["atual"]
    if not a:
        linhas = ["Nenhum ciclo em andamento nem em revisão."]
    else:
        fim = "" if a["dias_restantes"] is None else (", termina hoje" if a["dias_restantes"] == 0 else f", faltam {a['dias_restantes']} dia(s)"
                                                      if a["dias_restantes"] > 0 else f", terminou há {-a['dias_restantes']} dia(s)")
        linhas = [f"- Atual: {nome(a)} ({a['status']})",
                  f"- Período: {a['periodo'][0]} a {a['periodo'][1]}{fim}" if a["periodo"]
                  else f"- Período: {NAO_MEDIDO} (sem 'Period: AAAA-MM-DD..AAAA-MM-DD')",
                  f"- Objetivo: {a['objetivo'] or 'não preenchido'}",
                  "- Compromisso: " + compromisso(a["compromisso"])]
        linhas += [f"  - {nome(i)}: {i['status'] or 'fora do quadro'}" for i in a["compromisso"]["itens"]]
    if d["em_andamento"] > 1:
        linhas.append(f"- Atenção: {d['em_andamento']} ciclos em andamento; só um por vez (P-30)")
    if d["outros"]:
        linhas.append("- Outros ciclos: " + "; ".join(f"{nome(i)} ({i['status']})" for i in d["outros"]))
    return linhas


def txt_lancamentos(d) -> list[str]:
    if not d:
        return ["Nenhum card de lançamento vivo no quadro."]
    linhas = []
    for i in d:
        alvo = f"data-alvo {i['alvo']} ({restam(i['dias_restantes'])})" if i["alvo"] else f"data-alvo: {NAO_MEDIDO}"
        lista = f"checklist {i['checklist']['prontos']}/{i['checklist']['total']}" if i["checklist"]["total"] else "checklist vazio"
        linhas.append(f"- {nome(i)}: {i['status']}; {alvo}; {filhos(i['filhos'])}; {lista}" + (f"; decisão: {i['decisao']}" if i["decisao"] else ""))
    return linhas


def txt_areas(d) -> list[str]:
    if not d["tem_campo"]:
        return [f"{NAO_MEDIDO.capitalize()}: o export não traz o campo Área."]
    if not d["por_area"]:
        return ["Nenhum card vivo com o campo Área."]
    return (["Ideias, itens de roteiro e cards de entrega vivos (fora de accepted e closed), por Área:"]
            + [f"- {a}: {n}" for a, n in d["por_area"].items()])


def txt_triagem(d) -> list[str]:
    if not d["tem_campo"]:
        return [f"{NAO_MEDIDO.capitalize()}: o export não traz Priority nem Área nos cards de entrega."]
    if not d["itens"]:
        return ["Nenhum card de entrega em open sem Priority ou sem Área."]
    return [f"{len(d['itens'])} card(s) de entrega em open para triar:"] + [
        f"- {nome(i)}: sem {' e sem '.join(i['falta'])} (sem atualização {ha(i['dias'])})" for i in d["itens"]]


def txt_fluxo(d, periodo) -> list[str]:
    linhas = [f"Período: {periodo['de']} a {periodo['ate']} ({periodo['origem']})."]
    if not d["medido"]:
        return linhas + [f"- Aceitos, rodadas de retrabalho e horas esperando você: {NAO_MEDIDO} (nenhum diário lido)"]
    linhas.append(f"- Aceitos (-> accepted): {len(d['aceitos'])}" + (f" ({', '.join(d['aceitos'])})" if d["aceitos"] else ""))
    linhas.append(f"- Rodadas de retrabalho (-> rejected): {len(d['retrabalho'])}" + (f" ({', '.join(d['retrabalho'])})" if d["retrabalho"] else ""))
    linhas.append(f"- Horas esperando você (em completed ou blocked, até o movimento seguinte): {d['horas_esperando']} h, somadas em "
                  f"{len(d['cards_esperando'])} card(s)" + (f" ({', '.join(d['cards_esperando'])})" if d["cards_esperando"] else ""))
    c = d["compromisso"]
    if c:
        adiante = f"{len(c['levados_adiante'])}" + (f" ({', '.join(c['levados_adiante'])})" if c["levados_adiante"] else "")
        linhas.append(f"- Compromisso do ciclo {c['ciclo']}: {c['aceitos']} de {c['total']} aceito(s); levados adiante: {adiante}"
                      + (f"; {c['fora']} fora do quadro ({NAO_MEDIDO})" if c["fora"] else ""))
    else:
        linhas.append(f"- Compromisso levado adiante: {NAO_MEDIDO} (não há ciclo com Period no período)")
    if d["diario_nao_lido"]:
        linhas.append(f"- Parcial: diário não lido em {d['diario_nao_lido']} card(s); os movimentos deles não entram na conta")
    if d["movimentos_sem_hora"]:
        linhas.append(f"- Parcial: {d['movimentos_sem_hora']} movimento(s) com data ilegível no diário")
    return linhas


TITULOS = {"precisa": "Precisa de você", "ideias": "Ideias", "roteiro": "Roteiro", "ciclo": "Ciclo", "lancamentos": "Lançamentos",
           "areas": "Áreas", "triagem": "Triagem", "fluxo": "Fluxo"}


def texto(d: dict, cabecalho: bool = True) -> str:
    """O resumo em Markdown. O cabeçalho só entra quando todas as seções foram pedidas."""
    s, per = d["secoes"], d["periodo"]
    blocos = []
    if cabecalho:
        p = d["planejamento"]
        linhas = [f"# Resumo do planejamento em {d['agora'][:10]}", "",
                  f"{d['cards']} cards: {p['ideia']} ideia(s), {p['roteiro']} item(ns) de roteiro, {p['ciclo']} ciclo(s), {p['ritual']} ritual(is), "
                  f"{p['lancamento']} lançamento(s) e {d['entrega']} de entrega; {d['rascunhos']} rascunho(s) na caixa de entrada."]
        if d["diario_nao_lido"]:
            linhas.append(f"Diário não lido em {d['diario_nao_lido']} card(s) fechado(s): as datas e o fluxo deles não são medidos.")
        blocos.append("\n".join(linhas))
    feitos = {"precisa": txt_precisa, "ideias": lambda x: txt_ideias(x, per), "roteiro": txt_roteiro, "ciclo": txt_ciclo,
              "lancamentos": txt_lancamentos, "areas": txt_areas, "triagem": txt_triagem, "fluxo": lambda x: txt_fluxo(x, per)}
    for sec in SECOES:
        if sec in s:
            blocos.append("\n".join([f"## {TITULOS[sec]}"] + feitos[sec](s[sec])))
    return "\n\n".join(blocos)


# ---------- próximo id ----------
def proximo_id(titulos, prefixo: str) -> str:
    """Próximo id livre do prefixo, com zeros à esquerda: o maior número visto nos títulos, mais um."""
    numeros = [m.group(1) for t in titulos for m in [re.match(rf"^\[{re.escape(prefixo)}-(\d+)\]", t or "")] if m]
    largura = max([LARGURA.get(prefixo, 2)] + [len(n) for n in numeros])
    return f"{prefixo}-{max((int(n) for n in numeros), default=0) + 1:0{largura}d}"


def titulos_gh(owner: str, numero: str, limite: int) -> list[str]:
    """Só os títulos dos itens do Project (rascunhos também): para o próximo id não é preciso ler comentários."""
    itens = json.loads(k.gh("project", "item-list", numero, "--owner", owner, "--format", "json", "--limit", str(limite)))["items"]
    return [(it.get("content") or {}).get("title") or it.get("title") or "" for it in itens]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--arquivo", help="export JSON do quadro (lista de cards ou {'cards': [...], 'rascunhos': [...]})")
    ap.add_argument("--owner")
    ap.add_argument("--projeto", help="número do Project")
    ap.add_argument("--limite", type=int, default=500)
    ap.add_argument("--agora", help="data e hora de referência em ISO (padrão: agora, UTC)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--secao", action="append", choices=SECOES, help="imprime só esta seção (pode repetir)")
    ap.add_argument("--desde", help="início do período da seção Fluxo (AAAA-MM-DD)")
    ap.add_argument("--ate", help="fim do período da seção Fluxo (AAAA-MM-DD, incluído)")
    ap.add_argument("--proximo-id", choices=sorted(LARGURA), help="imprime só o próximo id livre do prefixo e sai")
    a = ap.parse_args(argv)
    try:
        modulos()
        agora = momento(a.agora) if a.agora else dt.datetime.now(dt.timezone.utc)
        desde, ate = pr.data(a.desde), pr.data(a.ate)
        if agora is None or (a.desde and not desde) or (a.ate and not ate) or (desde and ate and desde > ate):
            raise ValueError("datas inválidas: --agora pede ISO; --desde e --ate pedem AAAA-MM-DD, com --desde antes de --ate")
        if a.arquivo:
            with open(a.arquivo, encoding="utf-8") as f:
                dados = json.load(f)
            cards = dados["cards"] if isinstance(dados, dict) else dados
            rascunhos = (dados.get("rascunhos") if isinstance(dados, dict) else None) or []
            if not isinstance(cards, list) or not all(isinstance(c, dict) for c in cards):
                raise ValueError("o export não é uma lista de cards")
            titulos = [c.get("title") or "" for c in cards]
        elif a.owner and a.projeto:
            if a.proximo_id:
                cards, rascunhos, titulos = [], [], titulos_gh(a.owner, a.projeto, a.limite)
            else:
                cards, meta = k.ler_gh(a.owner, a.projeto, a.limite)
                rascunhos, titulos = meta.get("rascunhos") or [], []
            if len(titulos if a.proximo_id else cards) + len(rascunhos) >= a.limite:
                print(f"aviso: o quadro devolveu {a.limite} itens ou mais; aumente --limite para não perder cards", file=sys.stderr)
        else:
            ap.error("informe --arquivo ou --owner e --projeto")
    except Exception as e:
        print(f"erro: não foi possível ler o quadro: {e}", file=sys.stderr)
        return 2
    if a.proximo_id:
        novo = proximo_id(titulos, a.proximo_id)
        print(json.dumps({"proximo_id": novo}) if a.json else novo)
        return 0
    d = montar(cards, rascunhos, agora, a.secao or SECOES, desde, ate)
    print(json.dumps(d, ensure_ascii=False, indent=2) if a.json else texto(d, cabecalho=not a.secao))
    return 0


if __name__ == "__main__":
    sys.exit(main())
