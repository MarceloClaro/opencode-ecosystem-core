# SPEC-935-R1466 — Download seletivo de GGUF quantizado leve

- **Status:** specified — fase RED
- **Data:** 2026-12-20
- **Depende de:** SPEC-935-R1465

## Contexto

O operador escolheu "baixar apenas GGUF quantizado leve" e, na mesma rodada, decidiu manter todos os repositórios `license: other` como `pending_authorization`. Isso cria um conflito: o exemplo `unsloth/LTX-2.5-GGUF` é `other` (479 GB no repo) e fica **fora**. Aplica-se o gate mais restritivo.

O único GGUF elegível é `QuantStack/Wan2.2-I2V-A14B-GGUF` (`apache-2.0`, autorizado). O repo inteiro tem 232 GB; esta spec baixa apenas o recorte funcional mínimo do modelo MoE Wan2.2-I2V-A14B: HighNoise Q2_K + LowNoise Q2_K + VAE = **10.855.730.710 bytes (~10,86 GB)**, com 58 GB livres no disco. (Correção de soma em 2026-12-20: a versão anterior registrava 10.859.380.710, 3.650.000 bytes a mais; os três tamanhos individuais e a API do HF confirmam 10.855.730.710.)

Também se registra a decisão do operador de substituir o inexistente "Kandinsky 6.0 Video" por `ai-forever/KandinskyVideo_1_1` (Apache-2.0), sem baixar seus pesos nesta rodada.

## Critérios de aceitação

- **AC1 — Recorte exato:** `federation/gguf_selection_r1466.py` define `SELECTION` com os três arquivos e seus hashes LFS SHA-256 e tamanhos exatos capturados da API em 2026-12-20. Nenhum outro arquivo é baixado.
- **AC2 — Gate de licença:** `unsloth/LTX-2.5-GGUF` e quaisquer repos `other` aparecem em `REJECTED` com `reason="license=other; operador manteve pending"` e não constam em `SELECTION`.
- **AC3 — Verificação:** após o download, cada arquivo existe em `external/models/QuantStack/Wan2.2-I2V-A14B-GGUF/` com tamanho e SHA-256 conferidos; o manifesto `federation/gguf-download-r1466.json` registra `verified=true` somente se todos conferirem.
- **AC4 — Sem runtime:** nenhum `pip install`, servidor, ComfyUI, diffusers, script de terceiros, GPU ou chamada paga é executado. Os GGUF ficam disponíveis para leitura/auditoria, não declarados operacionais.
- **AC5 — Substituição:** o ledger R1465 registra `substituted_by` no item Kandinsky 6.0 apontando para `ai-forever/KandinskyVideo_1_1`, mantendo `available=false` e `not_found` para o item original.
- **AC6 — Testes:** `.venv/bin/python -m pytest tests/test_r1466_*.py -q` GREEN; suítes R1461–R1465 permanecem GREEN; hashes de `opencode.json` e `federation/activated.json` inalterados.

## Evidência

- API `https://huggingface.co/api/models/QuantStack/Wan2.2-I2V-A14B-GGUF?blobs=true`, SHA `6c6717459277`, consultada em 2026-12-20:
  - `HighNoise/...-Q2_K.gguf` — 5.300.957.696 bytes — `8426c0c02a2878f4f20c28a620a1516787045a7a56301f5b6a1d91198c15a8c1`
  - `LowNoise/...-Q2_K.gguf` — 5.300.957.696 bytes — `384b33bfebf1e3277abc2373b9d55d9672e49f3cfa92887161a6c72dd479ec5d`
  - `VAE/Wan2.1_VAE.safetensors` — 253.815.318 bytes — `2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b`
- `huggingface_hub` 2.4.0 disponível no `.venv`; `df -h` = 58 GB livres.
