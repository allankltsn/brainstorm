"""Regras P do planejamento (workflow/project-planning.md). Carregado por ../kanban/audit_board.py.

Não tem linha de comando: a entrada única da auditoria é audit_board.py, que passa em `k` os próprios utilitários
(chave, secoes, preenchido, hora, natureza, STATUS, ROTULO, DONO_PLANO...). Só biblioteca padrão e sem dataclasses,
porque o módulo é carregado pelo caminho, sem registro em sys.modules.

    auditar_card(k, c, nat, st, s, evs, add, agora, opc)   # regras de um card (P-01, P-04, P-10 a P-62, P-50, P-51)
    auditar_quadro(k, cards, add, agora, opc)              # regras do quadro (P-03, P-05, P-23, P-25, P-26, P-28, P-30)

`opc` leva: rascunhos (lista de {"title", "created_at"?, "item_id"?}), capacidade, agora_max e rascunhos_max.
As regras ligadas a um campo do Project (Horizonte, Área, Priority, Início, Due date) só valem quando o card tem a
chave correspondente no export: assim cada estrutura pode ser adotada sozinha. Conteúdo nunca é corrigido aqui.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

_SEM_REJECTED = {"open", "pending", "in-progress", "in-review", "blocked", "completed", "accepted", "closed"}
PERMITIDOS = {  # Status que cada natureza usa; rejected é só dos cards de entrega
    "ideia": {"open", "pending", "blocked", "closed"},
    "roteiro": _SEM_REJECTED, "ciclo": _SEM_REJECTED, "ritual": _SEM_REJECTED, "lancamento": _SEM_REJECTED,
}
NOME = {"ideia": "ideia", "roteiro": "item de roteiro", "ciclo": "ciclo", "ritual": "ritual", "lancamento": "lançamento"}
CONTEINERES = ("roteiro", "lancamento")   # naturezas que convergem cards filhos (seção Children)
# janelas de "parado", em dias (regra P-04; substituem a K-24 nos cards de planejamento)
JANELA_HORIZONTE = {"agora": 14, "proximo": 45, "depois": 90, "algumdia": 180}   # item de roteiro em open ou pending
JANELA_SEM_HORIZONTE = 30
JANELA_BLOQUEADO = 7
JANELA = {("ideia", "open"): 30, ("ideia", "pending"): 90,
          ("roteiro", "in-progress"): 14, ("roteiro", "in-review"): 7,
          ("ciclo", "in-review"): 7,
          ("ritual", "pending"): 7, ("ritual", "in-progress"): 7, ("ritual", "in-review"): 7,
          ("lancamento", "open"): 30, ("lancamento", "pending"): 30,
          ("lancamento", "in-progress"): 7, ("lancamento", "in-review"): 7}
RASCUNHO_DIAS = 14     # rascunho mais velho que isso pede triagem (P-03)
TRIAGEM_DIAS = 7       # card de entrega em open sem Priority (P-51)
FOLGA_CICLO_DIAS = 2   # dias depois do fim do período antes do aviso (P-34)
PADRAO = {"capacidade": 5, "agora_max": 3, "rascunhos_max": 20}
RITUAIS = ("ideation", "roadmap-review", "triage", "retro", "cycle-planning", "other")
ATIVOS = ("pending", "in-progress", "in-review", "completed", "accepted")
FEITO = ("accepted", "closed")
REF = re.compile(r"(?:([\w.-]+/[\w.-]+))?#(\d+)")


# ---------- leitura do corpo ----------
def refs(texto: str, repo: str) -> list[str]:
    """Referências 'dono/repo#N' do texto, sem repetição; '#N' sozinho ganha o repositório do card."""
    out = []
    for m in REF.finditer(texto or ""):
        r = f"{m.group(1) or repo}#{m.group(2)}"
        if r not in out:
            out.append(r)
    return out


def rotulo(k, texto: str, nome: str) -> str:
    """Valor depois de 'Nome:' até o próximo '|' ou o fim da linha; vazio se for só marcador de modelo."""
    limpo = re.sub(r"<[^>]*>", "", texto or "")
    m = re.search(rf"(?<!\w){re.escape(nome)}:[ \t]*(.*?)[ \t]*(?:\||$)", limpo, re.M)
    v = m.group(1).strip() if m else ""
    return v if k.preenchido(v) else ""


def tabela(k, texto: str) -> list[dict]:
    """Linhas de uma tabela Markdown como dicionários; as chaves são os títulos das colunas, normalizados."""
    linhas = [[x.strip() for x in re.sub(r"<[^>]*>", "", l).strip().strip("|").split("|")]
              for l in (texto or "").split("\n") if l.strip().startswith("|")]
    if len(linhas) < 2:
        return []
    cab = [k.chave(x) for x in linhas[0]]
    return [dict(zip(cab, l)) for l in linhas[1:] if not all(set(x) <= set("-: ") for x in l)]


def data(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def periodo(texto: str):
    """(início, fim) quando há 'Period: AAAA-MM-DD..AAAA-MM-DD' com início <= fim; senão None."""
    m = re.search(r"Period:\s*(\d{4}-\d{2}-\d{2})\s*\.\.\s*(\d{4}-\d{2}-\d{2})", texto or "")
    a, b = (data(m.group(1)), data(m.group(2))) if m else (None, None)
    return (a, b) if a and b and a <= b else None


def decisoes(k, s: dict) -> list[dict]:
    """Linhas reais da tabela 'Decisions requested' (a linha de exemplo do modelo não conta)."""
    return [l for l in tabela(k, s.get("decisionsrequested", ""))
            if k.preenchido(l.get("item", "")) or k.preenchido(l.get("proposal", ""))]


def participantes(k, s: dict) -> list[dict]:
    """Linhas da tabela 'Participants' com função e instância preenchidas."""
    return [l for l in tabela(k, s.get("participants", ""))
            if k.preenchido(l.get("function", "")) and k.preenchido(l.get("instance", ""))]


def checklist(k, s: dict) -> list[dict]:
    """Linhas reais do 'Go-live checklist'; cada uma ganha 'ok' (tem Owner e State done ou n/a)."""
    out = []
    for l in tabela(k, s.get("golivechecklist", "")):
        if k.preenchido(l.get("item", "")) or k.preenchido(l.get("area", "")):
            out.append({**l, "ok": k.preenchido(l.get("owner", "")) and k.chave(l.get("state", "")) in ("done", "na")})
    return out


def alvo(k, c: dict, s: dict):
    """Data-alvo de um lançamento: o campo Due date (chave 'due') ou 'Target date:' na linha Release."""
    return data(c.get("due")) or data(rotulo(k, s.get("release", ""), "Target date"))


def etiquetas(k, c: dict) -> set[str]:
    bruto = c.get("labels") or []
    if isinstance(bruto, str):
        bruto = bruto.split(",")
    return {k.chave(x.get("name", "") if isinstance(x, dict) else str(x)) for x in bruto}


_AREAS: list = []


def areas() -> dict:
    """Mapa papel -> Área de areas.json, ao lado deste arquivo (vazio se o arquivo faltar ou for inválido)."""
    if not _AREAS:
        try:
            _AREAS.append(json.loads((Path(__file__).resolve().parent / "areas.json").read_text(encoding="utf-8")).get("roles", {}))
        except (OSError, ValueError, AttributeError):
            _AREAS.append({})
    return _AREAS[0]


def _dias(agora, t):
    if not t:
        return None
    if t.tzinfo is None and agora.tzinfo is not None:
        t = t.replace(tzinfo=agora.tzinfo)
    try:
        return (agora - t).total_seconds() / 86400
    except TypeError:
        return None


def _vazio(c: dict, campo: str) -> bool:
    """O card tem a chave (o Project tem o campo) e ela está vazia."""
    return campo in c and not str(c.get(campo) or "").strip()


def _limite(opc: dict, nome: str) -> int:
    v = opc.get(nome)
    return PADRAO[nome] if v is None else v


def _ref(c: dict) -> str:
    return c.get("ref") or f"{c.get('repo', '?')}#{c.get('number', '?')}"


# ---------- regras de um card ----------
def auditar_card(k, c, nat, st, s, evs, add, agora, opc):
    dias = _dias(agora, k.hora(c.get("updated_at")))
    if nat == "entrega":
        if _vazio(c, "area") and st not in ("open", "closed"):
            _area(k, c, add)
        if _vazio(c, "priority") and st == "open" and dias is not None and dias > TRIAGEM_DIAS:
            add(c, "P-51", "aviso", "product-owner", f"em open há {int(dias)} dias sem Priority: item não triado")
        return
    dono = k.DONO_PLANO[nat]
    if st not in PERMITIDOS[nat]:
        quem = (evs[-1]["instancia"] if evs else "") or "principal"
        add(c, "P-01", "erro", quem, f"Status '{st}' não vale para {NOME[nat]}: use " + ", ".join(x for x in k.STATUS if x in PERMITIDOS[nat]))

    # parado, com janelas próprias (substitui a K-24)
    hz = k.chave(c.get("horizonte") or "")
    lim, nota = (JANELA_BLOQUEADO if st == "blocked" else JANELA.get((nat, st))), ""
    if nat == "roteiro" and st in ("open", "pending"):
        lim = JANELA_HORIZONTE.get(hz, JANELA_SEM_HORIZONTE)
        nota = f", horizonte {c.get('horizonte')}" if hz in JANELA_HORIZONTE else ""
    rever = data(rotulo(k, s.get("decision", ""), "Revisit on")) if nat == "ideia" and st == "pending" else None
    if dias is not None and rever:
        if rever < agora.date():   # estacionada: isenta até a data combinada, cobrada depois dela
            add(c, "P-04", "aviso", dono, f"ideia estacionada com 'Revisit on: {rever}' vencido: reavalie ou encerre")
    elif dias is not None and lim is not None and dias > lim:
        add(c, "P-04", "aviso", dono, f"parado em {st} há {int(dias)} dias (janela {lim} dias{nota})")

    if _vazio(c, "area") and st != "closed" and (nat == "roteiro" or (nat == "ideia" and st != "open")):
        _area(k, c, add)
    _POR_NATUREZA[nat](k, c, st, s, add, agora, opc)


def _area(k, c, add):
    funcao = (c.get("agent") or "").split("·")[0].strip()
    sugestao = areas().get(funcao)
    add(c, "P-50", "aviso", "product-owner",
        "campo Área vazio" + (f" (sugestão pela função {funcao}: {sugestao}; é conteúdo, o script não preenche)" if sugestao else ""))


def _ideia(k, c, st, s, add, agora, opc):
    if st in ("pending", "blocked"):
        faltam = [n for n, ch in (("Problem", "problem"), ("Priority basis", "prioritybasis"), ("Recommendation", "recommendation"))
                  if not k.preenchido(s.get(ch, ""))]
        if faltam:
            add(c, "P-10", "erro", "product-owner", "ideia avaliada sem: " + ", ".join(faltam))
    if st == "closed":
        d = s.get("decision", "")
        dec = k.chave(rotulo(k, d, "Decision"))
        faltam = [n for n in ("Decided by", "Date") if not rotulo(k, d, n)]
        if dec not in ("promote", "decline", "duplicate"):
            faltam.append("Decision (promote, decline ou duplicate)")
        elif dec == "promote" and not refs(rotulo(k, d, "Promoted to"), c.get("repo", "?")):
            faltam.append("Promoted to")
        elif dec == "duplicate" and not refs(rotulo(k, d, "Duplicate of"), c.get("repo", "?")):
            faltam.append("Duplicate of")
        elif dec == "decline" and not rotulo(k, d, "Reason"):
            faltam.append("Reason")
        if faltam:
            add(c, "P-11", "erro", "principal", "ideia fechada sem o registro da decisão (Decision): " + ", ".join(faltam))


def _datas(k, c, st, add, agora, dono):
    inicio, fim = data(c.get("inicio")), data(c.get("due"))
    if inicio and fim and inicio > fim:
        add(c, "P-24", "erro", dono, f"Início ({inicio}) depois de Due date ({fim})")
    if fim and fim < agora.date() and st not in ("completed", "accepted", "closed"):
        add(c, "P-24", "aviso", dono, f"Due date {fim} já passou e o card está em {st}")


def _roteiro(k, c, st, s, add, agora, opc):
    if st in ATIVOS:
        faltam = [n for n, ch in (("Outcome", "outcome"), ("Success metric", "successmetric"), ("Scope", "scope"))
                  if not k.preenchido(s.get(ch, ""))]
        if faltam:
            add(c, "P-20", "erro", "product-owner", "item de roteiro comprometido sem: " + ", ".join(faltam))
        d = s.get("roadmapdecision", "")
        faltam = [n for n in ("Decided by", "Date") if not rotulo(k, d, n)]
        if not refs(rotulo(k, d, "Decided in"), c.get("repo", "?")):
            faltam.append("Decided in")
        if faltam:
            add(c, "P-21", "erro", "principal", "sem a decisão humana de compromisso (Roadmap decision): " + ", ".join(faltam))
        elif not rotulo(k, d, "Checked by"):
            add(c, "P-21", "aviso", "principal", "compromisso sem a checagem independente registrada (Checked by)")
    if "horizonte" in c:
        hz = k.chave(c.get("horizonte") or "")
        if st in ("open", "pending") and not hz:
            add(c, "P-22", "aviso", "product-owner", "item de roteiro sem Horizonte")
        elif st in ("in-progress", "in-review") and hz != "agora":
            add(c, "P-22", "aviso", "product-owner", f"em {st} com Horizonte '{c.get('horizonte') or 'vazio'}': deveria ser Agora")
    _datas(k, c, st, add, agora, "product-owner")
    if st in ("completed", "accepted") and not k.preenchido(s.get("outcomecheck", "")):
        add(c, "P-27", "erro", "principal", f"{st} sem Outcome check (como o resultado foi conferido, ou 'not measured' com o motivo)")


def _ciclo(k, c, st, s, add, agora, opc):
    per = periodo(s.get("period", ""))
    compromisso = refs(s.get("commitment", ""), c.get("repo", "?"))
    if st in ATIVOS:
        faltam = (([] if per else ["Period (AAAA-MM-DD..AAAA-MM-DD)"]) + ([] if k.preenchido(s.get("goal", "")) else ["Goal"])
                  + ([] if compromisso else ["Commitment com ao menos um card"]))
        if faltam:
            add(c, "P-31", "erro", "product-owner", "ciclo sem: " + ", ".join(faltam))
    cap = _limite(opc, "capacidade")
    if st in ("pending", "in-progress") and len(compromisso) > cap:
        add(c, "P-32", "aviso", "product-owner", f"compromisso com {len(compromisso)} cards, acima da capacidade de aceite ({cap})")
    if st in ("completed", "accepted"):
        faltam = [n for n, ch in (("Review", "review"), ("Retro", "retro")) if not k.preenchido(s.get(ch, ""))]
        if faltam:
            add(c, "P-33", "erro", "principal", f"ciclo em {st} sem: " + ", ".join(faltam))
    if st == "in-progress" and per and (agora.date() - per[1]).days > FOLGA_CICLO_DIAS:
        add(c, "P-34", "aviso", "principal", f"o período terminou em {per[1]} e o ciclo segue em andamento: faça a revisão")
    _decisoes(k, c, st, s, add)


def _ritual(k, c, st, s, add, agora, opc):
    if st not in ("open", "closed"):
        ritual = k.chave(rotulo(k, s.get("session", ""), "Ritual"))
        faltam = [] if ritual in {k.chave(x) for x in RITUAIS} else ["Ritual válido (" + ", ".join(RITUAIS) + ")"]
        faltam += [n for n, ch in (("Goal", "goal"), ("Inputs", "inputs")) if not k.preenchido(s.get(ch, ""))]
        if not participantes(k, s):
            faltam.append("Participants (ao menos uma linha com função e instância)")
        if faltam:
            add(c, "P-40", "erro", "principal", "ritual sem: " + ", ".join(faltam))
    if st in ("completed", "accepted") and not k.preenchido(s.get("outputs", "")):
        add(c, "P-41", "erro", "principal", f"ritual em {st} sem Outputs")
    _decisoes(k, c, st, s, add)


def _decisoes(k, c, st, s, add):
    linhas = decisoes(k, s)
    if st in ("completed", "accepted"):
        sem = [l for l in linhas if not k.preenchido(l.get("recommendation", ""))]
        if sem:
            add(c, "P-41", "erro", "principal", f"{len(sem)} de {len(linhas)} decisão(ões) pedida(s) sem recomendação")
    if st in ("accepted", "closed"):
        sem = [l for l in linhas if not k.preenchido(l.get("humandecision", ""))]
        if sem:
            add(c, "P-42", "erro", "principal", f"{len(sem)} de {len(linhas)} decisão(ões) sem a resposta humana registrada")


def _lancamento(k, c, st, s, add, agora, opc):
    if st in ATIVOS:
        faltam = ([] if alvo(k, c, s) else ["Target date válida (AAAA-MM-DD) na linha Release, ou o campo Due date"]) \
            + ([] if k.preenchido(s.get("rollback", "")) else ["Rollback"])
        if faltam:
            add(c, "P-60", "erro", "release", "lançamento sem: " + ", ".join(faltam))
    _datas(k, c, st, add, agora, "release")
    if st in ("completed", "accepted"):
        linhas = checklist(k, s)
        ruins = [l for l in linhas if not l["ok"]]
        if not linhas:
            add(c, "P-61", "erro", "release", f"{st} sem nenhuma linha no Go-live checklist")
        elif ruins:
            add(c, "P-61", "erro", "release",
                f"{len(ruins)} de {len(linhas)} linha(s) do Go-live checklist sem Owner ou com State diferente de done e n/a")
    if st in ("accepted", "closed") and "abandonado" not in etiquetas(k, c):
        d = s.get("godecision", "")
        dec = k.chave(rotulo(k, d, "Decision"))
        faltam = [n for n in ("Decided by", "Date") if not rotulo(k, d, n)]
        if dec not in ("go", "nogo"):
            faltam.append("Decision (go ou no-go)")
        if st == "closed" and dec != "nogo" and not k.preenchido(s.get("postreleasecheck", "")):
            faltam.append("Post-release check")
        if faltam:
            add(c, "P-62", "erro", "principal", f"{st} sem o registro da decisão de lançamento (Go decision): " + ", ".join(faltam))
        elif st == "accepted" and dec == "nogo":
            add(c, "P-62", "erro", "principal", "accepted com 'Decision: no-go': accepted registra o go; com no-go o card volta ao trabalho ou é fechado")


_POR_NATUREZA = {"ideia": _ideia, "roteiro": _roteiro, "ciclo": _ciclo, "ritual": _ritual, "lancamento": _lancamento}


# ---------- regras do quadro ----------
def auditar_quadro(k, cards, add, agora, opc):
    por_ref = {_ref(c): c for c in cards}

    # rascunhos: caixa de entrada do humano, nunca cards
    rascunhos = [r for r in (opc.get("rascunhos") or []) if isinstance(r, dict)]
    velhos = [r for r in rascunhos if (_dias(agora, k.hora(r.get("created_at"))) or 0) > RASCUNHO_DIAS]
    lim = _limite(opc, "rascunhos_max")
    if len(rascunhos) > lim or velhos:
        add({"ref": "rascunhos", "title": ""}, "P-03", "aviso", "product-owner",
            f"{len(rascunhos)} rascunho(s) na caixa de entrada (limite {lim}), {len(velhos)} com mais de {RASCUNHO_DIAS} dias: faça a triagem")

    no_agora, ciclos = [], []
    for c in cards:
        st = (c.get("status") or "").lower()
        if st not in k.STATUS:
            continue
        nat, ref, repo = k.natureza(c.get("title", "")), _ref(c), c.get("repo", "?")
        s = k.secoes(c.get("body", ""))
        if nat == "ciclo":
            if st == "in-progress":
                ciclos.append(ref)
            fora = [f for f in refs(s.get("commitment", ""), repo) if f not in por_ref]
            if fora and st in ("pending", "in-progress"):
                add(c, "P-05", "aviso", "scrum-master", "card(s) do compromisso fora do quadro auditado, não conferido(s): " + ", ".join(fora))
        if nat == "roteiro" and k.chave(c.get("horizonte") or "") == "agora" and st not in FEITO:
            no_agora.append(ref)
        if nat in CONTEINERES:
            filhos = [f for f in refs(s.get("children", ""), repo) if f != ref]
            if st in ("in-progress", "in-review", "completed", "accepted") and not filhos:
                add(c, "P-25", "erro", k.DONO_PLANO[nat], f"{st} sem nenhum card na seção Children")
            fora = [f for f in filhos if f not in por_ref]
            if fora and st not in ("open", "closed"):
                add(c, "P-05", "aviso", "scrum-master", "filho(s) fora do quadro auditado, não conferido(s): " + ", ".join(fora))
            abertos = [f for f in filhos if f in por_ref and (por_ref[f].get("status") or "").lower() not in FEITO]
            if st in ("in-review", "completed", "accepted") and abertos:
                add(c, "P-26", "erro", "principal", f"{st} com filho(s) ainda não aceito(s): " + ", ".join(abertos))
            if st == "in-progress" and filhos and not abertos and not fora:
                add(c, "P-28", "aviso", "principal", "todos os filhos estão aceitos ou fechados: mova para in-review e confira o resultado")
    if len(ciclos) > 1:
        add({"ref": ", ".join(ciclos), "title": ""}, "P-30", "erro", "principal", f"{len(ciclos)} ciclos em andamento: só um por vez")
    lim = _limite(opc, "agora_max")
    if len(no_agora) > lim:
        add({"ref": ", ".join(no_agora), "title": ""}, "P-23", "aviso", "product-owner",
            f"{len(no_agora)} itens no horizonte Agora (limite {lim}): escolha o que fica para Próximo")
