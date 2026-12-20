# SPEC-935-R1464 — Instalação isolada de estúdios de vídeo autorizados

- **Status:** implemented — 4 testes GREEN; suíte R1461–R1464 = 23 GREEN; snapshots instalados, nada integrado
- **Data:** 2026-12-20
- **Depende de:** SPEC-935-R1463

## Contexto

O operador autorizou explicitamente a instalação de `Hao0321/ai-short-drama`, `HKUDS/ViMax`, `HBAI-Ltd/Toonflow-app` e `MarceloClaro/COR-DO-SOLO`, bem como os regimes Apache-2.0 e ISC que ainda estavam pendentes na R1463. Todos os 14 repositórios auditados passam a ter licença autorizada; os quatro selecionados serão instalados apenas como **snapshots de código-fonte** sob `external/video-studios/`, para não duplicar MCPs, agentes, skills ou o pipeline FFmpeg/Remotion do Core.

`MarceloClaro/COR-DO-SOLO` usa o branch `master` (o `main` não existe) e não tem LICENSE detectável na raiz; enquadra-se na autorização para repositórios sem licença e permanece com `spdx=NO_LICENSE_DETECTED`.

## Critérios de aceitação

- **AC1 — Proveniência:** `federation/video_studio_install_r1464.py` registra URL, branch, commit fixado, licença, data da autorização, caminho local e finalidade dos quatro repositórios.
- **AC2 — Instalação real:** os quatro diretórios existem em `external/video-studios/`, são repositórios Git e o `HEAD` confere com o commit capturado por `git ls-remote` em 2026-12-20:
  - `ai-short-drama` — `a1a00d3949fedd74edb6830a79d189a2c76920db`
  - `ViMax` — `6a7cccfd9c09e06d225f37ea4f66bdfbeb27dd55`
  - `Toonflow-app` — `51faf98863adbcdfce8058bd8cf01cc772f4f53f`
  - `COR-DO-SOLO` — `fa212aacbabf831fa11bb393508074577abce379`
- **AC3 — Sem efeito colateral:** hashes de `opencode.json` e `federation/activated.json` inalterados; zero MCPs, agentes ou skills registrados; nenhum `install`, `enable` ou `activate` executado.
- **AC4 — Sem execução de terceiros:** nenhum `pip install`, `pnpm install`, `npm install`, script de setup, hook, modelo baixado ou chamada de API de geração é executado. Arquivos sensíveis (`package.json`, `requirements*.txt`, `pyproject.toml`, `setup.sh`, `hooks/`) são apenas inventariados.
- **AC5 — Testes:** `.venv/bin/python -m pytest tests/test_r1464_*.py -q` GREEN; suítes R1461–R1463 permanecem GREEN.

## Fora de escopo

- Executar dependências, servidores, modelos, repositórios ou comandos de geração dos projects instalados.
- Registrar os repositórios como MCP, agente ou skill do Core.
- Alterar `opencode.json`, `federation/activated.json`, catálogos ou`.opencode/skills`.
- Declarar que os estúdios estão operacionais no Core — a instalação é de código-fonte auditado, não de runtime integrado.

## Evidência

- `git ls-remote` realizado em 2026-12-20 para os quatro repositórios.
- API do GitHub limitada (403) durante a auditoria final; licenças dos três primeiros repos já verificadas na R1463, e `COR-DO-SOLO` verificado pelo HTML público e ausência de LICENSE na árvore exibida.
- `external/` é o diretório já usado pelo Core para snapshots de terceiros.
