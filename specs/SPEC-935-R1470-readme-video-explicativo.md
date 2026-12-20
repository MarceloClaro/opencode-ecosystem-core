---
spec_id: SPEC-935-R1470
title: README com vídeo explicativo do Core em GIF e registro dos pacotes de skills R1468-R1469
component: docs.core-intro; integrations.core_intro_gif_r1470
status: specified
test_file: tests/test_r1470_readme_core_intro.py
depends_on:
  - SPEC-935-R1468
  - SPEC-935-R1469
---

# SPEC-935-R1470 — Vídeo explicativo do Core em GIF no README

- **Status:** specified
- **Data:** 2026-12-20
- **Depende de:** SPEC-935-R1468, SPEC-935-R1469
- **Pedido do operador:** atualizar o `README.md`, gerar um vídeo explicativo do Core, compilar em GIF e inseri-lo no README como em `MarceloClaro/COR-DO-SOLO`.

## Contexto

O `COR-DO-SOLO` exibe no README um GIF de demonstração com `<img src="docs/demo.gif" ... width="100%">`. O Core ainda não tem peça animada equivalente. O gerador `integrations/core_intro_gif_r1470.py` renderiza 144 quadros determinísticos com PIL (ciclo Perceber → Especificar → Delegar → Executar → Verificar → Refletir e a tríade SDD/TDD/Evidência), codifica o GIF com paleta otimizada via ffmpeg e mantém o MP4 H.264 como vídeo-fonte. Não há rede nem narração; o texto é PT-BR.

## Critérios de aceitação executáveis

- `AC1`: `docs/core-intro.gif` existe, é GIF animado 800×450 a 8 fps com 368 quadros (~46 s), `loop=0` e no máximo 8 MB.
- `AC2`: `docs/core-intro.mp4` existe como vídeo H.264 960×540 a 12 fps com 552 quadros.
- `AC3`: `README.md` referencia o GIF com `<img src="docs/core-intro.gif"` e texto alternativo descritivo, e registra os pacotes `youtube-agent-skill` e `drama-skills`.
- `AC4`: `render_frame(40)` é determinístico (duas chamadas produzem bytes idênticos), retorna RGB 960×540, e `TOTAL_FRAMES=552`.
- `AC5`: Os hashes de `opencode.json` (`1c055dea8d2c1906799775145c04a142f8763acb1362822075ed142cb5d583d8`) e `federation/activated.json` (`f88eff64f56910b35ec0bf461b6c846d1bb3062cc60dd14fda42dcf820a6cbd4`) permanecem inalterados e nada é escrito no diretório home.
- `AC6`: `.venv/bin/python -m pytest tests/test_r1470_readme_core_intro.py -q` GREEN e `.venv/bin/python -m marceloclaro.cli doctor` termina com `checks_failed=0`.

## Evidência

- Execução local em 2026-12-20: `gif` 369.157 bytes, `mp4` 403.077 bytes; `ffprobe` do MP4: `h264`, 960×540, 12/1 fps, 144 quadros.
- O ffmpeg local não possui `libx264`; usa-se `libopenh264` para o MP4.
