# SPEC-935-R1461 — Auditoria item a item do inventário federado (933 itens)

- **Status:** implemented — 5 testes GREEN; relatório gerado; nenhum artefato instalado ou ativado
- **Data:** 2026-12-19
- **Depende de:** SPEC-935-R1012, R1438, R1451, R1452, R1454, R1456

## Contexto

O inventário colado pelo usuário veio duplicado e é proveniente de perfil Claude Code externo, não do Core. Contagens declaradas: 38 ferramentas MCP, 104 agentes, 903 skills, 933 MCPs de carregamento adiado. A enumeração visível confirmou 104 agentes e 903 skills; 931 MCPs adiados foram enumerados manualmente; as 38 ferramentas MCP não aparecem enumeradas no texto. Números após cada item (`893`, `14`, `2 mil`, `12,8 mil`) não têm legenda.

Esta rodada **audita**; não instala, habilita nem ativa nada.

## Critérios de aceitação

- **AC1 — Dump em disco:** o texto bruto fica em `/tmp/opencode/inventario.txt` (ou no caminho definido por `INVENTARIO_DUMP`), com SHA-256, bytes e linhas registrados antes de qualquer parsing.
- **AC2 — Integridade:** o bloco duplicado é detectado e removido uma vez; o hash do texto canônico é registrado; nenhuma edição manual do conteúdo original.
- **AC3 — Contagens:** o parser reporta, para cada um dos quatro grupos, `declarado`, `enumerado` e `divergencia`: ferramentas MCP (38), agentes (104), skills (903), MCPs adiados (933). Divergência é saída explícita, nunca erro silencioso.
- **AC4 — Anotações sem legenda:** valores que acompanham cada item são preservados como `unlabeled_annotation` e nunca interpretados como custo, tokens ou frequência.
- **AC5 — Classificação:** cada item recebe exatamente uma categoria — `already_native`, `functional_overlap`, `candidate_gap` ou `out_of_scope` — com `evidence` apontando arquivo:linha no dump e baseline (`R1438`/`R1451`/`R1452`/`R1454`/`R1456`) ou estado atual do Core.
- **AC6 — Dedupe por capacidade:** comparação contra `federation/*.json`, `opencode.json`, `agents/catalog/` e `.opencode/skills/`. Correspondência por substring é insuficiente; falsos positivos (`canva`⊂`canvas`, `flutter` cardíaco, `amplitude` quântica) devem ser descartados e registrados.
- **AC7 — Sem efeito colateral:** nenhum `install`, `enable`, `activate` ou `commit` durante a auditoria. Qualquer adoção depende de spec própria, teste, `federacao apply --stage`, `probe`, `smoke` e aceite explícito; MCP externo exige autorização e chave do operador.
- **AC8 — Saídas auditáveis:** `federation/inventory-audit-r1461.json` e `.md` contendo hashes, contagens, matriz completa dos 933 itens e shortlist de candidatos.

## Fora de escopo

- interpretação dos números sem legenda;
- instalação de dependências, download de repositórios ou chamadas a serviços externos;
- as 38 ferramentas MCP caso permaneçam não enumeradas no dump — nesse caso o critério AC3 registra `nao_auditavel` para o grupo.

## Evidência

- `tests/test_r1461_inventario_dump.py` — RED enquanto o dump não existir; GREEN quando o arquivo estiver salvo e tiver hash estável.
