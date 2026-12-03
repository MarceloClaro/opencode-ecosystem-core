---
name: rea-video-cli
description: Análise local de vídeo com rea-video sob MarceloClaro, CLI e MCP; status, doctor, summary e decompose autorizado, sem geração paga ou instalação automática (R1116/R1326).
metadata:
  version: "2.0.0"
  spec_id: "SPEC-935-R1326"
  status: "implemented"
  test_file: "tests/test_r1326_rea_video_core.py"
---

# rea-video-cli — Análise local sob o primário MarceloClaro

## Objetivo
Expor o `rea-video` ao Core como ferramenta externa de análise de vídeo, sem
instalar nada, sem chamar provedores pagos e sem executar `remake-run`.

O adaptador não escreve no vídeo de entrada. A execução autorizada produz um
pacote em saída delimitada, com hashes; o perfil não é sandbox de sistema.

## Escopo
### Em escopo
- Primário: `MarceloClaroOrchestrator.rea_video_action(config)`; fachada
  `integrations.rea_video_service`; adaptador `integrations.rea_video_cli`.
- CLI canônica: `.venv/bin/python -m marceloclaro.cli rea-video status`.
- MCP `ecosystem-network`: `ecosystem_rea_video(config)`; reconectar o servidor
  após atualizar o Core para carregar a ferramenta.
- `status`: localiza o binário (`REA_VIDEO_BIN` ou PATH), sem executar `--help`.
- `doctor`: confere presença de binário, `ffmpeg`, `ffprobe` e acesso à saída.
- `decompose`: executa `rea-video decompose <video> -o <out>` com `--yes`;
  `--dry-run` mostra o argv sem executar.
- `summary`: lê `breakdown.json` atual (`base.label/confidence`) ou legado;
  conta shots, tipos, baixa confiança, incertezas e disputas, sem subprocesso.
- Inventário de artefatos com SHA-256 (`VIDEO.md`, `breakdown.json`,
  `report.html`, `report.md`, `storyboard.jpg`, `audio.png`) e contagem de
  `shots/` e `stems/`.

### Fora de escopo
- Instalar `rea-video`, `ffmpeg`, modelos de VLM/OCR/ASR ou dependências.
- Executar `remake-run`, `remake-plan`, `capsule-draft`, `assemble` ou qualquer
  comando que chame provedor pago.
- Modificar o vídeo de entrada.
- Promover confiança ou declarar qualidade/autoria do vídeo.

## Integração com Core
Consultar `docs/REA_VIDEO.md` e a spec R1326. O primário registra apenas
operação, status e hashes no MetaBus, não o texto de relatórios. Não contornar
esta entrada usando comandos upstream para habilitar modelos ou geração.

Os principais comportamentos são:
- `status`/`doctor` padrão não executam; `summary` só lê o JSON. A observação
  do primário pode persistir no MetaBus. A sonda legada `status(run_help=True)`
  executa código e não é exposta pela fachada.
- `decompose` sem `--yes` é bloqueado.
- `decompose --dry-run` não cria o diretório de saída nem executa o binário.
- Saída só é permitida dentro de raízes autorizadas (`out/` do cwd e
  `/tmp/opencode` por padrão).
- Subprocesso usa lista de argumentos, `shell=False`, timeout e ambiente
  mínimo; não herda credenciais nem preferências. HOME/cache/TMP e cwd são
  temporários dentro da saída; timeout/cancelamento encerram o grupo POSIX.
- O perfil sempre usa `--no-vlm --no-whole --no-stems --no-asr --no-ocr
  --no-speakers --no-survey --no-moments --no-packaging`. Recursos dependentes
  de modelos ficam indisponíveis. VLM e passthrough de ambiente são bloqueados;
  extras só podem repetir flags de desativação. Não existe argv livre no MCP.
- Isso não é sandbox: upstream ainda pode ler o `.env` da sua instalação.
  Exigir executável confiável e sem credenciais; não prometer bloqueio de rede.
- `remake-run` é bloqueado com erro explícito.
- Resultado distingue `installation_only` de `local_observation` e preserva
  `externally_validated = false`, `confidence_promoted = false`.
- Exit code zero sem VIDEO.md e breakdown.json válido não é sucesso completo.

## Testes
- `tests/test_r1326_rea_video_core.py` e regressão `tests/test_rea_video_cli.py`.
- Usam executáveis herméticos, não o rea-video real. Não comprovam precisão,
  desempenho ou qualidade; instalação/runtime reais continuam separados.
- Origem Apache-2.0 fixada e hasheada em `integrations/rea_video_source.json`.
  A licença do código não licencia mídia, músicas, imagens ou pesos.

## Riscos e mitigação
| Risco | Mitigação |
|---|---|
| Custo por `remake-run` | Comando não exposto; erro explícito |
| Download de modelos | Flags de desativação explícitas; não há instalador no Core |
| Vazamento de chave | Ambiente mínimo, preferências isoladas, --env-file bloqueado |
| Escrita fora do destino | Raízes autorizadas; não substitui sandbox do SO |
| Saída parcial | Inventário pós-execução + exit code + timeout |
| Confundir análise com validação | Bloco `verification` em todo resultado |
