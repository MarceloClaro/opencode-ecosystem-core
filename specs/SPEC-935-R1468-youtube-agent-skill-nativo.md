---
spec_id: SPEC-935-R1468
title: Instalação nativa do pacote youtube-agent-skill com curadoria, proveniência e testes
component: opencode.skills.yt; integrations.youtube_agent_skill_r1468
status: specified
test_file: tests/test_r1468_youtube_agent_skill.py
depends_on:
  - SPEC-935-R1467
---

# SPEC-935-R1468 — Instalação nativa do `youtube-agent-skill`

- **Status:** specified
- **Data:** 2026-12-20
- **Depende de:** SPEC-935-R1467
- **Autorização:** o operador pediu a implementação de `https://github.com/MarceloClaro/youtube-agent-skill` e autorizou a instalação nativa em 2026-12-20.

## Contexto

O repositório `MarceloClaro/youtube-agent-skill` é um fork de `Jakeschincariol/youtube-agent-skill` (MIT), com 11 skills de operação de canal no YouTube e 6 ferramentas Python sem dependências. O Core não possui skill equivalente: `ffmpeg-skill` e `nlm-skill` apenas mencionam YouTube em outros contextos. A descoberta de skills já é configurada por `skills.paths: [".opencode/skills"]`, portanto a instalação não exige alterar `opencode.json`.

A auditoria do commit `a2feb2104981a375ffd4f87ee04f4f5344ac43c6` mostra que as 6 ferramentas apenas leem arquivos locais: não há rede, `subprocess`, `eval`, `exec` nem escrita. Os pesos da decisão: licença MIT autorizada, conteúdo pequeno (~180 KB), sem duplicação e com utilidade direta.

## Decisão

1. Preservar um snapshot pinado em `external/youtube-agent-skill` (commit exato, sem alterações).
2. Instalar as 11 skills em `.opencode/skills/yt-*` byte a byte como no upstream, sem adaptar conteúdo.
3. Registrar proveniência, licença e SHA-256 por arquivo em `federation/youtube-agent-skill-r1468.json`.
4. Executar as ferramentas somente nos testes, com fixtures locais; nenhum runtime, MCP ou agente é instalado.

## Critérios de aceitação executáveis

- `AC1`: Onze skills instaladas em `.opencode/skills/yt-{audit,chapters,comment,edit,package,plan,retention,script,seo,shorts,viral}` com `SKILL.md`, e o `name` do frontmatter igual ao nome do diretório.
- `AC2`: Cada arquivo instalado é byte-idêntico ao snapshot `external/youtube-agent-skill` no commit `a2feb2104981a375ffd4f87ee04f4f5344ac43c6`; o HEAD do snapshot confere com o pino.
- `AC3`: `federation/youtube-agent-skill-r1468.json` registra repositório, upstream, commit, SPDX `MIT`, origem da licença, data de autorização, skills instaladas, SHA-256 e tamanho de cada arquivo, e totais.
- `AC4`: As 6 ferramentas Python não importam rede, `subprocess`, `shutil`, `ctypes` nem usam `eval`/`exec`/`os.system`, e não abrem arquivo em modo de escrita.
- `AC5`: As 6 ferramentas executam com fixtures locais nos testes e são determinísticas (duas execuções produzem a mesma saída).
- `AC6`: Nenhum arquivo é escrito no diretório home; nenhum MCP ou agente é registrado; os hashes de `opencode.json` (`1c055dea8d2c1906799775145c04a142f8763acb1362822075ed142cb5d583d8`) e `federation/activated.json` (`f88eff64f56910b35ec0bf461b6c846d1bb3062cc60dd14fda42dcf820a6cbd4`) permanecem inalterados.
- `AC7`: `.venv/bin/python -m pytest tests/test_r1468_youtube_agent_skill.py -q` GREEN.
- `AC8`: A suíte R1461–R1467 permanece GREEN e `.venv/bin/python -m marceloclaro.cli doctor` termina com `checks_failed=0`.

## Evidência

- GitHub API em 2026-12-20: `MarceloClaro/youtube-agent-skill`, fork de `Jakeschincariol/youtube-agent-skill`, licença MIT, 10.694 estrelas no upstream, tamanho 32 KB.
- `git clone` do fork: HEAD `a2feb2104981a375ffd4f87ee04f4f5344ac43c6`, commit de 2026-09-16, 20 arquivos, 180 KB.
- Varredura estática: nenhuma ocorrência de `requests`, `urllib`, `socket`, `subprocess`, `eval`, `exec`, `os.system` ou escrita em arquivo nas 6 ferramentas.
