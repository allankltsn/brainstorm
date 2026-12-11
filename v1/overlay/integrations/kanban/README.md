# Quadro Kanban

Peças do contrato `core/workflow/kanban-board.md` (perfil `kanban-board`).

| Arquivo | Para quê |
|---|---|
| `audit_board.py` | Auditor determinístico do quadro: 25 regras K, sem IA, mais as regras P do planejamento em `../planning/` |
| `setup-kanban-fields.sh` | Cria os campos Etapa, Precisa de você e Gates num Project existente |
| `example-board.json` | Quadro fictício com erros plantados, para demonstração e testes |

O modelo de card está em `core/templates/kanban-card.md`.

## Auditar

```bash
python audit_board.py --owner <dono> --projeto <número>             # ao vivo, pelo gh
python audit_board.py --arquivo example-board.json                  # a partir de um export
python audit_board.py --owner <dono> --projeto <número> --aplicar   # corrige só campos derivados
python audit_board.py ... --json                                    # saída para máquinas
```

Código de saída: `0` sem erros, `1` com erros, `2` se não conseguiu ler o quadro.

O relatório agrupa as pendências por quem deve resolver. `--aplicar` altera somente os campos
derivados: Etapa, Precisa de você, Gates e, quando o Project tem o campo, Natureza. Evidência,
veredito, critério, resumo e listas de verificação nunca são preenchidos pelo script: são
cobrados do responsável.

Cards com título `[I-]`, `[E-]`, `[D-]`, `[C-]`, `[PL-]` ou `[L-]` são cards de planejamento
(`core/workflow/project-planning.md`): recebem as regras K-01 a K-04, K-06, K-07, K-15 e K-20 a
K-23 e as regras P de `../planning/README.md`, não as regras de entrega. As opções
`--capacidade`, `--agora-max` e `--rascunhos-max` ajustam os limites dessas regras.

## Formato do export

Uma lista de cards, ou `{"cards": [...]}`. Cada card:

```json
{"repo": "dono/repo", "number": 14, "title": "[S-014] Título", "status": "in-review",
 "etapa": "Em validação", "precisa": "não", "agent": "backend · be-1", "gates": "R… S… P… Q…",
 "updated_at": "2026-11-15T09:00:00Z", "body": "<corpo da issue>", "log": ["<comentários>"]}
```

Serve quando o `gh` não está disponível: quem tem acesso ao GitHub por outro meio exporta o
quadro nesse formato e o auditor confere.

Chaves opcionais, usadas pelo planejamento: `natureza`, `horizonte`, `area`, `priority`, `inicio`,
`due`, `type` e `labels` em cada card, e `rascunhos` no topo do arquivo (itens em rascunho, que não
são cards). Uma regra ligada a um campo só vale quando o card traz a chave. `"log": null` quer
dizer que os comentários não foram lidos: o diário desse card não é auditado. O detalhe está em
`../planning/README.md`.

## Limites

- **O modo ao vivo não foi testado contra o GitHub real.** Ele depende do formato de saída do
  `gh project item-list` e `field-list`; confira no primeiro uso. O modo por arquivo tem testes.
- O GitHub não impede ninguém de mover um card. A auditoria detecta depois; não bloqueia antes.
- A auditoria confere estrutura e coerência, não verdade: um link de evidência pode apontar para
  nada. Os gates e a reexecução de evidência pelo principal cobrem isso.
- As views do quadro são criadas na interface; o `gh project` não tem comando de view.
