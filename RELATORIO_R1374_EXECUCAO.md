# RELATORIO_R1374_EXECUCAO — Piper real em WSL2

Data da execução: 2026-11-29  
Spec: `SPEC-935-R1374`  
Solicitação: testar e vocalizar uma frase curta do OpenCode.

## Ações concluídas

1. Instalado no `.venv` do projeto, sem `sudo`: `piper-tts==1.8.0`,
   `onnxruntime==1.32.0`, `pathvalidate==3.3.1` e dependências requeridas.
2. Baixada pelo downloader oficial a voz `pt_BR-faber-medium` para
   `~/.cache/piper-voices`.
3. Sintetizada pelo `integrations.opencode_voice_bridge` a frase:
   “Teste de voz do OpenCode. O Piper está funcionando no WSL dois.”
4. O WAV foi reproduzido pelo fallback PowerShell interop do Windows através do
   WSLg. Retorno do player: `executed: true`, `returncode: 0`.

## Evidências locais

- Voz ONNX: `~/.cache/piper-voices/pt_BR-faber-medium.onnx` — 63.221.984
  bytes — SHA-256
  `75e913eb463db0b6ac7ddf68d3e4c9ac19ace36dc3b710a81039b448352b8ffc`.
- Configuração de voz: `~/.cache/piper-voices/pt_BR-faber-medium.onnx.json` —
  6.257 bytes — SHA-256
  `6b6801319e5a70aa4d75c63343515f55d1cd671ecd1ac511586bc16216812261`.
- Áudio: `/tmp/opencode/r1374-piper-faber.wav` — WAV mono PCM 16-bit,
  22.050 Hz, 105.728 frames, 4,795 s, 211.500 bytes — SHA-256
  `34c515806d77e0a0d2a98b87129e31385d33c905410add708622d9569d70565a`.
- Texto: `/tmp/opencode/r1374-message.txt`.
- JSON da síntese: `/tmp/opencode/r1374-synthesis.json`.
- Jogador acionado: `/mnt/c/WINDOWS/System32/WindowsPowerShell/v1.0/powershell.exe`;
  `executed: true`, `returncode: 0`.
- Configuração OpenCode antes e depois:
  `~/.config/opencode/opencode.json` SHA-256
  `d9c0d7138de3cd93f4d36322e918a5ccbd7ada171118f88cbabf1c9c965ae4d4`;
  idêntica antes/depois.
- Regressões após instalação: 30 passed, 1 warning.
- `doctor`: 22 checks, 16 pass, 6 warn, 0 fail.

## Limites

O processo de reprodução terminou com código zero, mas isso não comprova que
uma pessoa ouviu o áudio nem avalia naturalidade, pronúncia ou qualidade
perceptual. Não fiz escuta humana. O motor e a voz foram instalados localmente;
a configuração global do OpenCode permaneceu intacta.

Para `pt_BR-faber-medium`, o `MODEL_CARD` informa dataset CC0, porém a cadeia de
treinamento deriva de `hifi_tts_92`/Reader 92 sob CC BY 4.0. A documentação
oficial do Piper pede atribuição para essa base e não concede licença própria
sobre os pesos. Isso não é parecer jurídico.

## Reexecução solicitada

O teste focado foi repetido: **30 passed, 1 warning**. A ponte sintetizou e
acionou novamente o player PowerShell para a mesma frase; `executed: true`,
`returncode: 0`. Segundo artefato: `/tmp/opencode/r1374-piper-faber-rerun.wav`,
4,818 s, 212.524 bytes, SHA-256
`e270ead47d718ce7e6cbf8b72797034c4f4cb291984c6d2d8a9511eb8ed504e1`.
O hash de `~/.config/opencode/opencode.json` continuou
`d9c0d7138de3cd93f4d36322e918a5ccbd7ada171118f88cbabf1c9c965ae4d4`.
Como na execução inicial, código zero do player não substitui escuta humana.
