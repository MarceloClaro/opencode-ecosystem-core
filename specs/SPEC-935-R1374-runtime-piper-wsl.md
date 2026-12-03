---
spec_id: SPEC-935-R1374
title: Validação operacional autorizada de TTS Piper em WSL2
component: integrations.opencode_voice_bridge; .venv; ~/.cache/piper-voices
status: implemented
depends_on:
  - SPEC-935-R1371
---

# SPEC-935-R1374 — Teste operacional e vocalização Piper no WSL2

## Objetivo

Após solicitação explícita do usuário, instalar o motor Piper no ambiente
virtual local, obter uma voz pt_BR do Hugging Face, sintetizar uma frase de
teste e acionar o player WSLg disponível. Não alterar configuração global do
OpenCode nem alegar escuta humana.

## Limites

- Permitidas apenas alterações no `.venv` do projeto, no cache local
  `~/.cache/piper-voices` e no WAV de teste em `/tmp/opencode`.
- Não usar `sudo`, não alterar `~/.config/opencode`, não enviar texto a serviços
  remotos, não instalar peso de voz por clonagem nem tocar conteúdo sensível.
- A frase é fixa e não sensível: “Teste de voz do OpenCode. O Piper está
  funcionando no WSL dois.”
- Resultado de player com código zero demonstra execução do player, não prova
  que uma pessoa ouviu ou avaliou a qualidade perceptual.

## Critérios de aceitação executáveis

- `C1` Instalar `piper-tts` no `.venv` local sem usar sudo e confirmar que `piper` e `onnxruntime` importam.
- `C2` Baixar a voz `pt_BR-faber-medium` para `~/.cache/piper-voices` e confirmar presença de modelo ONNX, configuração JSON e MODEL_CARD/licença consultada.
- `C3` Sintetizar a frase fixa com `integrations.opencode_voice_bridge` em motor Piper e validar WAV PCM não vazio, sample rate e duração positiva.
- `C4` Acionar reprodução pelo player disponível no WSLg e registrar comando, player, código de saída e resultado; não inferir escuta humana.
- `C5` Confirmar que configuração global OpenCode não foi alterada e registrar limitações e hashes do WAV/modelo.

## Evidência requerida

Comandos e códigos de saída, caminhos e tamanhos dos arquivos, metadados do
WAV, SHA-256, player escolhido e hash da configuração OpenCode antes/depois.
Se instalação, download, síntese ou player falhar, interromper o próximo estágio,
registrar a falha e não declarar vocalização completa.

## Registro de execução — 2026-11-29

- `C1`: instalado no `.venv`, sem sudo. `piper-tts==1.8.0`,
  `onnxruntime==1.32.0`; ambos importam e `piper.PiperVoice` existe.
- `C2`: downloader oficial concluiu `pt_BR-faber-medium`. Arquivos no cache:
  ONNX `63.221.984` bytes, JSON `6.257` bytes. SHA-256 ONNX
  `75e913eb463db0b6ac7ddf68d3e4c9ac19ace36dc3b710a81039b448352b8ffc`;
  SHA-256 JSON
  `6b6801319e5a70aa4d75c63343515f55d1cd671ecd1ac511586bc16216812261`.
  O modelo card e a documentação oficial de licenças/comercial foram
  consultados; atribuição de Hi-Fi TTS/Reader 92 é necessária para faber.
- `C3`: síntese Piper pelo bridge completou sem erro. WAV mono PCM 16-bit,
  22.050 Hz, 105.728 frames, 4,795 s, 211.500 bytes. SHA-256
  `34c515806d77e0a0d2a98b87129e31385d33c905410add708622d9569d70565a`.
  Texto sintetizado: “Teste de voz do OpenCode. O Piper está funcionando no
  WSL dois.”
- `C4`: reprodução tentada pelo fallback PowerShell interop do Windows
  (`/mnt/c/WINDOWS/System32/WindowsPowerShell/v1.0/powershell.exe`); retorno
  `executed: true`, `returncode: 0`. Isso demonstra que o processo do player
  terminou sem erro; não é evidência de escuta humana ou qualidade perceptual.
- `C5`: SHA-256 de `~/.config/opencode/opencode.json` antes e depois idêntico:
  `d9c0d7138de3cd93f4d36322e918a5ccbd7ada171118f88cbabf1c9c965ae4d4`.
  WAV e manifestos de execução em `/tmp/opencode/`.
- Regressão após instalação: 30 passed, 1 warning. `doctor`: 22 checagens,
  16 pass, 6 warn, 0 fail. `git diff --check`: limpo.

Limite: execução do player não prova saída audível nos alto-falantes, escuta
humana ou naturalidade. Nenhuma dessas alegações é feita.

### Reexecução solicitada

Regressão repetida: 30 passed, 1 warning. Nova síntese foi reproduzida pelo
PowerShell interop: `executed: true`, `returncode: 0`. WAV
`/tmp/opencode/r1374-piper-faber-rerun.wav`, 4,818 s, 212.524 bytes, SHA-256
`e270ead47d718ce7e6cbf8b72797034c4f4cb291984c6d2d8a9511eb8ed504e1`.
O hash da configuração global permaneceu inalterado.
