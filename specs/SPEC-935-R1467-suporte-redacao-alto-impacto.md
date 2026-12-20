---
spec_id: SPEC-935-R1467
title: Suporte de redação de artigo de alto impacto em habilidades, sem duplicar skill registrada
component: habilidades.artigos-cientificos; integrations.artigo_guia_suporte_r1467
status: specified
test_file: tests/test_r1467_suporte_redacao.py
depends_on:
  - SPEC-935-R1425
  - SPEC-935-R1465
---

# SPEC-935-R1467 — Suporte de redação de artigo de alto impacto em `habilidades/`

- **Status:** specified — fase RED observada e GREEN subsequent
- **Data:** 2026-12-20
- **Depende de:** SPEC-935-R1425, SPEC-935-R1465

## Contexto

O operador forneceu, em 2026-12-20, um guia de redação com **12 seções** e **229 referências citadas**, além da regra explícita de workflow: gerar uma seção, aguardar confirmação ou ajustes e **nunca avançar sem aprovação explícita**. O destino declarado é `habilidades/`.

O inventário local mostra que:
- `habilidades/artigos-cientificos/SKILL.md` é um prompt legado em chinês, com 13 itens (inclui "Apêndices e Anexos" e "publicação"), sem proveniência auditável das referências;
- `.opencode/skills/artigo-cientifico-alto-impacto` já é a skill registrada para redação (R1425);
- `.opencode/skills/pesquisa-artigo-qualis-a1`, `artigo-academico-abnt` e `rigor-academico-chgagne` cobrem pesquisa, LaTeX/ABNT e rigor de citação.

Para **não duplicar** a skill registrada, esta spec cria uma **camada de referência operacional + workflow exigível** dentro de `habilidades/artigos-cientificos/`, com validador determinístico no Core. Nenhum novo skill, agente, MCP, hook ou dependência é registrado; nenhum arquivo de configuração é editado.

As 229 referências são **fornecidas pelo operador e não auditadas**: são registradas como `auditado=false`, sem DOI inferido e sem promessa de qualidade editorial.

## Critérios de aceitação executáveis

- `AC1`: Guia operacional: `habilidades/artigos-cientificos/GUIA-REDACAO-ALTO-IMPACTO.md` contém exatamente as 12 seções do guia (`1`..`12`), com os subtópicos e pontos fornecidos, integralmente em português do Brasil (sem caracteres chineses).
- `AC2`: Referências rastreáveis: `habilidades/artigos-cientificos/REFERENCIAS-GUIA.json` registra 229 entradas numeradas, cada uma com `titulo`, `url`, `acessado_em` e `auditado=false`. Nenhum DOI é inventado; entradas sem DOI permanecem sem DOI.
- `AC3`: Proveniência: `habilidades/artigos-cientificos/PROVENIENCIA-R1467.json` registra origem (`operador`), data (2026-12-20), contagens (12 seções/229 referências), SHA-256 dos arquivos de conteúdo e a declaração de que referências não foram auditadas uma a uma.
- `AC4`: Workflow exigível: `integrations/artigo_guia_suporte_r1467.py` implementa 12 estágios com estado `AGUARDANDO_APROVACAO`; `avancar()` só é permitido com aprovação explícita da seção atual; tentativa de salto é bloqueada; o último estágio termina em `CONCLUIDO`. O texto do guia contém a regra "Nunca avançar sem aprovação explícita".
- `AC5`: Anti-overclaim: o guia e o validador proíbem promessa de Qualis, nota ou aceite; o validador sinaliza `promessas_proibidas=[]` quando nenhuma frase de garantia aparece. A revisão humana permanece obrigatória.
- `AC6`: Não duplicação e isolamento: hashes de `opencode.json` (`1c055dea8d2c1906799775145c04a142f8763acb1362822075ed142cb5d583d8`) e `federation/activated.json` (`f88eff64f56910b35ec0bf461b6c846d1bb3062cc60dd14fda42dcf820a6cbd4`) permanecem inalterados; nenhum arquivo novo em `.opencode/skills`; nenhum `pip/npm/pnpm install`; nenhum commit.
- `AC7`: Verificação: `.venv/bin/python -m pytest tests/test_r1467_suporte_redacao.py -q` GREEN; suíte R1461–R1466 permanece GREEN; `.venv/bin/python -m marceloclaro.cli doctor` com `checks_failed=0`.

## Evidência

- Guia completo e prompt de artigo fornecidos pelo operador em 2026-12-20 (12 seções, workflow de confirmação por seção, 229 referências com acesso em 19/04/2025).
- `habilidades/artigos-cientificos/SKILL.md`: prompt legado, 13 itens, sem proveniência.
- `.opencode/skills/artigo-cientifico-alto-impacto/SKILL.md`: skill registrada em R1425; regras de PT-BR, anti-fabricação e divisão de trabalho já vigentes.
- `doctor` com `.venv/bin/python`: 23 checks, 19 pass, 4 warn, 0 fail em 2026-12-20.
