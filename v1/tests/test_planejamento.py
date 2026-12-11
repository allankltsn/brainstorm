"""Testes da camada de planejamento da v1: natureza dos cards, regras P, modelos de card e quadro de exemplo.

Rode com: python3 -m unittest discover -s tests            (ou: python3 -m unittest tests.test_planejamento)
Tudo offline e por arquivo: nenhum teste chama o gh nem a rede. A leitura ao vivo é exercitada com um gh simulado,
cujo formato de saída é uma suposição ainda não conferida contra o GitHub real.
Este arquivo não depende do test_v1.py nem do checkout do guilda.
"""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

V1 = Path(__file__).resolve().parents[1]
KANBAN = V1 / "overlay" / "integrations" / "kanban"
PLANO = V1 / "overlay" / "integrations" / "planning"
MODELOS = V1 / "overlay" / "core" / "templates"
AUDITOR = KANBAN / "audit_board.py"
REGRAS = PLANO / "planning_rules.py"
SETUP = PLANO / "setup_planning.py"
RESUMO = PLANO / "plan_digest.py"
ESTRUTURAS = PLANO / "blueprints.json"
EXEMPLO = KANBAN / "example-board.json"
EXEMPLO_PLANO = PLANO / "example-planning.json"
MODELO_IDEIA = MODELOS / "idea-card.md"
MODELO_ROTEIRO = MODELOS / "epic-card.md"
MODELO_CICLO = MODELOS / "cycle-card.md"
MODELO_RITUAL = MODELOS / "planning-session.md"
MODELO_LANCAMENTO = MODELOS / "release-card.md"


def carregar(nome, caminho):
    """Carrega um módulo pelo caminho sem deixar __pycache__ ao lado dele."""
    antes = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(nome, caminho)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.dont_write_bytecode = antes


ab = carregar("audit_board", AUDITOR)
AGORA = ab.hora("2026-11-16T00:00:00Z")
ENTREGA = {"K-05", "K-08", "K-09", "K-10", "K-11", "K-12", "K-13", "K-14", "K-16", "K-17", "K-18", "K-19", "K-24", "K-25"}
SECOES_DO_RESUMO = ("precisa", "ideias", "roteiro", "ciclo", "lancamentos", "areas", "triagem", "fluxo")
REGRAS_P = {"P-01", "P-02", "P-03", "P-04", "P-05", "P-10", "P-11", "P-20", "P-21", "P-22", "P-23", "P-24", "P-25", "P-26",
            "P-27", "P-28", "P-30", "P-31", "P-32", "P-33", "P-34", "P-40", "P-41", "P-42", "P-50", "P-51", "P-60", "P-61",
            "P-62"}

# relatório do quadro de entrega de exemplo, como o auditor o imprimia antes da camada de planejamento (--agora 2026-11-16)
RELATORIO_KANBAN = """\
Quadro auditado: 7 cards, 12 erro(s), 3 aviso(s), 2 correção(ões) mecânica(s) possível(is).

Cobrar de: backend
  [erro] K-15 exemplo/hub#19 [S-019] Notificações push
          blocked sem: motivo, quem destrava, status anterior
  [aviso] K-24 exemplo/hub#19 [S-019] Notificações push
          parado em blocked há 350 h (limite 168 h)

Cobrar de: be-2
  [erro] K-22 exemplo/hub#18 [S-018] Pagamento da mensalidade
          transição inválida in-progress -> completed em 2026-11-12T10:00:00Z

Cobrar de: frontend-senior
  [erro] K-13 exemplo/hub#16 [S-016] Perfil do aluno
          in-review sem evidência registrada

Cobrar de: principal
  [erro] K-11 exemplo/hub#17 [S-017] Agendar treino
          in-progress sem o campo Agent preenchido
  [erro] K-12 exemplo/hub#17 [S-017] Agendar treino
          seção Staffing vazia (função, fonte, agente e tier)
  [erro] K-21 exemplo/hub#17 [S-017] Agendar treino
          nenhum 'LOG STATUS' nos comentários: as mudanças de status não foram registradas
  [erro] K-16 exemplo/hub#18 [S-018] Pagamento da mensalidade
          completed sem gate aprovado: security, privacy
  [erro] K-19 exemplo/hub#18 [S-018] Pagamento da mensalidade
          completed com Definition of Done incompleta (3/5)
  [erro] K-23 exemplo/hub#18 [S-018] Pagamento da mensalidade
          completed movido por 'be-2': só o principal move para completed

Cobrar de: product-owner
  [erro] K-08 exemplo/hub#17 [S-017] Agendar treino
          saiu de open com Definition of Ready incompleta (2/5)
  [erro] K-02 exemplo/hub#20 melhorar o login
          título fora do formato '[S-014] Título curto'
  [erro] K-06 exemplo/hub#20 melhorar o login
          Resumo sem: Por quê, Agora, Falta

Cobrar de: scrum-master
  [aviso] K-03 exemplo/hub#16 [S-016] Perfil do aluno
          campo Etapa é 'Em andamento', deveria ser 'Em validação' (correção mecânica)
  [aviso] K-05 exemplo/hub#16 [S-016] Perfil do aluno
          campo Gates é 'vazio', a tabela diz 'R… S… P… Q…' (correção mecânica)"""


def novo(titulo, status, corpo="", log=None, **kw):
    """Card mínimo, com os campos derivados já certos."""
    c = {"repo": "x/y", "number": 1, "title": titulo, "status": status, "etapa": ab.ETAPA.get(status, ""),
         "precisa": "sim" if status in ab.PRECISA else "não", "agent": "", "gates": "",
         "updated_at": "2026-11-15T10:00:00Z", "body": corpo, "log": [] if log is None else log}
    c.update(kw)
    return c


def diario(*estados, quem=None):
    """Linhas LOG STATUS do caminho dado; o aceite é registrado pelo humano."""
    return [f"LOG STATUS | 2026-11-15T09:0{i}:00Z | {quem or ('humano Ana' if para == 'accepted' else 'principal')} | X | {de} -> {para} | x"
            for i, (de, para) in enumerate(zip(estados, estados[1:]))]


def trocar(card, de, para):
    """Troca um trecho do corpo; falha se o trecho não existir uma única vez (mutação que não muda nada não testa nada)."""
    assert card["body"].count(de) == 1, f"{card['body'].count(de)} ocorrência(s) de {de!r}"
    card["body"] = card["body"].replace(de, para)
    return card


def secao(card, titulo, texto):
    """Substitui o conteúdo de uma seção '### Título' do corpo."""
    card["body"], n = re.subn(rf"(### {re.escape(titulo)}\n)(.*?)(?=\n\n### |\n\n</details>)", lambda m: m.group(1) + texto,
                              card["body"], flags=re.S)
    assert n == 1, titulo
    return card


def mover(card, *estados, quem=None):
    """Leva o card pelos estados dados: Status, campos derivados, linha do Resumo e diário."""
    for st in estados:
        card["log"].append(f"LOG STATUS | 2026-11-15T12:00:00Z | {quem or ('humano Ana' if st == 'accepted' else 'principal')} | X "
                           f"| {card['status']} -> {st} | x")
        card["status"] = st
    card["etapa"], card["precisa"] = ab.ETAPA[st], "sim" if st in ab.PRECISA else "não"
    card["body"] = re.sub(r"(\*\*Precisa de você:\*\*) .*", r"\1 " + ("sim: decidir" if st in ab.PRECISA else "não"), card["body"])
    return card


