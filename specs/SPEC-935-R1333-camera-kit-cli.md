---
spec_id: SPEC-935-R1333
title: CLI offline para kit de câmeras MediaMTX
component: projects.camera_kit.cli
status: green
test_file: tests/test_r1333_camera_kit_cli.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1333-ARTIFACTS:
      - tests/test_r1333_camera_kit_cli.py::test_cli_generates_artifacts_without_secrets
    R1333-FAILCLOSED:
      - tests/test_r1333_camera_kit_cli.py::test_cli_fails_closed_on_missing_secret
    R1333-IDEMPOTENT:
      - tests/test_r1333_camera_kit_cli.py::test_cli_is_idempotent
    R1333-VALIDATE:
      - tests/test_r1333_camera_kit_cli.py::test_cli_rejects_invalid_camera_config
    R1333-REPORT:
      - tests/test_r1333_camera_kit_cli.py::test_cli_report_is_redacted_and_offline
---

# SPEC-935-R1333 — CLI offline para kit de câmeras MediaMTX

## Objetivo

Fornecer um projeto funcional e profissional, em
`projects/camera_kit/`, que use os adaptadores das specs R1329 e R1331 para
gerar, a partir de uma configuração local sem segredos, um conjunto de
artefatos prontos para inspeção: `mediamtx.yml`, `mediamtx.env` (modo `0600`),
`viewer.html` e `report.json` redigido. A CLI não acessa rede, não inicia o
MediaMTX e não grava credenciais além das variáveis de ambiente no arquivo
protegido.

## Contrato

1. `python -m camera_kit.cli --config <json> --out <dir>` lê uma lista de
   câmeras com `name`, `host`, `port`, `path`, `username` e `secret_env`.
   A senha nunca vem do JSON: `SecretRef` lê a variável indicada.
2. A CLI produz `mediamtx.yml` sem credencial, `mediamtx.env` contendo somente
   `MTX_PATHS_<NOME>_SOURCE` com modo `0600` em POSIX, `viewer.html` com
   iframe por câmera e `report.json` com nomes, URLs WHEP e estado redigido.
3. Segredo ausente, nome inválido/duplicado ou configuração malformada fazem a
   CLI terminar com código diferente de zero e mensagem sem valor sensível.
4. Execuções repetidas sobre o mesmo diretório são idempotentes: cada câmera
   gera exatamente uma variável de ambiente, sem duplicatas.
5. Nenhuma função da CLI abre socket, baixa arquivo ou inicia processo externo.

## Critérios de aceitação executáveis

- `R1333-ARTIFACTS`: a CLI gera os quatro artefatos com conteúdo correto e
  sem credencial no YAML.
- `R1333-FAILCLOSED`: ausência de segredo gera falha sem vazamento.
- `R1333-IDEMPOTENT`: duas execuções não duplicam variáveis.
- `R1333-VALIDATE`: configuração inválida é recusada.
- `R1333-REPORT`: o relatório é redigido e a CLI não faz rede.

## Limites e não objetivos

- Não baixar, instalar ou executar o binário MediaMTX.
- Não acessar câmera real, nem usar o convite informado no chat.
- Não implementar serviço HTTP, autenticação de leitores, gravação, ONVIF ou
  verificação WebRTC em navegador.
- Testes são offline e usam diretórios temporários.

## Verificação

Registrar RED antes da implementação e GREEN depois. Executar
`tests/test_r1333_camera_kit_cli.py`, a própria CLI em modo de demonstração,
`doctor` no `.venv` e `git diff --check`.
