# SPEC-935-R1463 — Continuidade narrativa nativa para o editor de vídeo

- **Status:** implemented — 7 testes GREEN; nenhum artefato externo instalado ou ativado
- **Data:** 2026-12-20
- **Depende de:** SPEC-935-R1024, SPEC-935-R1042, SPEC-935-R1462

## Contexto

O operador autorizou **AGPL-3.0 e MIT** como licenças aceitáveis. A auditoria dos 14 repositórios colados (13 de vídeo + `firecrawl/cli`) mostrou:

- **Autorizados:** `HKUDS/ViMax` (MIT), `HBAI-Ltd/Toonflow-app` (MIT, apesar de o texto do operador dizer Apache-2.0), `Hao0321/ai-short-drama` (MIT) e `firecrawl/firecrawl-claude-plugin` (MIT no `LICENSE`/API e AGPL-3.0 no README — ambos agora autorizados).
- **Pendente de autorização explícita:** `Lightricks/LTX-Video`, `Wan-Video/Wan2.2` e `62656456/ai-film-skills` (Apache-2.0). A authorization atual cobre apenas AGPL-3.0 e MIT.
- **Autorizados adicionalmente pelo operador em 2026-12-20 para instalação:** `chatfire-AI/huobao-drama` (CC BY-NC-SA 4.0 — uso não comercial e share-alike), `waooAI/waoowaoo` (Elastic License 2.0 — sem serviço gerenciado a terceiros), `dramaclaw/dramaclaw`, `showlab/MovieAgent`, `Anil-matcha/Open-AI-Micro-Drama-Generator` e `PAMPAS-Lab/awesome-ai-short-drama` (sem LICENSE detectável/NOASSERTION; ausência de arquivo não é domínio público).
- **Ampliado em 2026-12-20:** o operador também autorizou **Apache-2.0** (`Lightricks/LTX-Video`, `Wan-Video/Wan2.2`, `62656456/ai-film-skills`) e **ISC** (`firecrawl/cli`). Todos os 14 repositórios auditados passam a `authorized`; nenhum regime permanece pendente nesta spec. A autorização é decisão do operador, não parecer jurídico.

O Core já possui `ffmpeg-skill`, `video-editor-universal`, `video-director-qa`, `code-video-visual-qa`, `video_edit_plan.py`, `video_editor.py`, `video_editor_advanced.py` e 20 specs de vídeo. O gap real não é renderização: é **continuidade de série** — bíblia de série, registro de entidades, arco de episódio, dívida de payoff, cliffhanger rastreável e validação de plano de planos (shot-to-clip), que hoje só aparece como menção informal em skills.

## Critérios de aceitação

- **AC1 — Ledger de licenças:** `federation/video_license_ledger_r1463.py` expõe `build_license_ledger()` com os 14 repositórios, `spdx`, origem da licença, `disposition` e razão. O campo `authorized_by_operator` lista AGPL-3.0, MIT, CC-BY-NC-SA-4.0, Elastic-2.0, `NO_LICENSE_DETECTED`, Apache-2.0 e ISC. Todos os 14 itens são `authorized`; restrições de uso (não comercial, sem hosted service) são registradas mesmo assim.
- **AC2 — Contrato nativo:** `integrations/video_series_continuity.py` implementa `validate_series_bible`, `build_episode_arc`, `validate_shot_continuity` e `handoff_from_plan`. Tudo é determinístico, com SHA-256 e bloco `verification` (`local_observation`, `externally_validated=false`, `confidence_promoted=false`).
- **AC3 — Anti-duplicação:** zero arquivos dos repositórios colados são copiados, zero MCPs/agentes/skills novos são registrados e nenhum `install`, `enable` ou `activate` é executado. Hashes de `opencode.json` e `federation/activated.json` permanecem inalterados.
- **AC4 — Integração segura:** `handoff_from_plan` usa `integrations.video_edit_plan.validate_plan`, rejeita planos inválidos e devolve um relatório *sidecar*; não altera o plano nem o esquema R1024.
- **AC5 — Testes:** `.venv/bin/python -m pytest tests/test_r1463_*.py -q` GREEN; suítes R1461 e R1462 continuam GREEN.

## Fora de escopo

- Instalar, clonar, executar ou importar código dos repositórios auditados.
- Baixar modelos, chamar APIs de geração, renderizar vídeo ou substituir o FFmpeg/Remotion do Core.
- Adotar repositórios Apache-2.0 sem nova autorização do operador.
- Declarar qualidade estética, aceite de plataforma ou validação externa.

## Evidência

- API pública do GitHub e arquivos `LICENSE`/`package.json` consultados em 2026-12-20.
- `README.md` e `SKILL.md` de `Hao0321/ai-short-drama` lidos somente para identificar padrões conceituais; nenhum texto, schema ou script foi copiado.
- `integrations/video_edit_plan.py` e `integrations/video_reference_contract.py` inspecionados para delimitar o gap e evitar duplicação.
