#!/usr/bin/env python3
"""Propõe a configuração das estruturas de planejamento (blueprints.json) num GitHub Project que já existe.

    python setup_planning.py --listar                               # as estruturas de blueprints.json
    python setup_planning.py --owner DONO --projeto N               # proposta: não altera nada
    python setup_planning.py --campos campos.json                   # o mesmo, a partir da saída salva de
                                                                    # gh project field-list N --owner DONO --format json
    python setup_planning.py ... --estrutura ideas,roadmap          # só essas estruturas (e as que elas exigem)
    python setup_planning.py --checklist                            # só o que é feito à mão: views e passos manuais
    python setup_planning.py --owner DONO --projeto N --aplicar     # cria SÓ os campos de planejamento que faltam
    python setup_planning.py ... --json                             # saída para máquinas

Sem --aplicar nada é alterado. Cada campo sai como 'criar' (campo de planejamento que falta), 'ok', 'divergente'
(opções faltando ou sobrando) ou 'falta' (campo do guilda ou do quadro Kanban, criado pelos scripts deles). Com
--aplicar o script cria os campos marcados 'criar' pelo gh project field-create e mais nada: nunca apaga, renomeia ou
edita opções, nunca cria campo de iteração e nunca cria views (o gh project não tem comando de view).

Mudar a configuração do Project é decisão do humano: mostre a proposta e só rode --aplicar depois da autorização
(workflow/github-projects.md). Código de saída: 0 nada a criar e nada divergente, 1 há algo pendente ou divergente,
2 em falha de leitura ou de uso. Só biblioteca padrão.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ESTRUTURAS = Path(__file__).resolve().parent / "blueprints.json"
TIPOS = ("TEXT", "NUMBER", "DATE", "SINGLE_SELECT", "ITERATION")
CRIAVEIS = ("TEXT", "NUMBER", "DATE", "SINGLE_SELECT")   # os tipos que o gh project field-create aceita
LAYOUT = {"table": "tabela", "board": "quadro", "roadmap": "linha do tempo (roadmap)"}
ESTADO = {"now": "agora", "later": "depois"}
DE_ONDE = {
    "guilda": "integrations/github-projects/setup-project.sh cria este campo junto com um Project novo; "
              "num Project que já existe, crie-o à mão",
    "kanban": "rode integrations/kanban/setup-kanban-fields.sh",
}
AUTORIZACAO = "Proposta de configuração: só aplique depois da autorização (workflow/github-projects.md)."


class Erro(Exception):
    pass


def chave(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s.lower())


def gh(*args) -> str:
    r = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300])
    return r.stdout


# ---------- leitura ----------
def ler_estruturas(arquivo: Path = ESTRUTURAS) -> dict:
    try:
        bp = json.loads(Path(arquivo).read_text(encoding="utf-8"))
        campos, estruturas = bp["fields"], bp["structures"]
        for e in estruturas:
            for nome in e["fields"]:
                if nome not in campos:
                    raise Erro(f"a estrutura '{e['id']}' usa o campo '{nome}', que não está definido em 'fields'")
        for nome, d in campos.items():
            if d["type"] not in TIPOS or d["origin"] not in ("guilda", "kanban", "planning"):
                raise Erro(f"campo '{nome}' com tipo ou origem desconhecidos")
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Erro(f"não foi possível ler {Path(arquivo).name}: {type(e).__name__}: {e}")
    return bp


def escolher(bp: dict, pedido: str | None) -> list[dict]:
    """As estruturas pedidas (padrão: as de estado 'now'), mais as que elas exigem, na ordem do arquivo."""
    por_id = {e["id"]: e for e in bp["structures"]}
    if pedido:
        ids = [x.strip() for x in pedido.split(",") if x.strip()]
        ruins = [x for x in ids if x not in por_id]
        if ruins or not ids:
            raise Erro(f"estrutura desconhecida: {', '.join(ruins) or '(vazio)'}. Existem: {', '.join(por_id)}")
    else:
        ids = [e["id"] for e in bp["structures"] if e.get("state") == "now"]
    fila, dentro = list(ids), set()
    while fila:
        x = fila.pop()
        if x not in dentro:
            dentro.add(x)
            fila += [r for r in por_id[x].get("requires", []) if r in por_id]
    return [dict(e, pedida=e["id"] in ids) for e in bp["structures"] if e["id"] in dentro]


def ler_campos(arquivo: str | None, owner: str | None, numero: str | None) -> list[dict]:
    """Os campos do Project: de um arquivo salvo, ou ao vivo pelo gh. Formato: {"fields": [{"name", "options"?}]}."""
    if arquivo:
        dados = json.loads(Path(arquivo).read_text(encoding="utf-8"))
    else:   # o padrão do gh são 30 campos; um Project aceita mais do que isso
        dados = json.loads(gh("project", "field-list", str(numero), "--owner", owner, "--format", "json", "--limit", "100"))
    campos = dados.get("fields") if isinstance(dados, dict) else dados
    if not isinstance(campos, list) or not all(isinstance(c, dict) and c.get("name") for c in campos):
        raise ValueError("a lista de campos não tem o formato de 'gh project field-list --format json'")
    return campos


# ---------- proposta ----------
def comparar(bp: dict, estruturas: list[dict], campos: list[dict]) -> list[dict]:
    """Uma linha por campo usado pelas estruturas: criar, ok, divergente ou falta."""
    existentes = {chave(c["name"]): c for c in campos}
    linhas = []
    for nome, d in bp["fields"].items():
        usam = [e["id"] for e in estruturas if nome in e["fields"]]
        if not usam:
            continue
        atual, opcoes = existentes.get(chave(nome)), d.get("options") or []
        estado, detalhe = "ok", ""
        if atual is None:
            if d["type"] not in CRIAVEIS:
                estado, detalhe = "falta", "campo de iteração: crie na interface (o gh project não cria esse tipo)"
            elif d["origin"] == "planning":
                estado = "criar"
            else:
                estado, detalhe = "falta", f"origem {d['origin']}: {DE_ONDE[d['origin']]}"
        elif d["type"] == "SINGLE_SELECT":   # só a seleção única é conferida: os nomes de tipo do gh não foram verificados
            tem = [o.get("name", "") if isinstance(o, dict) else str(o) for o in atual.get("options") or []]
            faltam = [o for o in opcoes if chave(o) not in {chave(x) for x in tem}]
            sobram = [x for x in tem if chave(x) not in {chave(o) for o in opcoes}]
            if not tem:
                estado, detalhe = "divergente", "o campo existe, mas sem opções: não é de seleção única"
            elif faltam or sobram:
                estado = "divergente"
                detalhe = "; ".join(p for p in ("faltam as opções: " + ", ".join(faltam) if faltam else "",
                                                "sobram: " + ", ".join(sobram) if sobram else "") if p)
        linhas.append({"campo": nome, "estado": estado, "tipo": d["type"], "origem": d["origin"], "opcoes": opcoes,
                       "detalhe": detalhe, "estruturas": usam})
    return linhas


def views(estruturas: list[dict]) -> list[dict]:
    return [dict(v, estrutura=e["id"]) for e in estruturas for v in e.get("views", [])]


def passos(estruturas: list[dict]) -> list[dict]:
    return [{"estrutura": e["id"], "passo": p} for e in estruturas for p in e.get("manual", [])]


def txt_campo(l: dict) -> str:
    tipo = l["tipo"] + (": " + ", ".join(l["opcoes"]) if l["opcoes"] else "")
    if l["estado"] == "ok":
        return f"  ok: {l['campo']}"
    if l["estado"] == "criar":
        return f"  criar: {l['campo']} ({tipo}), para {', '.join(l['estruturas'])}"
    if l["estado"] == "falta":
        return f"  falta: {l['campo']} ({tipo}; {l['detalhe']})"
    return f"  divergente: {l['campo']} ({l['detalhe']})"


def txt_manual(estruturas: list[dict]) -> list[str]:
    linhas = ["Views, criadas à mão na interface (o gh project não tem comando de view, e este script não lê as views que já existem):"]
    for v in views(estruturas):
        partes = [LAYOUT.get(v["layout"], v["layout"]), f"filtro `{v['filter']}`"]
        partes += [f"{rotulo} {v[campo]}" for campo, rotulo in (("group_by", "agrupar por"), ("columns_by", "colunas por"),
                                                                 ("sort_by", "ordenar por")) if v.get(campo)]
        if v.get("visible_fields"):
            partes.append("campos visíveis: " + ", ".join(v["visible_fields"]))
        linhas.append(f"  - {v['name']} ({v['estrutura']}, {'obrigatória' if v.get('required') else 'opcional'}): " + "; ".join(partes))
        if v.get("unverified"):
            linhas.append("      não conferido no GitHub: " + "; ".join(v["unverified"]))
    if len(linhas) == 1:
        linhas.append("  (nenhuma)")
    linhas += ["", "Passos manuais:"]
    feitos = passos(estruturas)
    linhas += [f"  - {p['estrutura']}: {p['passo']}" for p in feitos] or ["  (nenhum)"]
    return linhas


def txt_proposta(estruturas: list[dict], linhas: list[dict], fonte: str) -> str:
    n = {e: sum(1 for l in linhas if l["estado"] == e) for e in ("ok", "criar", "divergente", "falta")}
    out = ["Proposta de configuração do planejamento (nada foi alterado)", f"Campos lidos de: {fonte}",
           "Estruturas: " + ", ".join(e["id"] + ("" if e["pedida"] else " (exigida)") for e in estruturas), "",
           f"Campos: {n['ok']} ok, {n['criar']} a criar, {n['divergente']} divergente(s), {n['falta']} em falta"]
    out += [txt_campo(l) for l in linhas]
    if n["divergente"]:
        out.append("  O script não edita opções: ajuste na interface. Trocar a lista de opções de um campo pode limpar valores já gravados.")
    out += [""] + txt_manual(estruturas) + ["", AUTORIZACAO]
    if n["criar"]:
        out.append("Depois de autorizado, os campos marcados 'criar' são criados por: "
                   "python setup_planning.py --owner <dono> --projeto <número> --aplicar")
    out.append("Nada aqui foi testado contra o GitHub real: confira o resultado no primeiro uso.")
    return "\n".join(out)


def txt_lista(bp: dict) -> str:
    out = [f"Estruturas de {ESTRUTURAS.name} (versão {bp.get('version')}). Sem --estrutura valem as de estado 'agora'."]
    for e in bp["structures"]:
        nomes = [v["name"] + (" (obrigatória)" if v.get("required") else "") for v in e.get("views", [])]
        cards = ", ".join(e.get("kinds", [])) + (f" (prefixos {', '.join(e['prefixes'])})" if e.get("prefixes") else "")
        out += ["", f"{e['id']} ({ESTADO.get(e.get('state'), e.get('state'))})", f"  Para quê: {e.get('purpose', '')}"]
        for rotulo, valor, vazio in (("Espelha os modelos do GitHub", ", ".join(e.get("mirrors", [])), "nenhum"), ("Cards", cards, "nenhum"),
                                     ("Campos", ", ".join(e.get("fields", [])), "nenhum"), ("Views", ", ".join(nomes), "nenhuma"),
                                     ("Ações", ", ".join("/" + a for a in e.get("actions", [])), "nenhuma"),
                                     ("Regras P", ", ".join(e.get("rules", [])), "nenhuma"),
                                     ("Exige", ", ".join(e.get("requires", [])), "nenhuma outra estrutura")):
            out.append(f"  {rotulo}: {valor or vazio}")
    modelos = bp.get("github_templates", [])
    cobertos = [m for m in modelos if any(m in e.get("mirrors", []) for e in bp["structures"])]
    out += ["", f"Modelos do GitHub Projects espelhados: {len(cobertos)} de {len(modelos)}"
            + ("" if len(cobertos) == len(modelos) else " (sem estrutura: " + ", ".join(m for m in modelos if m not in cobertos) + ")")]
    return "\n".join(out)


def aplicar(linhas: list[dict], owner: str, numero: str) -> list[str]:
    """Cria os campos marcados 'criar' (origem planning, tipos que o gh aceita). Não mexe em mais nada."""
    feitos = []
    for l in linhas:
        if l["estado"] != "criar" or l["origem"] != "planning" or l["tipo"] not in CRIAVEIS:
            continue
        args = ["project", "field-create", str(numero), "--owner", owner, "--name", l["campo"], "--data-type", l["tipo"]]
        if l["tipo"] == "SINGLE_SELECT":
            if any("," in o for o in l["opcoes"]):   # o gh recebe as opções separadas por vírgula
                raise RuntimeError(f"opção com vírgula no campo {l['campo']}: crie o campo na interface")
            args += ["--single-select-options", ",".join(l["opcoes"])]
        gh(*args)
        l["estado"] = "ok"
        feitos.append(f"criado: {l['campo']}")
    return feitos


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--listar", action="store_true", help="lista as estruturas de blueprints.json e sai")
    ap.add_argument("--campos", help="saída salva de 'gh project field-list N --owner DONO --format json'")
    ap.add_argument("--owner")
    ap.add_argument("--projeto", help="número do Project")
    ap.add_argument("--estrutura", help="ids separados por vírgula (padrão: todas as de estado 'now')")
    ap.add_argument("--aplicar", action="store_true", help="cria os campos de planejamento que faltam (só com --owner e --projeto)")
    ap.add_argument("--checklist", action="store_true", help="imprime só as views e os passos manuais")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    vivo = bool(a.owner and a.projeto)
    try:
        bp = ler_estruturas()
        if a.listar:
            print(json.dumps(bp["structures"], ensure_ascii=False, indent=2) if a.json else txt_lista(bp))
            return 0
        estruturas = escolher(bp, a.estrutura)
        if a.aplicar and (a.campos or not vivo or a.checklist):
            raise Erro("--aplicar exige leitura ao vivo (--owner e --projeto), sem --campos e sem --checklist")
        if a.checklist:
            if a.json:
                print(json.dumps({"estruturas": [e["id"] for e in estruturas], "views": views(estruturas), "manual": passos(estruturas)},
                                 ensure_ascii=False, indent=2))
            else:
                print("\n".join(txt_manual(estruturas)))
            return 0
        if not a.campos and not vivo:
            raise Erro("informe --campos ARQUIVO ou --owner e --projeto (ou use --listar ou --checklist)")
        linhas = comparar(bp, estruturas, ler_campos(a.campos, a.owner, a.projeto))
    except Exception as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    fonte = f"arquivo {a.campos}" if a.campos else f"Project {a.projeto} de {a.owner}, pelo gh"
    proposta = txt_proposta(estruturas, linhas, fonte)   # o estado de antes de aplicar
    feitos, falha = [], ""
    if a.aplicar:
        try:
            feitos = aplicar(linhas, a.owner, a.projeto)
        except Exception as e:
            falha = f"erro: o gh falhou ao criar um campo: {e}"
    pendente = any(l["estado"] != "ok" for l in linhas)
    if a.json:
        print(json.dumps({"estruturas": [e["id"] for e in estruturas], "campos": linhas, "views": views(estruturas),
                          "manual": passos(estruturas), "aplicado": feitos, "pendente": pendente}, ensure_ascii=False, indent=2))
    else:
        print(proposta)
        for f in feitos:
            print(f)
    if falha:
        print(falha, file=sys.stderr)
        return 2
    return 1 if pendente else 0


if __name__ == "__main__":
    sys.exit(main())
