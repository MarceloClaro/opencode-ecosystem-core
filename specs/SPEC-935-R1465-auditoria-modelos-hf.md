# SPEC-935-R1465 — Auditoria de modelos de vídeo no Hugging Face

- **Status:** implemented — 4 testes GREEN; suíte R1461–R1465 = 27 GREEN; metadados auditados, zero download
- **Data:** 2026-12-20
- **Depende de:** SPEC-935-R1463, SPEC-935-R1464

## Contexto

O operador forneceu uma tabela de modelos de vídeo para a pilha "Dramaturgo v6" e pediu para instalar todos os disponíveis para leitura e auditoria. Como alguns pesos passam de 100 GB e vários repositórios declaram `license: other`, esta spec registra **somente metadados** obtidos da API pública do Hugging Face em 2026-12-20. Nenhum peso, configuração, tokenizer ou arquivo de modelo é baixado. Nenhum repositório é registrado como MCP, agente ou skill.

## Critérios de aceitação

- **AC1 — Ledger determinístico:** `federation/hf_model_audit_r1465.py` expõe `build_model_audit()` com 9 entradas, cada uma com `requested_as`, `hub_id`, `available`, `sha`, `license`, `gated`, `disposition`, `source` e `note`.
- **AC2 — Discrepâncias preservadas:** `Lightricks/LTX-2.5` e `unsloth/LTX-2.5-GGUF` têm `license=other` e `disposition=pending_authorization`; **não** herdam a autorização Apache-2.0 de `Lightricks/LTX-Video` (repo distinto, auditado na R1463). `tencent/HunyuanVideo-1.5` e `MiniMaxAI/MiniMax-H3` também ficam `pending_authorization` por `other`. Os quatro repos Wan2.2 (`Wan-AI/Wan2.2-I2V-A14B`, `lightx2v/Wan2.2-Distill-Models`, `QuantStack/Wan2.2-I2V-A14B-GGUF`) e os dois `ai-forever/KandinskyVideo*` são `authorized` por `apache-2.0`.
- **AC3 — Item inexistente:** `Kandinsky 6.0 Video` é registrado como `available=false`, com nota explicando que o Hub contém apenas `ai-forever/KandinskyVideo` (2023) e `ai-forever/KandinskyVideo_1_1` (2024), ambos `apache-2.0` — a alegação de licença MIT da tabela não foi confirmada. Nenhum modelo é inventado.
- **AC4 — Sem efeito colateral:** hashes de `opencode.json` e `federation/activated.json` inalterados; `weights_downloaded=[]`, `scripts_executed=[]`, `mcp_installed=[]`, `agents_registered=[]`, `skills_registered=[]`.
- **AC5 — Testes:** `.venv/bin/python -m pytest tests/test_r1465_*.py -q` GREEN; suítes R1461–R1464 permanecem GREEN.

## Fora de escopo

- Download de pesos, tokenizers, GGUF, LoRAs ou qualquer artefato binário do Hub.
- Aceitação de regimes `other`, "Tencent Community", "MiniMax H3 Community" ou "LTX-2.x/Comercial" — exigem decisão explícita do operador.
- Instalação de runtime, GPU, ComfyUI, diffusers ou dependências dos modelos.
- Alteração em `opencode.json`, `federation/activated.json` ou catálogos.

## Evidência

- API pública `https://huggingface.co/api/models/{id}`, consultada em 2026-12-20, com SHA, `lastModified`, `cardData.license`, `gated`, `downloads`, `likes` e contagem de arquivos de peso.
- Busca `https://huggingface.co/api/models?search=...` para Kandinsky 6.0 Video, MiniMax H3 e HunyuanVideo 1.5.
- Regime `other` é tratado como **não autorizado** até decisão explícita; ausência de SPDX não é domínio público.
