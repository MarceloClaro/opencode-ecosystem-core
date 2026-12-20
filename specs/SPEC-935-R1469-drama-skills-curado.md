---
spec_id: SPEC-935-R1469
title: Adoção nativa curada do drama-skills (bancos de estilos, avatares e enredos) com proveniência
component: opencode.skills.drama; integrations.drama_skills_r1469
status: specified
test_file: tests/test_r1469_drama_skills.py
depends_on:
  - SPEC-935-R1468
---

# SPEC-935-R1469 — Adoção curada do `zenstory-ai/drama-skills`

- **Status:** specified
- **Data:** 2026-12-20
- **Depende de:** SPEC-935-R1468
- **Autorização:** o operador pediu um repositório com "banco de estilos e avatais e enredos e outros" e autorizou a adoção em 2026-12-20.

## Contexto

Busca no GitHub em 2026-12-20 comparou candidatos com licença autorizada:

| Repositório | Licença | Stack | O que oferece | Adequação |
|---|---|---|---|---|
| `zenstory-ai/drama-skills` | MIT | Python 3.9+ | 12 skills: `form-cards` (estilos visuais), `genre-cards` (16 gêneros/enredos), personagens/`looks`/cenários/props, roteiro, storyboard, prompts, revisão | **melhor conjunto único** |
| `eternityspring/shuohao-skills` | Apache-2.0 | Node `.mjs` | 7 skills: character refs, art bible, elenco, outline, roteiro, staging, storyboard | complementar, runtime Node |
| `Forget-C/Jellyfish` | Apache-2.0 | Python/JS | estúdio completo de curta-metragem (3.477 arquivos) | pesado demais como skill |
| `dicebear/dicebear` | MIT | TypeScript | biblioteca de avatares SVG | útil só para avatares |
| `Anshler/graphify-novel` | MIT | Python | story bible em grafo de conhecimento (6 arquivos) | nichado e pequeno |

Escolheu-se `zenstory-ai/drama-skills` no commit `624e9ec85be0450262d1610b43f6cf7ab4ed9337`: cobre os três bancos pedidos, é MIT e é Python, alinhado ao Core.

## Recorte curado

Instalam-se 9 skills (as 5 documentais + hub, desenvolvimento, roteiro e análise de romance):

- `short-drama` (hub; contém `references/form-cards` = banco de estilos)
- `short-drama-assets` (personagens, `looks`, cenários, props, vozes = banco de avatares)
- `short-drama-develop` (contém `references/genre-cards` = 16 enredos)
- `short-drama-image-prompts`
- `short-drama-novel-analyze`
- `short-drama-review`
- `short-drama-storyboard`
- `short-drama-video-prompts`
- `short-drama-write`

Excluídas com motivo registrado:

- `short-drama-produce` — adaptadores de rede, chaves de API e geração paga; exige consentimento e provedor do operador.
- `short-drama-edit` — `subprocess`/`shutil` com ffmpeg; sobrepõe `ffmpeg-skill` e `video-editor-universal`.
- `short-drama-breakdown` — `subprocess`/`shutil` com ffmpeg/ffprobe para medir vídeo.

O `dashboard_server.py` do hub é instalado como arquivo, mas **não é executado**: servidor local com `subprocess`/`urllib` só roda com consentimento explícito.

## Critérios de aceitação executáveis

- `AC1`: Nove skills instaladas em `.opencode/skills/short-drama*`, cada uma com `SKILL.md` e `name` de frontmatter igual ao diretório.
- `AC2`: Cada arquivo instalado é byte-idêntico ao snapshot `external/video-studios/drama-skills` no commit `624e9ec85be0450262d1610b43f6cf7ab4ed9337`, e o HEAD do snapshot confere com o pino.
- `AC3`: `short-drama-produce`, `short-drama-edit` e `short-drama-breakdown` não estão instaladas e aparecem em `federation/drama-skills-install-r1469.json` com motivo.
- `AC4`: O manifesto registra repositório, commit, SPDX `MIT`, origem da licença, data de autorização, skills instaladas, SHA-256 e tamanho por arquivo, totais e `home_files_written=[]`.
- `AC5`: O banco instalado contém 15 arquivos em `short-drama-develop/references/genre-cards/` e 6 em `short-drama/references/form-cards/` (contagem observada no commit pinado; a estimativa inicial de 16 foi corrigida).
- `AC6`: Nenhum arquivo instalado importa `socket`, define `provider_adapters` ou contém as URLs de provedores pagos (`api.openai.com`, `api.minimax.io`, `ark.cn-beijing.volces.com`); `runtime_executed=false` no manifesto.
- `AC7`: Os hashes de `opencode.json` (`1c055dea8d2c1906799775145c04a142f8763acb1362822075ed142cb5d583d8`) e `federation/activated.json` (`f88eff64f56910b35ec0bf461b6c846d1bb3062cc60dd14fda42dcf820a6cbd4`) permanecem inalterados.
- `AC8`: `.venv/bin/python -m pytest tests/test_r1469_drama_skills.py -q` GREEN; suíte R1461–R1468 permanece GREEN; `.venv/bin/python -m marceloclaro.cli doctor` termina com `checks_failed=0`.

## Evidência

- GitHub API em 2026-12-20: `zenstory-ai/drama-skills`, licença MIT, 6.015 estrelas, Python.
- `LICENSE` no commit pinado: MIT, Copyright (c) 2026 drama-skills contributors.
- `git clone` em 2026-12-20: HEAD `624e9ec85be0450262d1610b43f6cf7ab4ed9337`, 6,8 MB sem `.git`.
- `tests/test_installation_resolution.py` do upstream declara cada diretório de skill como unidade standalone de instalação.
