# SPEC-935-R1462 — Adoção controlada do inventário R1461 após busca multi-harness

- **Status:** implemented — 12 testes GREEN (R1461+R1462); nenhum artefato externo instalado ou ativado
- **Data:** 2026-12-19
- **Depende de:** SPEC-935-R1461, SPEC-935-R1012

## Contexto

O usuário selecionou os três grupos de lacunas candidatas do R1461 (firecrawl, council, finanças) e pediu busca adicional no Claude Code, Antigravity CLI, Claude CLI e GitHub antes de qualquer adoção. A busca estabeleceu:

- **Claude Code:** apenas `plugin-directory-cache-v2.json` (5.404 listings). `firecrawl` v1.0.9 (commit `ed0161455938240010539e2cefb7b785352b3746`, review `done/by partner`); `agentic-council` v1.4.0 (commit `36cf1d3338993408d5de9b86dcbd61432ca23db8`, review `none`). Nada instalado em `~/.claude/plugins/store`.
- **Antigravity CLI:** `agy` 1.5.25, zero MCPs, zero plugins.
- **Claude CLI:** plugins built-in; conectores hospedados `claude.ai` (coerentes com os 933 MCPs adiados). Nenhum dos três grupos instalado.
- **GitHub (API pública):** os três repositórios existem e são públicos. `firecrawl-claude-plugin` tem conflito de licença (`README.md` AGPL-3.0 vs `LICENSE`/API MIT) e o CLI exigido não declara SPDX. `agentic-council` declara "Claude Code only". `claude-for-financial-advisors` depende de 30 conectores de terceiros e se declara "reference implementation, not actively maintained".

## Critérios de aceitação

- **AC1 — Registro de busca:** `federation/adoption-r1462.json` contém os quatro ambientes, versões, commits, licenças declaradas, estado de revisão e hashes disponíveis, sem inferir SPDX ausente.
- **AC2 — Firecrawl bloqueado:** classificação `blocked`. AGPL/MIT e ISC autorizados pelo operador em 2026-12-20; permanece apenas a exigência de `FIRECRAWL_API_KEY` e rede paga. Nenhum `install`, `enable`, `activate` ou escrita em `opencode.json`.
- **AC3 — Council como padrão nativo:** implementar `federation/council_pattern.py` com papéis como *perspectivas de deliberação* sobre o A2A existente, sem importar os 38 agents/66 skills de terceiros, sem hooks e sem scripts externos. A decisão final é registrada com evidência e não é autoaprovada.
- **AC4 — Finanças fora de escopo:** classificação `out_of_scope` com razão explícita (30 conectores SaaS, URL vazia em `snowflake`, manutenção encerrada, dados de clientes, foco em Cowork).
- **AC5 — Sem efeito colateral:** hashes de `opencode.json` e `federation/activated.json` inalterados; nenhum MCP ativado sem `probe` + `smoke` recentes.
- **AC6 — Testes:** `.venv/bin/python -m pytest tests/test_r1462_*.py -q` com todos os testes GREEN.

## Fora de escopo

- Instalação de `firecrawl-cli`, `firecrawl` MCP ou qualquer pacote npm.
- Importação de agentes/skills do `agentic-council` ou `claude-for-financial-advisors`.
- Chamadas a conectores financeiros ou execução de LLM/deliberação real.
- Resolução do conflito de licença do firecrawl por suposição — exige decisão do operador/provedor.

## Evidência

- `tests/test_r1462_adocao_controlada.py`
- `federation/adoption-r1462.json`
