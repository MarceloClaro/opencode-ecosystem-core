---
spec_id: SPEC-935-R1329
title: Adaptador MediaMTX para fontes RTSP com cofre local
component: integrations.mediamtx_adapter
status: green
test_file: tests/test_r1329_mediamtx_adapter.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1329-CONFIG:
      - tests/test_r1329_mediamtx_adapter.py::test_config_is_generated_without_credentials_and_loopback_api
    R1329-SECRET:
      - tests/test_r1329_mediamtx_adapter.py::test_secret_ref_reads_env_and_file_but_redaction_hides_value
      - tests/test_r1329_mediamtx_adapter.py::test_missing_secret_fails_closed
    R1329-REJECT:
      - tests/test_r1329_mediamtx_adapter.py::test_invite_link_and_invalid_path_are_rejected
    R1329-VIEWER:
      - tests/test_r1329_mediamtx_adapter.py::test_viewer_html_and_whep_url_are_built_without_secrets
    R1329-HEALTH:
      - tests/test_r1329_mediamtx_adapter.py::test_health_probe_distinguishes_online_offline_not_configured_unreachable
    R1329-COMPAT:
      - tests/test_r1329_mediamtx_adapter.py::test_publisher_paths_omit_source_on_demand
---

# SPEC-935-R1329 — Adaptador MediaMTX para fontes RTSP com cofre local

## Objetivo e autorização

Fornecer, no Core OpenCode, um adaptador Python que gere configuração do
MediaMTX para câmeras IP acessíveis por RTSP/RTSPS, mantenha credenciais fora do
arquivo `mediamtx.yml`, produza a página de leitura WebRTC e consulte o estado
do servidor pela Control API. A decisão do operador em 27/11/2026 foi:
adaptador no Core, RTSP genérico sem convite e apenas adaptações locais
(`superpowers-sdd-tdd`, cartão `plugin-superpowers`). Nenhum plug-in remoto foi
instalado e nenhum binário do MediaMTX foi baixado ou executado por esta spec.

## Escopo observado e proveniência

- Repositório oficial: `https://github.com/bluenviron/mediamtx` (documentação
  consultada em 27/11/2026, ramo `main` e docs da versão 1.21.4).
- O servidor aceita sobrescrever qualquer parâmetro por variáveis `MTX_*`;
  mapas usam underscores, por exemplo `MTX_PATHS_TEST_SOURCE`. É isso que
  permite manter a URL com credencial fora do arquivo de configuração.
- A Control API fica em `apiAddress` (padrão `:9997`), é desligada por padrão e
  por escopo é acessível somente por localhost. A rota de leitura WebRTC é
  `http://<host>:8889/<path>` e o endpoint WHEP é
  `http://<host>:8889/<path>/whep`.
- Um link `share.yoosee.com/...` é convite do aplicativo Yoosee, não é fonte de
  vídeo. `InviteCode`, `DeviceID`, `Permission` e `ExpireTime` não são entradas
  desta spec e não devem aparecer em config, teste, log ou relatório.

## Contrato

1. `CameraSource` descreve `name`, `host`, `port`, `path`, `scheme`, `username`,
   `password_ref` e `transport`. Nomes aceitos: `[A-Za-z0-9_-]+`, sem duplicatas.
   `scheme` é `rtsp` ou `rtsps`. A URL completa é montada somente em memória.
2. `SecretRef` aponta para uma variável de ambiente ou para um arquivo local de
   cofre. A leitura falha fechado quando a variável não existe, quando o arquivo
   não existe ou quando o arquivo não tem modo `0600` em POSIX. O valor secreto
   nunca entra em `__repr__`, na configuração gravada nem na saída redigida.
3. `render_config(...)` devolve texto YAML com `api: true`,
   `apiAddress: 127.0.0.1:9997`, `rtsp`, `webrtc`, um `paths.<name>` por câmera,
   `source: publisher` como placeholder inofensivo e transporte escolhido.
   Nesse modo o YAML não emite `sourceOnDemand`: o MediaMTX v1.21.4 rejeita
   essa combinação com `ERR: 'sourceOnDemand' is useless when source is
   'publisher'` (achado na execução real autorizada em 27/11/2026). As URLs
   reais com credencial ficam apenas no mapa `env`, com chaves
   `MTX_PATHS_<NOME>_SOURCE`. Protocolos não usados (HLS, RTMP, SRT, MoQ,
   playback, pprof, metrics) são desligados explicitamente.
4. `RenderedConfig.redacted()` mostra as chaves de ambiente com valor
   `<redacted>`; `str`/`repr` do objeto não revelam nenhuma credencial.
5. `viewer_html(...)` gera iframe por câmera apontando para
   `http://<host>:8889/<name>`, com escape HTML do nome; `whep_url(...)`
   devolve `http://<host>:8889/<name>/whep`. Nenhuma função aceita ou emite
   segredo.
6. `probe_health(...)` consulta `GET /v3/paths/get/<name>` com `opener`
   injetável e timeout curto, sem credenciais. O resultado distingue
   `online`, `configured_offline`, `not_configured` (404) e `unreachable`
   (falha de rede/HTTP), preservando a distinção entre "câmera sem
   configuração" e "sem sinal", sem inferir que o vídeo está sendo exibido.
7. Falhas de validação usam `ValueError`/`SecretUnavailable` com mensagem que
   não inclui o valor secreto nem o código do convite.

## Critérios de aceitação executáveis

- `R1329-CONFIG`: a configuração gerada não contém credencial, liga API em
  loopback e WebRTC, cria um caminho por câmera e desliga protocolos não usados.
- `R1329-SECRET`: `SecretRef` lê ambiente e arquivo `0600`, e a visualização
  redigida oculta o valor; ausência de segredo falha fechado.
- `R1329-REJECT`: links de convite/http e nomes de caminho inválidos ou
  duplicados são recusados antes de qualquer renderização.
- `R1329-VIEWER`: HTML e URL WHEP são montados com escape e sem segredo.
- `R1329-HEALTH`: o probe separa os quatro estados sem lançar exceção e sem
  enviar credenciais.
- `R1329-COMPAT`: o YAML gerado não contém `sourceOnDemand` em caminhos com
  `source: publisher`, combinação rejeitada pelo MediaMTX v1.21.4.

## Limites e não objetivos

- Esta spec, por si só, não baixa nem executa o binário. Em 27/11/2026 o
  operador autorizou separadamente a instalação oficial do v1.21.4 em
  `/tmp/opencode/mediamtx`; a execução em loopback sem fontes revelou o defeito
  `sourceOnDemand` corrigido aqui. Ainda não há exposição além de loopback,
  câmera real ou configuração de firewall.
- Não acessar câmera real, não usar o convite Yoosee informado pelo usuário e
  não registrar `InviteCode`, `DeviceID`, `Permission` ou `ExpireTime`.
- Não implementar autenticação de leitores, gravamento, ONVIF, descoberta de
  dispositivo, painel com estado persistente nem verificação WebRTC em
  navegador. Expor o servidor além do loopback exige decisão e controle de
  acesso separados.
- Testes são offline, com fixtures sintéticas e `opener` falso; nenhum teste
  contacta rede, câmera ou servidor MediaMTX.
- Configuração local não comprova reprodução, codec compatível, autorização de
  proprietário nem funcionamento do WebRTC.

## Verificação

Registrar RED antes da implementação e GREEN depois. Executar
`tests/test_r1329_mediamtx_adapter.py`, o `doctor` do Core no `.venv` e
`git diff --check`. Registrar ciclo evolutivo e lição no MetaBus ao concluir,
separando evidência observada de verificação pendente em navegador/câmera real.