class Planejamento(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dados = json.loads(EXEMPLO_PLANO.read_text(encoding="utf-8"))
        cls.cards, cls.rascunhos = dados["cards"], dados["rascunhos"]
        cls.kanban = json.loads(EXEMPLO.read_text(encoding="utf-8"))["cards"]
        cls.pr = ab.regras_plano()

    def card(self, numero):
        return json.loads(json.dumps(next(c for c in self.cards if c["number"] == numero)))

    def regras(self, card, agora=AGORA, **kw):
        """Audita um card sozinho: (regras, achados, correções)."""
        achados, correcoes = ab.auditar([card], agora, **kw)
        return {a["regra"] for a in achados}, achados, correcoes

    def no_quadro(self, *mudados, agora=AGORA, **plano):
        """Audita o quadro de exemplo com os cards dados no lugar dos originais; devolve {número: regras}, achados."""
        troca = {c["number"]: c for c in mudados}
        cards = [troca.pop(c["number"], c) for c in json.loads(json.dumps(self.cards))] + list(troca.values())
        achados, _ = ab.auditar(cards, agora, plano=plano or None)
        por = {}
        for a in achados:
            por.setdefault(a["card"].split("#")[-1], set()).add(a["regra"])
        return {int(n) if n.isdigit() else n: r for n, r in por.items()}, achados

    def do_card(self, card, **kw):
        """Regras que o card recebe dentro do quadro de exemplo (os filhos e o compromisso são encontrados)."""
        return self.no_quadro(card, **kw)[0].get(card["number"], set())

    # ---------- natureza e convivência com o quadro de entrega ----------
    def test_natureza_pelo_prefixo(self):
        for titulo, nat in (("[I-001] Ideia", "ideia"), ("[E-01] Épico", "roteiro"), ("[D-0] Descoberta", "roteiro"),
                            ("[C-07] Ciclo", "ciclo"), ("[PL-01] Ideação: tema", "ritual"), ("[L-01] Versão 1.4", "lancamento")):
            self.assertEqual(ab.natureza(titulo), nat, titulo)
            self.assertIn(nat, ab.DONO_PLANO)
        for titulo in ("[S-014] História", "[task-3-qa] Tarefa", "[bug-2] Defeito", "[spike-1] Estudo", "melhorar o login",
                       "[IN-01] Iniciativa", "[LL-01] Outro", "[i-001] minúsculo", "", None):
            self.assertEqual(ab.natureza(titulo), "entrega", titulo)
        self.assertEqual(set(ab.ROTULO), {n for n, _ in ab.NATUREZAS} | {"entrega"})
        self.assertEqual(ab.DONO_PLANO["lancamento"], "release")
        self.assertEqual(ab.ROTULO["lancamento"], "Lançamento")

    def test_quadro_kanban_de_exemplo_nao_muda(self):
        cards = json.loads(json.dumps(self.kanban))
        achados, correcoes = ab.auditar(cards, AGORA)
        por_card = {}
        for a in achados:
            por_card.setdefault(a["card"].split("#")[-1], set()).add(a["regra"])
        self.assertEqual(por_card, {"16": {"K-03", "K-05", "K-13"}, "17": {"K-08", "K-11", "K-12", "K-21"},
                                    "18": {"K-16", "K-19", "K-22", "K-23"}, "19": {"K-15", "K-24"}, "20": {"K-02", "K-06"}})
        self.assertEqual((len(achados), len(correcoes)), (15, 2))
        self.assertFalse([a for a in achados if a["regra"].startswith("P-")])
        self.assertTrue({c["campo"] for c in correcoes} <= {"Etapa", "Precisa de você", "Gates"})
        self.assertEqual(ab.relatorio(cards, achados, correcoes), RELATORIO_KANBAN)
        r = subprocess.run([sys.executable, "-B", str(AUDITOR), "--arquivo", str(EXEMPLO), "--agora", "2026-11-16T00:00:00Z"],
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (1, RELATORIO_KANBAN + "\n"))

    def test_cards_de_planejamento_corretos_passam(self):
        por_card, achados = self.no_quadro(rascunhos=self.rascunhos)
        for n in (30, 31, 32, 40, 41, 50, 60):
            self.assertNotIn(n, por_card, f"#{n}: {[a for a in achados if a['card'].endswith('#' + str(n))]}")

    def test_exemplo_de_planejamento_completo(self):
        cards = json.loads(json.dumps(self.cards))
        achados, correcoes = ab.auditar(cards, AGORA, plano={"rascunhos": self.rascunhos})
        por_card = {}
        for a in achados:
            por_card.setdefault(a["card"].split("#")[-1], set()).add(a["regra"])
        self.assertEqual(por_card, {
            "33": {"P-02", "P-04"}, "34": {"P-10", "P-50"}, "35": {"P-01"}, "42": {"P-50"}, "43": {"P-26", "P-27"},
            "45": {"P-04", "P-22"}, "46": {"P-21", "P-24"}, "51": {"P-33", "P-41"}, "61": {"P-60", "P-61"},
            "rascunhos": {"P-03"}})
        self.assertEqual(len(cards), 16)
        erros = [a for a in achados if a["severidade"] == "erro"]
        self.assertEqual((len(achados), len(erros)), (17, 9))
        self.assertEqual({a["regra"] for a in erros}, {"P-01", "P-10", "P-21", "P-26", "P-27", "P-33", "P-41", "P-60", "P-61"})
        self.assertEqual([(c["card"], c["campo"], c["valor"]) for c in correcoes], [("exemplo/hub#33", "Natureza", "Ideia")])
        donos = {a["regra"]: a["responsavel"] for a in achados}
        self.assertEqual(donos["P-10"], "product-owner")
        self.assertEqual(donos["P-26"], "principal")
        self.assertEqual(donos["P-02"], "scrum-master")
        self.assertEqual(donos["P-01"], "backend · be-2")   # quem moveu a ideia para um estado que ela não usa
        self.assertEqual(donos["P-60"], "release")
        self.assertEqual(donos["P-61"], "release")
        self.assertEqual(donos["P-03"], "product-owner")
        sugestao = next(a for a in achados if a["regra"] == "P-50" and a["card"] == "exemplo/hub#42")
        self.assertIn("sugestão pela função backend: Engenharia", sugestao["mensagem"])

    def test_sao_29_regras_p(self):
        fontes = AUDITOR.read_text(encoding="utf-8") + REGRAS.read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r'"(P-\d\d)"', fontes)), REGRAS_P)
        self.assertEqual(len(REGRAS_P), 29)
        self.assertEqual(set(re.findall(r'"(K-\d\d)"', AUDITOR.read_text(encoding="utf-8"))), {f"K-{i:02d}" for i in range(1, 26)})

    def test_epico_nao_recebe_regras_de_entrega(self):
        for st in ab.STATUS:
            c = self.card(40)
            c.update(status=st, etapa=ab.ETAPA[st], precisa="sim" if st in ab.PRECISA else "não", updated_at="2026-01-01T00:00:00Z")
            regras = self.do_card(c)
            self.assertFalse(regras & ENTREGA, f"{st}: {regras}")
        tres = []
        for i in range(3):
            c = self.card(40)
            c["number"] = 100 + i
            tres.append(c)
        achados, _ = ab.auditar(tres, AGORA, wip=2)
        self.assertNotIn("K-25", {a["regra"] for a in achados})
        entregas = []
        for i in range(3):   # o mesmo quadro com três cards de entrega em andamento continua avisando
            c = self.card(42)
            c["number"] = 200 + i
            entregas.append(c)
        achados, _ = ab.auditar(tres + entregas, AGORA, wip=2)
        k25 = [a for a in achados if a["regra"] == "K-25"]
        self.assertEqual(len(k25), 1)
        self.assertEqual(k25[0]["card"], "exemplo/hub#200, exemplo/hub#201, exemplo/hub#202")

    def test_regras_k_neutras_valem_para_o_planejamento(self):
        c = self.card(40)
        c["status"] = "Done"
        self.assertEqual(self.do_card(c), {"K-01"})
        c = self.card(40)
        c["etapa"], c["precisa"] = "A fazer", "sim"
        self.assertEqual(self.do_card(c), {"K-03", "K-04"})
        c = trocar(self.card(40), "**Precisa de você:** não", "**Precisa de você:** sim: decidir")
        self.assertEqual(self.do_card(c), {"K-07"})
        c = trocar(self.card(40), "- **Falta:** Concluir a história 42.\n", "")
        _, achados = self.no_quadro(c)
        k06 = [a for a in achados if a["regra"] == "K-06"]
        self.assertEqual([(a["card"], a["responsavel"]) for a in k06], [("exemplo/hub#40", "product-owner")])
        c = mover(self.card(40), "blocked")
        self.assertEqual(self.do_card(c), {"K-15"})
        secao(c, "Blocked", "Reason: provedor de mensagens fora do ar | Unblocks: humano | Prior status: in-progress")
        self.assertEqual(self.do_card(c), set())
        c = mover(self.card(32), "blocked")   # uma ideia só bloqueia a partir de open ou pending
        c["updated_at"] = "2026-11-15T10:00:00Z"
        secao(c, "Blocked", "Reason: falta saber o preço | Unblocks: humano | Prior status: pending")
        self.assertEqual(self.do_card(c), set())
        secao(c, "Blocked", "Reason: falta saber o preço | Unblocks: humano | Prior status: <status>")
        self.assertEqual(self.do_card(c), {"K-15"})
        c = secao(self.card(30), "Human acceptance", "pending")
        self.assertEqual(self.do_card(c), {"K-20"})
        c = self.card(50)
        c["log"] = ["LOG STATUS | 2026-11-09T09:00:00Z | principal | C-07 | open -> in-progress | x"]
        self.assertEqual(self.do_card(c), {"K-22"})
        c = self.card(50)
        c["log"] = []
        self.assertEqual(self.do_card(c), {"K-21"})

    # ---------- ideias ----------
    def test_ideia_custa_so_o_titulo_e_tem_estados_proprios(self):
        self.assertEqual(self.regras(novo("[I-009] Ideia nova", "open"))[0], set())
        for st in ("in-progress", "in-review", "rejected", "completed", "accepted"):
            regras, achados, _ = self.regras(novo("[I-009] Ideia nova", st))
            self.assertIn("P-01", regras, st)
            self.assertEqual(next(a for a in achados if a["regra"] == "P-01")["responsavel"], "principal")
        c = novo("[I-009] Ideia nova", "in-progress", log=diario("open", "pending", "in-progress", quem="backend · be-2"))
        self.assertEqual(next(a for a in self.regras(c)[1] if a["regra"] == "P-01")["responsavel"], "backend · be-2")
        modelo = MODELO_IDEIA.read_text(encoding="utf-8")
        self.assertEqual(self.regras(novo("[I-009] Ideia nova", "open", modelo))[0], set())
        regras = self.regras(novo("[I-009] Ideia nova", "pending", modelo, diario("open", "pending")))[0]
        self.assertEqual(regras, {"K-06", "P-10"})   # avaliada: precisa do Resumo e da avaliação
        self.assertEqual(self.do_card(self.card(34)), {"P-10", "P-50"})
        c = secao(self.card(34), "Priority basis", "Method: ICE | Inputs: impact=5 confidence=5 ease=5")
        secao(c, "Recommendation", "decline: custo alto para pouco uso")
        c["area"] = "Produto"
        self.assertEqual(self.do_card(c), set())

    def test_ideia_fechada_precisa_da_decisao(self):
        self.assertEqual(self.regras(novo("[I-009] Ideia", "closed", log=diario("open", "closed")))[0], {"P-11"})
        self.assertEqual(self.do_card(self.card(31)), set())
        fechada = "Decided by: Ana | Date: 2026-11-06 | Decision: promote | Decided in: exemplo/hub#30\nPromoted to: exemplo/hub#40"
        c = trocar(self.card(31), fechada, fechada.replace("\nPromoted to: exemplo/hub#40", ""))
        regras, achados, _ = self.regras(c)
        self.assertEqual(regras, {"P-11"})
        self.assertIn("Promoted to", achados[0]["mensagem"])
        self.assertEqual(achados[0]["responsavel"], "principal")
        c = trocar(self.card(31), fechada, "Decided by: Ana | Date: 2026-11-06 | Decision: decline | Decided in: exemplo/hub#30")
        regras, achados, _ = self.regras(c)
        self.assertEqual(regras, {"P-11"})
        self.assertIn("Reason", achados[0]["mensagem"])
        trocar(c, "Decided in: exemplo/hub#30", "Decided in: exemplo/hub#30\nReason: fora do público do produto")
        self.assertEqual(self.regras(c)[0], set())
        c = trocar(self.card(31), fechada, "Decided by: principal | Date: 2026-11-06 | Decision: duplicate")
        self.assertIn("Duplicate of", self.regras(c)[1][0]["mensagem"])
        trocar(c, "Decision: duplicate", "Decision: duplicate\nDuplicate of: #12")
        self.assertEqual(self.regras(c)[0], set())
        c = trocar(self.card(31), "Decision: promote", "Decision: park")   # estacionar não fecha a ideia
        self.assertEqual(self.regras(c)[0], {"P-11"})

    # ---------- roteiro ----------
    def test_item_de_roteiro_por_estado(self):
        modelo = MODELO_ROTEIRO.read_text(encoding="utf-8")
        caminho = ("open", "pending", "in-progress", "in-review", "completed", "accepted")
        esperado = {"open": {"K-06"}, "pending": {"K-06", "P-20", "P-21"},
                    "in-progress": {"K-06", "P-20", "P-21", "P-25"},
                    "completed": {"K-06", "P-20", "P-21", "P-25", "P-27"},
                    "accepted": {"K-06", "K-20", "P-20", "P-21", "P-25", "P-27"}}
        for st, regras in esperado.items():
            c = novo("[E-09] Novo resultado", st, modelo, diario(*caminho[:caminho.index(st) + 1]))
            self.assertEqual(self.regras(c)[0], regras, st)
        c = trocar(self.card(40), " | Checked by: architect · ar-1", "")
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["severidade"], a["responsavel"]) for a in achados if a["card"] == "exemplo/hub#40"],
                         [("P-21", "aviso", "principal")])
        c = trocar(self.card(40), "Decided in: exemplo/hub#30", "Decided in: uma conversa")
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["severidade"]) for a in achados if a["card"] == "exemplo/hub#40"], [("P-21", "erro")])
        c = secao(self.card(43), "Outcome check", "Conferido por po-1 em 2026-11-13: not measured, sem histórico de inadimplência.")
        self.assertEqual(self.do_card(c), {"P-26"})

    def test_hierarquia_pelos_filhos(self):
        self.assertIn("P-26", self.do_card(self.card(43)))
        filho = self.card(46)
        filho["status"] = "accepted"
        self.assertEqual(self.no_quadro(filho)[0][43], {"P-27"})
        filho = self.card(42)
        filho["status"] = "accepted"
        por_card, achados = self.no_quadro(filho)
        self.assertEqual(por_card[40], {"P-28"})
        self.assertEqual(next(a for a in achados if a["regra"] == "P-28" and a["card"].endswith("#40"))["responsavel"], "principal")
        regras, achados, _ = self.regras(self.card(40))   # sozinho: os filhos estão fora do quadro auditado
        self.assertEqual(regras, {"P-05"})
        self.assertIn("exemplo/hub#41, exemplo/hub#42", achados[0]["mensagem"])
        self.assertEqual(achados[0]["responsavel"], "scrum-master")
        c = secao(self.card(40), "Children", "- <owner/repo#N> <title>")
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["responsavel"]) for a in achados if a["card"] == "exemplo/hub#40"], [("P-25", "product-owner")])
        c = secao(self.card(40), "Children", "- #41 [S-041] Lembrete por push\n- #42 [S-042] Lembrete por mensagem")
        self.assertEqual(self.do_card(c), set())   # '#N' sozinho vale para o repositório do card

    def test_horizonte_datas_e_limite_do_agora(self):
        c = self.card(40)
        c["horizonte"] = "Próximo"
        self.assertEqual(self.do_card(c), {"P-22"})
        self.assertIn("P-22", self.do_card(self.card(45)))
        c = self.card(45)
        del c["horizonte"]   # Project sem o campo Horizonte: a estrutura não foi adotada, a regra não vale
        self.assertEqual(self.do_card(c), {"P-04"})
        c = self.card(40)
        c["inicio"] = "2026-12-20"
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["severidade"]) for a in achados if a["card"] == "exemplo/hub#40"], [("P-24", "erro")])
        _, achados = self.no_quadro()
        self.assertEqual([(a["regra"], a["severidade"]) for a in achados if a["card"] == "exemplo/hub#46" and a["regra"] == "P-24"],
                         [("P-24", "aviso")])
        c = self.card(46)
        del c["due"], c["inicio"]
        self.assertEqual(self.do_card(c), {"P-21"})
        self.assertNotIn("P-23", {a["regra"] for a in achados})
        _, achados = self.no_quadro(agora_max=1)
        p23 = [a for a in achados if a["regra"] == "P-23"]
        self.assertEqual([(a["card"], a["responsavel"], a["severidade"]) for a in p23],
                         [("exemplo/hub#40, exemplo/hub#43, exemplo/hub#46", "product-owner", "aviso")])

    # ---------- ciclo e rituais ----------
    def test_ciclo(self):
        self.assertEqual(self.do_card(self.card(50)), set())
        c = secao(self.card(50), "Period", "Period: <YYYY-MM-DD>..<YYYY-MM-DD>")
        _, achados = self.no_quadro(c)
        p31 = [a for a in achados if a["card"] == "exemplo/hub#50"]
        self.assertEqual([(a["regra"], a["responsavel"]) for a in p31], [("P-31", "product-owner")])
        self.assertIn("Period", p31[0]["mensagem"])
        c = secao(self.card(50), "Period", "Period: 2026-11-15..2026-11-09")   # fim antes do início não é período
        self.assertEqual(self.do_card(c), {"P-31"})
        modelo = MODELO_CICLO.read_text(encoding="utf-8")
        regras, achados, _ = self.regras(novo("[C-09] Próximo ciclo", "pending", modelo, diario("open", "pending")))
        self.assertEqual(regras, {"K-06", "P-31"})
        self.assertIn("Period (AAAA-MM-DD..AAAA-MM-DD), Goal, Commitment", next(a for a in achados if a["regra"] == "P-31")["mensagem"])
        self.assertEqual(self.do_card(self.card(50), capacidade=1), {"P-32"})
        self.assertEqual(self.do_card(self.card(50), capacidade=2), set())
        depois = ab.hora("2026-11-18T00:00:00Z")   # o período acabou em 15/11: dois dias de folga, no terceiro avisa
        self.assertEqual(self.do_card(self.card(50), agora=ab.hora("2026-11-17T23:00:00Z")), set())
        self.assertEqual(self.do_card(self.card(50), agora=depois), {"P-34"})
        outro = self.card(50)
        outro.update(number=52, title="[C-08] Ciclo de 16 a 22 de novembro")
        _, achados = self.no_quadro(outro)
        p30 = [a for a in achados if a["regra"] == "P-30"]
        self.assertEqual([(a["card"], a["responsavel"], a["severidade"]) for a in p30],
                         [("exemplo/hub#50, exemplo/hub#52", "principal", "erro")])
        self.assertEqual(self.do_card(self.card(51)), {"P-33", "P-41"})
        c = secao(self.card(51), "Review", "Aceitos no período: 1. Levados adiante: 1. Rodadas de retrabalho: not measured.")
        self.assertEqual(self.do_card(c), {"P-41"})
        c = secao(self.card(50), "Commitment", "- [ ] exemplo/hub#41 [S-041] Lembrete por push\n- [ ] exemplo/hub#99 [S-099] Fora do quadro")
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["responsavel"]) for a in achados if a["card"] == "exemplo/hub#50"], [("P-05", "scrum-master")])

    def test_decisoes_pedidas_e_resposta_humana(self):
        self.assertIn("P-41", self.do_card(self.card(51)))
        c = trocar(self.card(51), "| Mover para Próximo | | pending |", "| Mover para Próximo | Sim: depende do pagamento | pending |")
        self.assertEqual(self.do_card(c), {"P-33"})
        self.assertEqual(self.do_card(self.card(30)), set())
        c = trocar(self.card(30), "Sim: depende do pagamento recorrente | sim, rever em 2027-02-01 |", "Sim: depende do pagamento recorrente | pending |")
        _, achados = self.no_quadro(c)
        p42 = [a for a in achados if a["card"] == "exemplo/hub#30"]
        self.assertEqual([(a["regra"], a["responsavel"], a["severidade"]) for a in p42], [("P-42", "principal", "erro")])
        self.assertIn("1 de 3", p42[0]["mensagem"])
        c = self.card(30)
        c["log"][-1] = c["log"][-1].replace("humano Ana", "principal")
        self.assertEqual(self.do_card(c), {"K-23"})   # o aceite continua sendo humano
        # a linha de exemplo do modelo não é uma decisão pedida
        modelo = MODELO_CICLO.read_text(encoding="utf-8")
        c = novo("[C-09] Ciclo", "completed", modelo, diario("open", "pending", "in-progress", "in-review", "completed"))
        self.assertEqual(self.regras(c)[0], {"K-06", "P-31", "P-33"})

    def test_ritual(self):
        modelo = MODELO_RITUAL.read_text(encoding="utf-8")
        self.assertEqual(self.regras(novo("[PL-09] Retro: ciclo 7", "open", modelo))[0], {"K-06"})
        regras, achados, _ = self.regras(novo("[PL-09] Retro: ciclo 7", "pending", modelo, diario("open", "pending")))
        self.assertEqual(regras, {"K-06", "P-40"})
        p40 = next(a for a in achados if a["regra"] == "P-40")
        self.assertEqual(p40["responsavel"], "principal")
        for falta in ("Ritual válido", "Goal", "Inputs", "Participants"):
            self.assertIn(falta, p40["mensagem"])
        self.assertEqual(self.do_card(self.card(30)), set())
        c = trocar(self.card(30), "Ritual: ideation", "Ritual: festa")
        self.assertEqual(self.do_card(c), {"P-40"})
        c = secao(self.card(30), "Participants", "| Function | Source (external plugin:agent or canonical role) | Instance |\n|---|---|---|\n| <...> | <...> | <...> |")
        self.assertEqual(self.do_card(c), {"P-40"})
        c = secao(self.card(30), "Outputs", "<cards created or changed, with references>")
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["mensagem"]) for a in achados if a["card"] == "exemplo/hub#30"],
                         [("P-41", "ritual em accepted sem Outputs")])

    # ---------- lançamento (AM-1) ----------
    def test_lancamento_por_estado(self):
        modelo = MODELO_LANCAMENTO.read_text(encoding="utf-8")
        caminho = ("open", "pending", "in-progress", "in-review", "completed", "accepted", "closed")
        esperado = {"open": {"K-06"}, "pending": {"K-06", "P-60"}, "in-progress": {"K-06", "P-25", "P-60"},
                    "completed": {"K-06", "P-25", "P-60", "P-61"},
                    "accepted": {"K-06", "K-20", "P-25", "P-60", "P-61", "P-62"}, "closed": {"K-06", "P-62"}}
        for st, regras in esperado.items():
            c = novo("[L-09] Versão 2.0", st, modelo, diario(*caminho[:caminho.index(st) + 1]))
            self.assertEqual(self.regras(c)[0], regras, st)
        self.assertEqual(self.regras(novo("[L-09] Versão 2.0", "rejected", modelo, diario("open", "pending")))[0] & {"P-01"}, {"P-01"})
        self.assertEqual(self.do_card(self.card(60)), set())
        # P-60: data-alvo (na linha Release ou no campo Due date) e Rollback
        c = trocar(self.card(60), "Target date: 2026-12-01", "Target date: <YYYY-MM-DD>")
        self.assertEqual(self.do_card(c), set())   # o campo Due date vale como data-alvo
        del c["due"]
        _, achados = self.no_quadro(c)
        p60 = [a for a in achados if a["card"] == "exemplo/hub#60"]
        self.assertEqual([(a["regra"], a["responsavel"], a["severidade"]) for a in p60], [("P-60", "release", "erro")])
        self.assertIn("Target date", p60[0]["mensagem"])
        self.assertEqual(self.do_card(self.card(61)), {"P-60", "P-61"})
        # P-61: toda linha da lista com dono e State done ou n/a
        c = secao(self.card(61), "Rollback", "Voltar à versão 1.2 pela loja. Quem faz: release. Sinal: falha ao abrir acima de 1%.")
        self.assertEqual(self.do_card(c), {"P-61"})
        pronto = trocar(c, "| release | pending |", "| release | done |")
        self.assertEqual(self.do_card(pronto), set())
        sem_dono = trocar(json.loads(json.dumps(pronto)), "| Nota de versão | marketing | n/a |", "| Nota de versão | | n/a |")
        self.assertEqual(self.do_card(sem_dono), {"P-61"})
        vazia = secao(json.loads(json.dumps(pronto)), "Go-live checklist", "| Area | Item | Owner | State |\n|---|---|---|---|\n| <Área> | <item> | <owner> | pending |")
        _, achados = self.no_quadro(vazia)
        self.assertEqual([a["mensagem"] for a in achados if a["card"] == "exemplo/hub#61"], ["completed sem nenhuma linha no Go-live checklist"])
        # P-62: a decisão de lançamento é registrada; accepted é o "go" do humano
        aceito = mover(json.loads(json.dumps(pronto)), "accepted")
        secao(aceito, "Human acceptance", "Ana, 2026-11-16, go para a versão 1.3")
        _, achados = self.no_quadro(aceito)
        p62 = [a for a in achados if a["card"] == "exemplo/hub#61"]
        self.assertEqual([(a["regra"], a["responsavel"], a["severidade"]) for a in p62], [("P-62", "principal", "erro")])
        secao(aceito, "Go decision", "Decided by: Ana | Date: 2026-11-16 | Decision: go | Decided in: exemplo/hub#61")
        self.assertEqual(self.do_card(aceito), set())
        recusado = trocar(json.loads(json.dumps(aceito)), "Decision: go", "Decision: no-go")
        self.assertEqual(self.do_card(recusado), {"P-62"})
        principal = json.loads(json.dumps(aceito))
        principal["log"][-1] = principal["log"][-1].replace("humano Ana", "principal")
        self.assertEqual(self.do_card(principal), {"K-23"})
        fechado = mover(json.loads(json.dumps(aceito)), "closed")
        _, achados = self.no_quadro(fechado)
        self.assertEqual([(a["regra"], a["mensagem"].split(": ")[-1]) for a in achados if a["card"] == "exemplo/hub#61"],
                         [("P-62", "Post-release check")])
        secao(fechado, "Post-release check", "Conferido por sre em 2026-11-18: envio de push sem falhas nas primeiras 24 h (docs/evidence/l-02.md).")
        self.assertEqual(self.do_card(fechado), set())
        # abandonado: fechado sem lançar, com a etiqueta e o motivo; não se cobra a decisão de lançamento
        abandonado = mover(self.card(60), "closed")
        self.assertEqual(self.do_card(abandonado), {"P-62"})
        abandonado["labels"] = ["abandonado"]
        self.assertEqual(self.do_card(abandonado), set())

    def test_lancamento_converge_filhos_e_tem_datas(self):
        c = secao(self.card(60), "Children", "- <owner/repo#N> <title>")
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["responsavel"]) for a in achados if a["card"] == "exemplo/hub#60"], [("P-25", "release")])
        c = secao(self.card(61), "Children", "- exemplo/hub#41 [S-041] Lembrete por push\n- exemplo/hub#42 [S-042] Lembrete por mensagem")
        _, achados = self.no_quadro(c)
        p26 = [a for a in achados if a["card"] == "exemplo/hub#61" and a["regra"] == "P-26"]
        self.assertEqual([(a["responsavel"], a["mensagem"]) for a in p26], [("principal", "completed com filho(s) ainda não aceito(s): exemplo/hub#42")])
        filho = self.card(42)
        filho["status"] = "accepted"
        self.assertEqual(self.no_quadro(filho)[0][60], {"P-28"})
        self.assertEqual(self.regras(self.card(60))[0], {"P-05"})
        c = self.card(60)
        c.update(inicio="2026-11-01", due="2026-11-10")
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["severidade"], a["responsavel"]) for a in achados if a["card"] == "exemplo/hub#60"],
                         [("P-24", "aviso", "release")])
        c = self.card(60)
        c["inicio"] = "2026-12-02"
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["severidade"]) for a in achados if a["card"] == "exemplo/hub#60"], [("P-24", "erro")])
        c = self.card(60)
        c["updated_at"] = "2026-11-08T00:00:00Z"   # 8 dias em in-progress: a janela do lançamento é de 7
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["responsavel"]) for a in achados if a["card"] == "exemplo/hub#60"], [("P-04", "release")])
        c["updated_at"] = "2026-11-09T12:00:00Z"
        self.assertEqual(self.do_card(c), set())
        c = self.card(60)
        c["area"] = ""   # o lançamento atravessa as áreas: a Área não é cobrada
        self.assertEqual(self.do_card(c), set())
        c = trocar(self.card(60), "- **Falta:** Concluir a história 42 e a lista de verificação.\n", "")
        _, achados = self.no_quadro(c)
        self.assertEqual([(a["regra"], a["responsavel"]) for a in achados if a["card"] == "exemplo/hub#60"], [("K-06", "release")])

    # ---------- janelas, campos e rascunhos ----------
    def test_janelas_de_parado(self):
        c = novo("[I-009] Ideia", "open", updated_at="2026-10-16T00:00:00Z")   # 31 dias
        regras, achados, _ = self.regras(c)
        self.assertEqual(regras, {"P-04"})
        self.assertEqual(achados[0]["responsavel"], "product-owner")
        c["updated_at"] = "2026-10-18T00:00:00Z"   # 29 dias
        self.assertEqual(self.regras(c)[0], set())
        self.assertEqual(self.do_card(self.card(32)), set())   # estacionada com data futura: isenta, mesmo parada desde julho
        c = trocar(self.card(32), "Revisit on: 2027-02-01", "Revisit on: 2026-11-01")
        regras, achados, _ = self.regras(c)
        self.assertEqual(regras, {"P-04"})
        self.assertIn("2026-11-01", achados[0]["mensagem"])
        c = trocar(self.card(32), "\nRevisit on: 2027-02-01", "")   # sem data: janela de 90 dias
        self.assertEqual(self.regras(c)[0], {"P-04"})
        c["updated_at"] = "2026-09-01T00:00:00Z"   # 76 dias
        self.assertEqual(self.regras(c)[0], set())
        c = self.card(45)
        c["horizonte"] = "Depois"
        self.assertEqual(self.do_card(c), set())   # 59 dias no horizonte Depois (janela de 90)
        c["updated_at"] = "2026-08-16T00:00:00Z"   # 92 dias
        self.assertEqual(self.do_card(c), {"P-04"})
        c["horizonte"] = "Algum dia"
        self.assertEqual(self.do_card(c), set())
        c = self.card(40)
        c["updated_at"] = "2026-01-01T00:00:00Z"
        regras = self.do_card(c)
        self.assertEqual(regras, {"P-04"})   # janela própria, e nunca a K-24 dos cards de entrega
        c = mover(self.card(34), "blocked")
        secao(c, "Blocked", "Reason: falta escolher o público | Unblocks: humano | Prior status: pending")
        c["updated_at"] = "2026-11-08T00:00:00Z"   # 8 dias bloqueada
        self.assertEqual(self.do_card(c), {"P-04", "P-10", "P-50"})
        c = self.card(50)
        del c["updated_at"]   # sem a data de atualização não há como medir
        self.assertEqual(self.do_card(c), set())

    def test_natureza_area_e_prioridade_so_com_o_campo(self):
        sem_campos = json.loads(json.dumps(next(c for c in self.kanban if c["number"] == 15)))
        self.assertEqual(self.regras(sem_campos), (set(), [], []))
        c = dict(sem_campos, natureza="")
        regras, _, correcoes = self.regras(c)
        self.assertEqual(regras, {"P-02"})
        self.assertEqual([(x["campo"], x["valor"]) for x in correcoes], [("Natureza", "Entrega")])
        self.assertEqual(self.regras(dict(sem_campos, natureza="Entrega"))[0], set())
        c = self.card(40)
        c["natureza"] = "Entrega"
        _, achados = self.no_quadro(c)
        self.assertIn(("P-02", "exemplo/hub#40", "scrum-master"), {(a["regra"], a["card"], a["responsavel"]) for a in achados})
        c = dict(sem_campos, area="")
        regras, achados, correcoes = self.regras(c)
        self.assertEqual(regras, {"P-50"})
        self.assertIn("Engenharia", achados[0]["mensagem"])
        self.assertEqual(achados[0]["responsavel"], "product-owner")
        self.assertEqual(correcoes, [])   # Área é conteúdo: sugerida, nunca corrigida
        self.assertEqual(self.regras(dict(sem_campos, area="Engenharia"))[0], set())
        c = self.card(40)
        c["area"] = ""
        self.assertEqual(self.do_card(c), {"P-50"})
        c = novo("[S-099] História nova", "open", priority="", updated_at="2026-11-07T00:00:00Z")   # 9 dias sem triagem
        self.assertEqual(self.regras(c)[0], {"K-06", "P-51"})
        c["updated_at"] = "2026-11-10T00:00:00Z"   # 6 dias
        self.assertEqual(self.regras(c)[0], {"K-06"})
        c.update(updated_at="2026-11-07T00:00:00Z", priority="high")
        self.assertEqual(self.regras(c)[0], {"K-06"})
        del c["priority"]
        self.assertEqual(self.regras(c)[0], {"K-06"})
        c = novo("[bug-7] Erro ao salvar", "open", priority="", area="", updated_at="2026-11-07T00:00:00Z")
        self.assertEqual(self.regras(c)[0], {"K-06", "P-51"})   # em open a Área ainda não é cobrada

    def test_rascunhos_sao_contados(self):
        cards = json.loads(json.dumps(self.cards))
        achados, correcoes = ab.auditar(cards, AGORA, plano={"rascunhos": self.rascunhos})
        p03 = [a for a in achados if a["regra"] == "P-03"]
        self.assertEqual([(a["card"], a["responsavel"], a["severidade"]) for a in p03], [("rascunhos", "product-owner", "aviso")])
        self.assertIn("1 com mais de 14 dias", p03[0]["mensagem"])
        texto = ab.relatorio(cards, achados, correcoes, self.rascunhos)
        self.assertIn("2 rascunho(s) na caixa de entrada (não são cards).", texto)
        recentes = [{"title": "a", "created_at": "2026-11-14T12:00:00Z"}, {"title": "b"}]   # sem data: só entra na contagem
        achados, _ = ab.auditar(json.loads(json.dumps(self.cards)), AGORA, plano={"rascunhos": recentes})
        self.assertNotIn("P-03", {a["regra"] for a in achados})
        achados, _ = ab.auditar(json.loads(json.dumps(self.cards)), AGORA, plano={"rascunhos": recentes, "rascunhos_max": 1})
        self.assertIn("P-03", {a["regra"] for a in achados})
        achados, correcoes = ab.auditar([], AGORA, plano={"rascunhos": recentes})
        self.assertEqual(achados, [])
        self.assertEqual(ab.relatorio([], achados, correcoes, recentes),
                         "Quadro auditado: 0 cards, 0 erro(s), 0 aviso(s), 0 correção(ões) mecânica(s) possível(is).\n"
                         "Planejamento: 0 ideia(s), 0 item(ns) de roteiro, 0 ciclo(s), 0 ritual(is), 0 lançamento(s); "
                         "2 rascunho(s) na caixa de entrada (não são cards).\nNenhuma pendência.")
        r = subprocess.run([sys.executable, "-B", str(AUDITOR), "--arquivo", str(EXEMPLO_PLANO), "--agora", "2026-11-16T00:00:00Z", "--json"],
                           capture_output=True, text=True)
        saida = json.loads(r.stdout)
        self.assertEqual(saida["rascunhos"], 2)
        self.assertEqual(saida["planejamento"], {"ideia": 5, "roteiro": 4, "ciclo": 2, "ritual": 1, "lancamento": 2})
        self.assertEqual(saida["diario_nao_lido"], 0)

    def test_diario_nao_lido_nao_gera_k21(self):
        c = self.card(42)
        c["log"] = None   # comentários não lidos (no modo ao vivo, os cards closed)
        achados, correcoes = ab.auditar([c], AGORA)
        self.assertNotIn("K-21", {a["regra"] for a in achados})
        self.assertIn("Diário não lido em 1 card(s) fechado(s): transições não auditadas.", ab.relatorio([c], achados, correcoes))
        c["log"] = []
        self.assertIn("K-21", self.regras(c)[0])
        c = self.card(31)
        c["log"] = None
        self.assertEqual(self.regras(c)[0], set())
        c = self.card(35)   # sem diário lido, o estado inválido é cobrado do principal
        c["log"] = None
        self.assertEqual([(a["regra"], a["responsavel"]) for a in self.regras(c)[1]], [("P-01", "principal")])

    def test_leitura_ao_vivo_simulada_conta_rascunhos_e_campos(self):
        """O gh é simulado: o formato do item-list é uma suposição, não conferida contra o GitHub real."""
        chamadas = []

        def gh_falso(*args):
            chamadas.append(args)
            if args[:2] == ("project", "view"):
                return json.dumps({"id": "PVT_1"})
            if args[:2] == ("project", "field-list"):
                return json.dumps({"fields": [{"id": "F1", "name": "Status"}, {"id": "F2", "name": "Natureza", "options": []},
                                              {"id": "F3", "name": "Due date"}, {"id": "F4", "name": "Área", "options": []}]})
            if args[:2] == ("project", "item-list"):
                return json.dumps({"items": [
                    {"id": "PVTI_1", "title": "ideia solta", "content": {"type": "DraftIssue", "title": "ideia solta", "body": ""}},
                    {"id": "PVTI_2", "status": "closed", "natureza": "Ideia", "horizonte": "Agora",
                     "content": {"type": "Issue", "number": 31, "repository": "exemplo/hub", "title": "[I-001] Lembrete", "body": ""}},
                    {"id": "PVTI_3", "status": "open", "due date": "2026-12-01", "labels": ["abandonado"],
                     "content": {"type": "Issue", "number": 60, "repository": "exemplo/hub", "title": "[L-01] Versão", "body": ""}},
                    {"id": "PVTI_4", "content": {"type": "PullRequest", "number": 9, "repository": "exemplo/web", "title": "PR"}}]})
            if args[:2] == ("issue", "view"):
                return json.dumps({"comments": [{"body": "um comentário"}], "updatedAt": "2026-11-15T10:00:00Z"})
            raise AssertionError(args)

        original, ab.gh = ab.gh, gh_falso
        try:
            cards, meta = ab.ler_gh("exemplo", "1", 500)
        finally:
            ab.gh = original
        self.assertEqual(meta["rascunhos"], [{"item_id": "PVTI_1", "title": "ideia solta"}])
        self.assertEqual([c["number"] for c in cards], [31, 60])
        fechado, aberto = cards
        self.assertIsNone(fechado["log"])   # card closed: comentários não são lidos
        self.assertEqual(aberto["log"], ["um comentário"])
        self.assertEqual(len([a for a in chamadas if a[:2] == ("issue", "view")]), 1)
        self.assertEqual((fechado["natureza"], fechado["due"], fechado["area"]), ("Ideia", "", ""))
        self.assertEqual((aberto["natureza"], aberto["due"], aberto["labels"]), ("", "2026-12-01", ["abandonado"]))
        for campo in ("horizonte", "priority", "inicio", "type"):   # o Project simulado não tem esses campos
            self.assertNotIn(campo, fechado)
        achados, correcoes = ab.auditar(cards, AGORA, plano={"rascunhos": meta["rascunhos"]})
        self.assertNotIn("K-21", {a["regra"] for a in achados})
        self.assertEqual([(c["card"], c["item_id"], c["campo"], c["valor"]) for c in correcoes if c["campo"] == "Natureza"],
                         [("exemplo/hub#60", "PVTI_3", "Natureza", "Lançamento")])
        texto = ab.relatorio(cards, achados, correcoes, meta)
        self.assertIn("1 ideia(s), 0 item(ns) de roteiro, 0 ciclo(s), 0 ritual(is), 1 lançamento(s); 1 rascunho(s)", texto)
        self.assertIn("Diário não lido em 1 card(s) fechado(s)", texto)

    # ---------- modelos ----------
    def test_modelos_de_planejamento_sao_reconhecidos(self):
        esperado = {
            MODELO_IDEIA: ("origin", "problem", "evidenceandassumptions", "prioritybasis", "recommendation", "decision", "blocked"),
            MODELO_ROTEIRO: ("outcome", "successmetric", "scope", "dependenciesandrisks", "children", "roadmapdecision",
                             "outcomecheck", "blocked", "humanacceptance"),
            MODELO_CICLO: ("period", "goal", "commitment", "review", "retro", "decisionsrequested", "blocked", "humanacceptance"),
            MODELO_RITUAL: ("session", "goal", "inputs", "participants", "contributions", "outputs", "decisionsrequested",
                            "blocked", "humanacceptance"),
            MODELO_LANCAMENTO: ("release", "children", "golivechecklist", "rollback", "godecision", "postreleasecheck",
                                "blocked", "humanacceptance"),
        }
        tabelas = {"period", "decisionsrequested", "participants", "contributions", "golivechecklist"}   # lidas por leitor próprio
        pr = self.pr
        for arquivo, nomes in esperado.items():
            corpo = arquivo.read_text(encoding="utf-8")
            s = ab.secoes(corpo)
            self.assertEqual(tuple(s), ("resumo",) + nomes, arquivo.name)
            for nome in nomes:
                if nome not in tabelas:
                    self.assertFalse(ab.preenchido(s[nome]), f"{arquivo.name}: {nome}")
            self.assertEqual(len(re.findall(r"^- \*\*(?:O quê|Por quê|Agora|Falta|Precisa de você):\*\* <[^>]+>$", corpo, re.M)), 5, arquivo.name)
            self.assertIsNone(pr.periodo(s.get("period", "")))
            self.assertEqual(pr.decisoes(ab, s), [])
            self.assertEqual(pr.participantes(ab, s), [])
            self.assertEqual(pr.checklist(ab, s), [])
            self.assertEqual(pr.refs(s.get("children", "") + s.get("commitment", ""), "x/y"), [])
            for secao_, rotulos in (("decision", ("Decided by", "Date", "Decision", "Decided in", "Promoted to", "Duplicate of", "Reason", "Revisit on")),
                                    ("roadmapdecision", ("Decided by", "Date", "Decided in", "Checked by")),
                                    ("godecision", ("Decided by", "Date", "Decision", "Decided in")),
                                    ("release", ("Version", "Target date", "Kind")), ("session", ("Ritual", "Topic"))):
                for r in rotulos:
                    self.assertEqual(pr.rotulo(ab, s.get(secao_, ""), r), "", f"{arquivo.name}: {secao_}/{r}")
        aviso = MODELO_LANCAMENTO.read_text(encoding="utf-8")
        self.assertIn("`accepted` records the go decision only", aviso)   # o card não autoriza publicar nem implantar

    def test_leitores_do_corpo(self):
        pr = self.pr
        self.assertEqual(pr.refs("ver exemplo/hub#41, #42 e exemplo/hub#41; https://github.com/exemplo/hub/issues/50#issuecomment-1", "a/b"),
                         ["exemplo/hub#41", "a/b#42"])
        linha = "Decided by: Ana | Date: 2026-11-06 | Decision: <go | no-go> | Decided in: exemplo/hub#30\nPromoted to: #40"
        self.assertEqual([pr.rotulo(ab, linha, n) for n in ("Decided by", "Date", "Decision", "Decided in", "Promoted to", "Reason")],
                         ["Ana", "2026-11-06", "", "exemplo/hub#30", "#40", ""])
        self.assertEqual(pr.rotulo(ab, "Decided in:\nPromoted to: #40", "Decided in"), "")   # o valor não atravessa a linha
        self.assertEqual(pr.periodo("Period: 2026-11-09..2026-11-15"), (pr.data("2026-11-09"), pr.data("2026-11-15")))
        self.assertIsNone(pr.periodo("Period: 2026-11-15..2026-11-09"))
        self.assertIsNone(pr.data("amanhã"))
        linhas = pr.tabela(ab, "| # | Item | Human decision |\n|---|---|---|\n| 1 | exemplo/hub#45 | pending |\n| 2 | <...> | sim |")
        self.assertEqual(linhas, [{"": "1", "item": "exemplo/hub#45", "humandecision": "pending"}, {"": "2", "item": "", "humandecision": "sim"}])
        s = ab.secoes(self.card(61)["body"])
        self.assertEqual([(l["area"], l["ok"]) for l in pr.checklist(ab, s)], [("Engenharia", True), ("Operação", False), ("Marketing", True)])
        self.assertEqual(pr.alvo(ab, {"due": ""}, s), pr.data("2026-11-17"))
        self.assertEqual(pr.alvo(ab, {"due": "2026-11-20"}, s), pr.data("2026-11-20"))
        self.assertEqual(pr.areas()["backend"], "Engenharia")
        dados = json.loads((PLANO / "areas.json").read_text(encoding="utf-8"))
        self.assertTrue(set(dados["roles"].values()) <= set(dados["areas"]))
        self.assertEqual(set(dados["areas"]) - set(dados["roles"].values()), set(dados["without_role"]))

    # ---------- linha de comando e carga das regras ----------
    def test_linha_de_comando_do_planejamento(self):
        base = [sys.executable, "-B", str(AUDITOR), "--arquivo", str(EXEMPLO_PLANO), "--agora", "2026-11-16T00:00:00Z"]
        r = subprocess.run(base, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        linhas = r.stdout.split("\n")
        self.assertEqual(linhas[0], "Quadro auditado: 16 cards, 9 erro(s), 8 aviso(s), 1 correção(ões) mecânica(s) possível(is).")
        self.assertEqual(linhas[1], "Planejamento: 5 ideia(s), 4 item(ns) de roteiro, 2 ciclo(s), 1 ritual(is), 2 lançamento(s); "
                                    "2 rascunho(s) na caixa de entrada (não são cards).")
        for dono in ("backend · be-2", "principal", "product-owner", "release", "scrum-master"):
            self.assertIn(f"\nCobrar de: {dono}\n", r.stdout)
        self.assertIn("  [aviso] P-03 rascunhos\n", r.stdout)
        r = subprocess.run(base + ["--json"], capture_output=True, text=True)
        saida = json.loads(r.stdout)
        self.assertEqual(saida["cards"], 16)
        self.assertEqual(set(saida), {"cards", "achados", "correcoes", "aplicado", "planejamento", "rascunhos", "diario_nao_lido"})
        self.assertNotIn("P-32", r.stdout)
        r = subprocess.run(base + ["--json", "--capacidade", "1", "--agora-max", "1", "--rascunhos-max", "1"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertTrue({"P-32", "P-23", "P-03"} <= {a["regra"] for a in json.loads(r.stdout)["achados"]})
        r = subprocess.run(base + ["--aplicar"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)   # aplicar exige leitura ao vivo
        r = subprocess.run([sys.executable, "-B", str(AUDITOR), "--arquivo", str(EXEMPLO), "--agora", "2026-11-16T00:00:00Z"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Planejamento:", r.stdout)
        self.assertNotIn("P-", r.stdout)

    def test_auditor_funciona_sem_as_regras_de_planejamento(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "integrations" / "kanban"
            destino.mkdir(parents=True)
            shutil.copy(AUDITOR, destino / "audit_board.py")
            so = carregar("audit_board_sozinho", destino / "audit_board.py")
            self.assertIsNone(so.regras_plano())
            achados, correcoes = so.auditar(json.loads(json.dumps(self.cards)), AGORA, plano={"rascunhos": self.rascunhos})
            p05 = [a for a in achados if a["regra"] == "P-05"]
            self.assertEqual(len(p05), 14)   # os 14 cards de planejamento do exemplo; os 2 de entrega seguem auditados
            self.assertEqual({a["responsavel"] for a in p05}, {"scrum-master"})
            self.assertIn("não auditado", p05[0]["mensagem"])
            self.assertEqual({a["regra"] for a in achados}, {"P-02", "P-05"})
            self.assertEqual([(c["card"], c["campo"]) for c in correcoes], [("exemplo/hub#33", "Natureza")])
            com = ab.auditar(json.loads(json.dumps(self.kanban)), AGORA)
            sem = so.auditar(json.loads(json.dumps(self.kanban)), AGORA)
            self.assertEqual(sem, com)
            r = subprocess.run([sys.executable, str(destino / "audit_board.py"), "--arquivo", str(EXEMPLO_PLANO), "--agora", "2026-11-16T00:00:00Z"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)   # só avisos: nada foi auditado no planejamento, e o relatório diz isso
            self.assertIn("card de planejamento não auditado: falta integrations/planning/planning_rules.py", r.stdout)

    def test_regras_ilegiveis_nao_derrubam_o_auditor(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "integrations"
            (base / "kanban").mkdir(parents=True)
            (base / "planning").mkdir()
            shutil.copy(AUDITOR, base / "kanban" / "audit_board.py")
            (base / "planning" / "planning_rules.py").write_text("isto não é python\n", encoding="utf-8")
            so = carregar("audit_board_quebrado", base / "kanban" / "audit_board.py")
            achados, _ = so.auditar([self.card(40), self.card(42)], AGORA)
            self.assertEqual([(a["regra"], a["card"]) for a in achados], [("P-05", "exemplo/hub#40")])
            self.assertIn("não pôde ser carregado", achados[0]["mensagem"])

    def test_carregar_as_regras_nao_deixa_pycache(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "integrations"
            (base / "kanban").mkdir(parents=True)
            (base / "planning").mkdir()
            shutil.copy(AUDITOR, base / "kanban" / "audit_board.py")
            shutil.copy(REGRAS, base / "planning" / "planning_rules.py")
            shutil.copy(PLANO / "areas.json", base / "planning" / "areas.json")
            r = subprocess.run([sys.executable, str(base / "kanban" / "audit_board.py"), "--arquivo", str(EXEMPLO_PLANO),
                                "--agora", "2026-11-16T00:00:00Z"], capture_output=True, text=True,
                               env={"PATH": "/usr/bin:/bin:/usr/local/bin"})   # sem PYTHONDONTWRITEBYTECODE herdado
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("P-60", r.stdout)   # as regras foram mesmo carregadas
            self.assertEqual([str(p.relative_to(tmp)) for p in Path(tmp).rglob("__pycache__")], [])
        antes = sys.dont_write_bytecode
        try:
            sys.dont_write_bytecode = False
            self.assertIsNotNone(ab.regras_plano())
            self.assertFalse(sys.dont_write_bytecode)   # o auditor devolve a configuração como encontrou
        finally:
            sys.dont_write_bytecode = antes

    # ---------- estruturas (blueprints.json), proposta de configuração e resumo ----------
    def rodar(self, script, *args):
        return subprocess.run([sys.executable, "-B", str(script), *args], capture_output=True, text=True)

    def campos_do_project(self, sem=(), trocar_opcoes=None):
        """Lista de campos no formato de 'gh project field-list --format json', com tudo o que as estruturas de agora usam."""
        bp = json.loads(ESTRUTURAS.read_text(encoding="utf-8"))
        usados = [n for n in bp["fields"] if any(n in e["fields"] for e in bp["structures"] if e["state"] == "now")]
        campos = []
        for i, nome in enumerate(usados):
            if nome in sem:
                continue
            campo = {"id": f"PVTF_{i}", "name": nome}
            opcoes = (trocar_opcoes or {}).get(nome, bp["fields"][nome].get("options"))
            if opcoes:
                campo["options"] = [{"id": f"o{i}{j}", "name": o} for j, o in enumerate(opcoes)]
            campos.append(campo)
        return {"fields": campos, "totalCount": len(campos)}

    def test_blueprints_e_areas_sao_validos(self):
        bp = json.loads(ESTRUTURAS.read_text(encoding="utf-8"))
        campos, estruturas = bp["fields"], bp["structures"]
        ids = [e["id"] for e in estruturas]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids, ["delivery", "ideas", "roadmap", "areas", "cycle", "triage", "release", "portfolio"])
        self.assertEqual([e["id"] for e in estruturas if e["state"] == "later"], ["portfolio"])   # AM-1: release é de agora
        for nome, d in campos.items():
            self.assertIn(d["type"], ("TEXT", "NUMBER", "DATE", "SINGLE_SELECT", "ITERATION"), nome)
            self.assertIn(d["origin"], ("guilda", "kanban", "planning"), nome)
            self.assertIsInstance(d["derived"], bool, nome)
            self.assertEqual(bool(d.get("options")), d["type"] == "SINGLE_SELECT", nome)
        self.assertEqual({n for n, d in campos.items() if d["origin"] == "planning"}, {"Natureza", "Horizonte", "Área", "Início"})
        self.assertEqual({n for n, d in campos.items() if d["derived"]}, {"Etapa", "Precisa de você", "Gates", "Natureza"})
        acoes = {a["id"] for a in json.loads((V1 / "overlay" / "catalog-additions.json").read_text(encoding="utf-8"))["actions"]}
        naturezas = {n for n, _ in ab.NATUREZAS} | {"entrega", "rascunho"}
        for e in estruturas:
            self.assertIn(e["state"], ("now", "later"), e["id"])
            for nome in e["fields"]:
                self.assertIn(nome, campos, e["id"])
            self.assertTrue(set(e["kinds"]) <= naturezas, e["id"])
            self.assertTrue(set(e["requires"]) <= set(ids) - {e["id"]}, e["id"])
            self.assertTrue(set(e["actions"]) <= acoes, e["id"])
            self.assertTrue(set(e["rules"]) <= REGRAS_P, e["id"])
            self.assertEqual(set(e["owners"]), {"content", "audit", "decides"}, e["id"])
            for v in e["views"]:
                self.assertIn(v["layout"], ("table", "board", "roadmap"), v["name"])
                self.assertIsInstance(v["required"], bool, v["name"])
                usados = [v[c] for c in ("group_by", "columns_by", "sort_by") if v[c]] + v["visible_fields"]
                self.assertTrue(set(usados) <= set(campos), v["name"])
                self.assertTrue(v["filter"], v["name"])
        # cada natureza de planejamento pertence a uma estrutura, com os prefixos que o auditor reconhece
        for e in estruturas:
            for prefixo in e["prefixes"]:
                titulo = f"[{prefixo}-1] x"
                self.assertIn(ab.natureza(titulo), e["kinds"], f"{e['id']}: {titulo}")
        cobertas = {kind for e in estruturas for kind in e["kinds"]}
        self.assertTrue({n for n, _ in ab.NATUREZAS} <= cobertas)
        # as opções de Natureza são as do auditor, e as de Horizonte têm janela nas regras
        self.assertEqual(campos["Natureza"]["options"], [ab.ROTULO[n] for n, _ in ab.NATUREZAS] + [ab.ROTULO["entrega"]])
        self.assertEqual([ab.chave(o) for o in campos["Horizonte"]["options"]], list(self.pr.JANELA_HORIZONTE))
        self.assertEqual(campos["Status"]["options"], ab.STATUS)
        self.assertEqual(campos["Etapa"]["options"], list(dict.fromkeys(ab.ETAPA.values())))
        # os oito modelos do GitHub Projects estão todos espelhados, e toda regra P pertence a alguma estrutura
        self.assertEqual(len(bp["github_templates"]), 8)
        espelhados = {m for e in estruturas for m in e["mirrors"]}
        self.assertEqual(espelhados, set(bp["github_templates"]))
        self.assertEqual({r for e in estruturas for r in e["rules"]}, REGRAS_P)
        self.assertEqual(sorted(v["name"] for e in estruturas for v in e["views"] if v["required"]), ["Horizontes", "Ideias", "Quadro"])
        self.assertIn("Bugs", [v["name"] for e in estruturas if e["id"] == "triage" for v in e["views"]])   # AM-2
        areas = json.loads((PLANO / "areas.json").read_text(encoding="utf-8"))
        self.assertEqual(areas["areas"], campos["Área"]["options"])
        self.assertEqual(len(areas["roles"]), 32)

    def test_contrato_leiame_e_dados_falam_das_mesmas_regras(self):
        leiame = (PLANO / "README.md").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"^\| (P-\d\d) \|", leiame, re.M)), REGRAS_P)   # a tabela de regras do README
        self.assertEqual(len(re.findall(r"^\| (P-\d\d) \|", leiame, re.M)), 29)
        contrato = (V1 / "overlay" / "core" / "workflow" / "project-planning.md").read_text(encoding="utf-8")
        for nat, rotulo in ab.ROTULO.items():   # a tabela de naturezas do contrato usa os mesmos nomes do campo
            self.assertRegex(contrato, rf"\| {re.escape(rotulo)} \|", nat)
        self.assertIn("P-01 to P-62", contrato)
        for modelo in ("idea-card.md", "epic-card.md", "cycle-card.md", "planning-session.md", "release-card.md"):
            self.assertIn(modelo, contrato)
            self.assertIn(modelo, leiame)
        perfil = json.loads((V1 / "overlay" / "profiles" / "project-planning.json").read_text(encoding="utf-8"))
        self.assertEqual(perfil["id"], "project-planning")
        for secao_ in SECOES_DO_RESUMO:   # os valores de --secao estão documentados
            self.assertTrue(f"| `{secao_}` |" in leiame, secao_)

    def test_setup_plano_a_partir_de_lista_de_campos(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "campos.json"
            arq.write_text(json.dumps(self.campos_do_project(sem=("Horizonte",))), encoding="utf-8")
            r = self.rodar(SETUP, "--campos", str(arq))
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("  criar: Horizonte (SINGLE_SELECT: Agora, Próximo, Depois, Algum dia)", r.stdout)
            self.assertIn("Campos: 11 ok, 1 a criar, 0 divergente(s), 0 em falta", r.stdout)
            self.assertIn("nada foi alterado", r.stdout)
            self.assertIn("Proposta de configuração: só aplique depois da autorização (workflow/github-projects.md).", r.stdout)
            for view in ("Quadro (delivery, obrigatória)", "Ideias (ideas, obrigatória)", "Horizontes (roadmap, obrigatória)",
                         "Bugs (triage, opcional)", "Lançamentos (release, opcional)"):
                self.assertIn(f"  - {view}: ", r.stdout)
            self.assertIn("não conferido no GitHub: qualificador is:draft", r.stdout)
            r = self.rodar(SETUP, "--campos", str(arq), "--json")
            saida = json.loads(r.stdout)
            self.assertEqual(r.returncode, 1)
            self.assertEqual([(c["campo"], c["estado"]) for c in saida["campos"] if c["estado"] != "ok"], [("Horizonte", "criar")])
            self.assertEqual((saida["pendente"], saida["aplicado"]), (True, []))
            self.assertEqual(saida["estruturas"], ["delivery", "ideas", "roadmap", "areas", "cycle", "triage", "release"])
            self.assertEqual(len(saida["views"]), 11)
            # só a estrutura pedida, mais a que ela exige: ideias não usa Horizonte
            r = self.rodar(SETUP, "--campos", str(arq), "--estrutura", "ideas")
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("Estruturas: delivery (exigida), ideas", r.stdout)
            self.assertNotIn("Horizonte", r.stdout)
            # lista completa: nada a fazer nos campos
            arq.write_text(json.dumps(self.campos_do_project()), encoding="utf-8")
            r = self.rodar(SETUP, "--campos", str(arq))
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("Campos: 12 ok, 0 a criar, 0 divergente(s), 0 em falta", r.stdout)
            self.assertNotIn("criar:", r.stdout)
            # o nome do campo e o das opções são comparados sem acento nem caixa, como faz o auditor
            dados = self.campos_do_project()
            for campo in dados["fields"]:
                if campo["name"] == "Área":
                    campo["name"] = "area"
            arq.write_text(json.dumps(dados["fields"]), encoding="utf-8")   # a lista sozinha também é aceita
            self.assertEqual(self.rodar(SETUP, "--campos", str(arq)).returncode, 0)
            # opções diferentes: divergente, e o script não se oferece para editar
            arq.write_text(json.dumps(self.campos_do_project(trocar_opcoes={
                "Área": ["Produto", "Design", "Marketing", "Engenharia", "Infra", "Segurança", "Operação", "Vendas"],
                "Status": ["Todo", "In Progress", "Done"]})), encoding="utf-8")
            r = self.rodar(SETUP, "--campos", str(arq))
            self.assertEqual(r.returncode, 1)
            self.assertIn("  divergente: Área (faltam as opções: Dados; sobram: Vendas)", r.stdout)
            self.assertIn("  divergente: Status (faltam as opções: open, pending,", r.stdout)
            self.assertIn("O script não edita opções", r.stdout)
            self.assertNotIn("--aplicar", r.stdout)   # nada a criar: a proposta não sugere aplicar
            # campo de seleção que existe como texto, e campos do guilda e do quadro Kanban que faltam
            dados = self.campos_do_project(sem=("Gates", "Priority"))
            for campo in dados["fields"]:
                if campo["name"] == "Natureza":
                    del campo["options"]
            arq.write_text(json.dumps(dados), encoding="utf-8")
            r = self.rodar(SETUP, "--campos", str(arq))
            self.assertEqual(r.returncode, 1)
            self.assertIn("  divergente: Natureza (o campo existe, mas sem opções", r.stdout)
            self.assertIn("  falta: Gates (TEXT; origem kanban: rode integrations/kanban/setup-kanban-fields.sh)", r.stdout)
            self.assertIn("  falta: Priority (SINGLE_SELECT: critical, high, medium, low; origem guilda: ", r.stdout)
            self.assertNotIn("criar:", r.stdout)   # só campos de origem planning são criados por este script
            # falhas de uso e de leitura
            arq.write_text(json.dumps(self.campos_do_project(sem=("Horizonte",))), encoding="utf-8")
            r = self.rodar(SETUP, "--campos", str(arq), "--aplicar")
            self.assertEqual(r.returncode, 2)
            self.assertIn("--aplicar exige leitura ao vivo", r.stderr)
            r = self.rodar(SETUP, "--campos", str(arq), "--estrutura", "ideas,nada")
            self.assertEqual(r.returncode, 2)
            self.assertIn("estrutura desconhecida: nada", r.stderr)
            self.assertEqual(self.rodar(SETUP, "--campos", str(Path(tmp) / "nao-existe.json")).returncode, 2)
            arq.write_text("{isto não é json", encoding="utf-8")
            self.assertEqual(self.rodar(SETUP, "--campos", str(arq)).returncode, 2)
            arq.write_text(json.dumps({"itens": []}), encoding="utf-8")
            self.assertEqual(self.rodar(SETUP, "--campos", str(arq)).returncode, 2)
            self.assertEqual(self.rodar(SETUP).returncode, 2)

    def test_setup_plano_lista_estruturas_e_passos_manuais(self):
        r = self.rodar(SETUP, "--listar")
        self.assertEqual(r.returncode, 0, r.stderr)
        for linha in ("delivery (agora)", "ideas (agora)", "roadmap (agora)", "areas (agora)", "cycle (agora)", "triage (agora)",
                      "release (agora)", "portfolio (depois)"):
            self.assertIn(f"\n{linha}\n", r.stdout)
        self.assertIn("  Espelha os modelos do GitHub: Iterative development, Team planning, Team retrospective\n", r.stdout)
        self.assertIn("  Views: Ideias (obrigatória), Caixa de entrada\n", r.stdout)
        self.assertTrue(r.stdout.rstrip().endswith("Modelos do GitHub Projects espelhados: 8 de 8"))
        self.assertEqual([e["id"] for e in json.loads(self.rodar(SETUP, "--listar", "--json").stdout)][-1], "portfolio")
        r = self.rodar(SETUP, "--checklist")   # não precisa da lista de campos
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith("Views, criadas à mão na interface"))
        self.assertIn("\nPassos manuais:\n", r.stdout)
        self.assertIn("  - delivery: Editar o filtro da view Quadro que já existe", r.stdout)
        self.assertNotIn("Campos:", r.stdout)
        r = self.rodar(SETUP, "--checklist", "--estrutura", "release")
        self.assertIn("  - Calendário (release, opcional): linha do tempo (roadmap); filtro `natureza:Lançamento`", r.stdout)
        self.assertNotIn("Ideias", r.stdout)
        r = self.rodar(SETUP, "--checklist", "--estrutura", "portfolio")
        self.assertEqual(r.returncode, 0)
        self.assertIn("(nenhuma)", r.stdout)

    def test_setup_plano_aplicar_cria_so_os_campos_de_planejamento(self):
        """O gh é simulado: nenhuma chamada sai da máquina, e o formato do field-list é uma suposição."""
        sp = carregar("setup_planning", SETUP)
        chamadas, saida = [], []

        def gh_falso(*args):
            chamadas.append(args)
            if args[:2] == ("project", "field-list"):
                return json.dumps(self.campos_do_project(sem=("Horizonte", "Início", "Gates"), trocar_opcoes={"Área": ["Produto"]}))
            if args[:2] == ("project", "field-create"):
                return ""
            raise AssertionError(args)

        def rodar(*argv):
            import contextlib
            import io
            del chamadas[:]
            buf, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                rc = sp.main(list(argv))
            saida[:] = [buf.getvalue(), err.getvalue()]
            return rc

        original, sp.gh = sp.gh, gh_falso
        try:
            self.assertEqual(rodar("--owner", "exemplo", "--projeto", "7"), 1)   # sem --aplicar: só lê
            self.assertEqual(chamadas, [("project", "field-list", "7", "--owner", "exemplo", "--format", "json", "--limit", "100")])
            self.assertIn("Campos lidos de: Project 7 de exemplo, pelo gh", saida[0])
            self.assertIn("python setup_planning.py --owner <dono> --projeto <número> --aplicar", saida[0])
            self.assertEqual(rodar("--owner", "exemplo", "--projeto", "7", "--aplicar"), 1)   # Gates e Área seguem pendentes
            self.assertEqual(chamadas[1:], [
                ("project", "field-create", "7", "--owner", "exemplo", "--name", "Horizonte", "--data-type", "SINGLE_SELECT",
                 "--single-select-options", "Agora,Próximo,Depois,Algum dia"),
                ("project", "field-create", "7", "--owner", "exemplo", "--name", "Início", "--data-type", "DATE")])
            self.assertTrue(saida[0].rstrip().endswith("criado: Horizonte\ncriado: Início"))
            self.assertIn("  divergente: Área (faltam as opções: Design,", saida[0])   # opções nunca são editadas
            self.assertEqual(rodar("--owner", "exemplo", "--projeto", "7", "--aplicar", "--estrutura", "ideas"), 1)
            self.assertEqual(len(chamadas), 1)   # ideias não usa Horizonte nem Início: nada é criado

            def gh_quebrado(*args):
                if args[:2] == ("project", "field-create"):
                    raise RuntimeError("sem permissão")
                return gh_falso(*args)

            sp.gh = gh_quebrado
            self.assertEqual(rodar("--owner", "exemplo", "--projeto", "7", "--aplicar"), 2)
            self.assertIn("o gh falhou ao criar um campo: sem permissão", saida[1])

            def gh_sem_rede(*args):
                raise RuntimeError("gh não autenticado")

            sp.gh = gh_sem_rede
            self.assertEqual(rodar("--owner", "exemplo", "--projeto", "7"), 2)
            self.assertIn("gh não autenticado", saida[1])
        finally:
            sp.gh = original

    def test_resumo_do_planejamento(self):
        base = ("--arquivo", str(EXEMPLO_PLANO), "--agora", "2026-11-16T00:00:00Z")
        r = self.rodar(RESUMO, *base)
        self.assertEqual(r.returncode, 0, r.stderr)
        linhas = r.stdout.split("\n")
        self.assertEqual(linhas[0], "# Resumo do planejamento em 2026-11-16")
        self.assertEqual(linhas[2], "16 cards: 5 ideia(s), 4 item(ns) de roteiro, 2 ciclo(s), 1 ritual(is), 2 lançamento(s) e 2 de entrega; "
                                    "2 rascunho(s) na caixa de entrada.")
        self.assertEqual([l for l in linhas if l.startswith("## ")],
                         ["## Precisa de você", "## Ideias", "## Roteiro", "## Ciclo", "## Lançamentos", "## Áreas", "## Triagem", "## Fluxo"])
        for trecho in (
                "3 card(s) esperando você (completed ou blocked), do mais antigo para o mais novo:",
                "- exemplo/hub#51 [C-06] Ciclo de 02 a 08 de novembro: completed desde 2026-11-10 (há 5 dia(s)); "
                "pede: responder as decisões da tabela em um comentário; 1 decisão(ões) sem a sua resposta",
                "- Caixa de entrada: 2 rascunho(s) (não são cards)\n  - treino em dupla? (há 26 dia(s))",
                "  - estacionar: exemplo/hub#32 [I-002] Plano família (rever em 2027-02-01)",
                "  - sem recomendação: exemplo/hub#34 [I-004] Modo offline",
                "  - exemplo/hub#35 [I-005] Integração com relógio: in-progress",
                "- Agora: 3\n  - exemplo/hub#40 [E-01] Lembretes que trazem o aluno de volta: in-progress; filhos 1/2 aceitos; Due date 2026-12-18",
                "  - exemplo/hub#46 [D-1] Requisitos do pagamento: pending; sem filhos; Due date 2026-11-10 vencida há 6 dia(s)",
                "- sem Horizonte: 1\n  - exemplo/hub#45 [E-03] Aplicativo para professores: open; sem filhos; parado há 59 dia(s) (janela de 30)",
                "- Atual: exemplo/hub#50 [C-07] Ciclo de 09 a 15 de novembro (in-progress)\n"
                "- Período: 2026-11-09 a 2026-11-15, terminou há 1 dia(s)\n- Objetivo: As duas histórias de lembrete aceitas.\n"
                "- Compromisso: 1 de 2 card(s) aceito(s)",
                "- exemplo/hub#61 [L-02] Versão 1.3 com lembrete por push: completed; data-alvo 2026-11-17 (faltam 1 dia(s)); "
                "filhos 1/1 aceitos; checklist 2/3",
                "- exemplo/hub#60 [L-01] Lançamento dos lembretes para todos os alunos: in-progress; data-alvo 2026-12-01 (faltam 15 dia(s)); "
                "filhos 1/2 aceitos; checklist 1/4",
                "- Produto: 5\n- Engenharia: 1\n- sem Área: 3",
                "Nenhum card de entrega em open sem Priority ou sem Área.",
                "Período: 2026-11-09 a 2026-11-15 (Period do ciclo exemplo/hub#50).\n- Aceitos (-> accepted): 1 (exemplo/hub#41)\n"
                "- Rodadas de retrabalho (-> rejected): 0\n",
                "): 261 h, somadas em 4 card(s) (exemplo/hub#41, exemplo/hub#43, exemplo/hub#51, exemplo/hub#61)",
                "- Compromisso do ciclo exemplo/hub#50: 1 de 2 aceito(s); levados adiante: 1 (exemplo/hub#42)"):
            self.assertIn(trecho, r.stdout)
        self.assertLess(r.stdout.index("exemplo/hub#61 [L-02]"), r.stdout.index("exemplo/hub#60 [L-01]"))   # pela data-alvo
        # o próximo id livre, com zeros à esquerda
        for prefixo, esperado in (("I", "I-006"), ("E", "E-04"), ("C", "C-08"), ("PL", "PL-02"), ("L", "L-03"), ("D", "D-2"), ("S", "S-043")):
            r = self.rodar(RESUMO, "--arquivo", str(EXEMPLO_PLANO), "--proximo-id", prefixo)
            self.assertEqual((r.returncode, r.stdout), (0, esperado + "\n"), prefixo)
        r = self.rodar(RESUMO, "--arquivo", str(EXEMPLO), "--proximo-id", "I")   # quadro sem nenhuma ideia
        self.assertEqual(r.stdout, "I-001\n")
        self.assertEqual(json.loads(self.rodar(RESUMO, "--arquivo", str(EXEMPLO_PLANO), "--proximo-id", "C", "--json").stdout), {"proximo_id": "C-08"})
        # falhas de leitura e de uso
        r = self.rodar(RESUMO, "--arquivo", str(PLANO / "nao-existe.json"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("erro: não foi possível ler o quadro", r.stderr)
        self.assertEqual(self.rodar(RESUMO).returncode, 2)
        self.assertEqual(self.rodar(RESUMO, *base, "--secao", "tudo").returncode, 2)
        self.assertEqual(self.rodar(RESUMO, *base, "--proximo-id", "T").returncode, 2)
        self.assertEqual(self.rodar(RESUMO, *base, "--desde", "ontem").returncode, 2)
        self.assertEqual(self.rodar(RESUMO, *base, "--desde", "2026-11-15", "--ate", "2026-11-09").returncode, 2)
        self.assertEqual(self.rodar(RESUMO, "--arquivo", str(ESTRUTURAS)).returncode, 2)   # um JSON que não é um quadro

    def test_resumo_por_secao_periodo_e_json(self):
        base = ("--arquivo", str(EXEMPLO_PLANO), "--agora", "2026-11-16T00:00:00Z")
        r = self.rodar(RESUMO, *base, "--secao", "fluxo", "--secao", "precisa")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(re.findall(r"^#+ .*", r.stdout, re.M), ["## Precisa de você", "## Fluxo"])   # sem cabeçalho, na ordem fixa
        r = self.rodar(RESUMO, *base, "--secao", "fluxo", "--secao", "ideias", "--desde", "2026-11-02", "--ate", "2026-11-08")
        self.assertIn("Período: 2026-11-02 a 2026-11-08 (informado em --desde e --ate).", r.stdout)
        self.assertIn("- Aceitos (-> accepted): 1 (exemplo/hub#30)", r.stdout)
        self.assertIn("- Fechadas no período (2026-11-02 a 2026-11-08): 1\n  - exemplo/hub#31 [I-001] Lembrete de treino por mensagem: promote", r.stdout)
        self.assertIn("- Compromisso levado adiante: não medido", r.stdout)
        self.assertIn("): 24 h, somadas em 1 card(s) (exemplo/hub#30)", r.stdout)   # de completed em 05/11 ao aceite em 06/11
        r = self.rodar(RESUMO, *base, "--json")
        d = json.loads(r.stdout)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(tuple(d["secoes"]), SECOES_DO_RESUMO)
        self.assertEqual((d["cards"], d["entrega"], d["rascunhos"], d["diario_nao_lido"]), (16, 2, 2, 0))
        self.assertEqual(d["planejamento"], {"ideia": 5, "roteiro": 4, "ciclo": 2, "ritual": 1, "lancamento": 2})
        self.assertEqual(d["periodo"], {"de": "2026-11-09", "ate": "2026-11-15", "origem": "Period do ciclo exemplo/hub#50"})
        s = d["secoes"]
        self.assertEqual([i["card"] for i in s["precisa"]], ["exemplo/hub#51", "exemplo/hub#43", "exemplo/hub#61"])
        self.assertEqual({h: len(v) for h, v in s["roteiro"]["horizontes"].items()},
                         {"Agora": 3, "Próximo": 0, "Depois": 0, "Algum dia": 0, "sem Horizonte": 1})
        self.assertEqual(s["ciclo"]["atual"]["dias_restantes"], -1)
        self.assertEqual((s["ciclo"]["atual"]["compromisso"]["feitos"], s["ciclo"]["atual"]["compromisso"]["total"]), (1, 2))
        self.assertEqual([(i["card"], i["dias_restantes"], i["checklist"]) for i in s["lancamentos"]],
                         [("exemplo/hub#61", 1, {"total": 3, "prontos": 2}), ("exemplo/hub#60", 15, {"total": 4, "prontos": 1})])
        self.assertEqual(s["fluxo"]["horas_esperando"], 261)
        self.assertEqual(s["fluxo"]["compromisso"]["levados_adiante"], ["exemplo/hub#42"])
        self.assertEqual(set(json.loads(self.rodar(RESUMO, *base, "--json", "--secao", "areas").stdout)["secoes"]), {"areas"})

    def test_resumo_diz_nao_medido_quando_o_quadro_nao_permite_calcular(self):
        pd = carregar("plan_digest", RESUMO)
        pd.modulos()
        # quadro de entrega, sem as chaves do planejamento: sem ciclo vale a última semana
        cards = json.loads(json.dumps(self.kanban))
        d = pd.montar(cards, [], AGORA)
        texto = pd.texto(d)
        self.assertIn("Não medido: o export não traz o campo Área.", texto)
        self.assertIn("Não medido: o export não traz Priority nem Área nos cards de entrega.", texto)
        self.assertIn("Nenhum ciclo em andamento nem em revisão.", texto)
        self.assertIn("Nenhum item de roteiro vivo no quadro.", texto)
        self.assertIn("Nenhum card de lançamento vivo no quadro.", texto)
        self.assertIn("Período: 2026-11-09 a 2026-11-15 (últimos 7 dias).", texto)
        self.assertIn("- Compromisso levado adiante: não medido", texto)
        # diário não lido (ao vivo, cards closed): o fluxo é parcial; sem nenhum diário, não é medido
        cards = json.loads(json.dumps(self.cards))
        for c in cards:
            if c["number"] in (30, 41):
                c["log"] = None
        d = pd.montar(cards, self.rascunhos, AGORA, ("precisa", "fluxo"))
        self.assertEqual((d["secoes"]["fluxo"]["aceitos"], d["secoes"]["fluxo"]["diario_nao_lido"]), ([], 2))
        self.assertIn("- Parcial: diário não lido em 2 card(s)", pd.texto(d, cabecalho=False))
        for c in cards:
            c["log"] = None
        d = pd.montar(cards, [{"title": "sem data"}], AGORA)
        texto = pd.texto(d)
        self.assertIn("- Aceitos, rodadas de retrabalho e horas esperando você: não medido (nenhum diário lido)", texto)
        self.assertIn("Diário não lido em 16 card(s) fechado(s)", texto)
        self.assertIn("completed data do movimento: não medido", texto)
        self.assertIn("  - sem data (idade não medido)", texto)
        # card de entrega em open sem Priority entra na triagem; filho fora do quadro não é contado como aceito
        novo_ = novo("[bug-7] Erro ao salvar", "open", priority="", area="", updated_at="2026-11-07T00:00:00Z")
        epico = self.card(40)
        d = pd.montar([novo_, epico], [], AGORA, ("triagem", "roteiro", "areas"))
        texto = pd.texto(d, cabecalho=False)
        self.assertIn("- x/y#1 [bug-7] Erro ao salvar: sem Priority e sem Área (sem atualização há 9 dia(s))", texto)
        self.assertIn("filhos 0/2 aceitos (2 fora do quadro, não conferido(s))", texto)
        self.assertIn("- Produto: 1\n- sem Área: 1", texto)
        # bloqueado: motivo e quem destrava saem da seção Blocked
        c = mover(self.card(40), "blocked")
        secao(c, "Blocked", "Reason: provedor de mensagens fora do ar | Unblocks: humano | Prior status: in-progress")
        texto = pd.texto(pd.montar([c], [], AGORA, ("precisa",)), cabecalho=False)
        self.assertIn("blocked desde 2026-11-15 (há menos de 1 dia); motivo: provedor de mensagens fora do ar; destrava: humano", texto)
        # Resumo que diz "não" num card em completed (regra K-07): o resumo não inventa um pedido
        c = trocar(self.card(43), "**Precisa de você:** sim: aceitar o resultado", "**Precisa de você:** não")
        linha = pd.texto(pd.montar([c], [], AGORA, ("precisa",)), cabecalho=False).split("\n")[-1]
        self.assertEqual(linha, "- exemplo/hub#43 [E-02] Pagamento recorrente: completed desde 2026-11-13 (há 2 dia(s))")
        # dois ciclos em andamento: vale o de período mais recente, e o resumo avisa
        outro = self.card(50)
        outro.update(number=52, title="[C-08] Ciclo de 16 a 22 de novembro")
        secao(outro, "Period", "Period: 2026-11-16..2026-11-22")
        d = pd.montar([self.card(50), outro], [], AGORA, ("ciclo", "fluxo"))
        self.assertEqual(d["secoes"]["ciclo"]["atual"]["card"], "exemplo/hub#52")
        self.assertEqual(d["secoes"]["ciclo"]["atual"]["dias_restantes"], 6)
        self.assertIn("2 ciclos em andamento", pd.texto(d, cabecalho=False))
        self.assertEqual(pd.proximo_id(["[I-099] a", "[I-100] b", "[E-01] c", None], "I"), "I-101")
        self.assertEqual(pd.proximo_id([], "PL"), "PL-01")

    def test_resumo_ao_vivo_simulado_e_proximo_id_sem_ler_comentarios(self):
        """O gh é simulado: o formato do item-list é uma suposição, não conferida contra o GitHub real."""
        pd = carregar("plan_digest", RESUMO)
        pd.modulos()
        chamadas = []

        def gh_falso(*args):
            chamadas.append(args)
            if args[:2] == ("project", "item-list"):
                return json.dumps({"items": [
                    {"id": "PVTI_1", "title": "[I-009] rascunho com cara de ideia", "content": {"type": "DraftIssue", "title": "[I-009] rascunho com cara de ideia"}},
                    {"id": "PVTI_2", "status": "closed", "content": {"type": "Issue", "number": 31, "repository": "exemplo/hub", "title": "[I-001] Lembrete"}}]})
            raise AssertionError(args)

        import contextlib
        import io
        original, pd.k.gh = pd.k.gh, gh_falso
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = pd.main(["--owner", "exemplo", "--projeto", "7", "--proximo-id", "I"])
            self.assertEqual((rc, buf.getvalue()), (0, "I-010\n"))
            self.assertEqual(chamadas, [("project", "item-list", "7", "--owner", "exemplo", "--format", "json", "--limit", "500")])
        finally:
            pd.k.gh = original

    def test_scripts_do_planejamento_nao_deixam_pycache(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "integrations"
            shutil.copytree(KANBAN, base / "kanban", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(PLANO, base / "planning", ignore=shutil.ignore_patterns("__pycache__"))
            env = {"PATH": "/usr/bin:/bin:/usr/local/bin"}   # sem PYTHONDONTWRITEBYTECODE herdado, e sem a opção -B
            r = subprocess.run([sys.executable, str(base / "planning" / "plan_digest.py"), "--arquivo",
                                str(base / "planning" / "example-planning.json"), "--agora", "2026-11-16T00:00:00Z"],
                               capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("## Lançamentos", r.stdout)
            r = subprocess.run([sys.executable, str(base / "planning" / "setup_planning.py"), "--listar"], capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual([str(p.relative_to(tmp)) for p in Path(tmp).rglob("__pycache__")], [])
            # sem o auditor ao lado, o resumo falha com código 2 e diz por quê
            shutil.rmtree(base / "kanban")
            r = subprocess.run([sys.executable, str(base / "planning" / "plan_digest.py"), "--arquivo",
                                str(base / "planning" / "example-planning.json")], capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 2)
            self.assertIn("audit_board.py", r.stderr)


if __name__ == "__main__":
    unittest.main()
