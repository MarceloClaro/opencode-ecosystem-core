---
spec_id: SPEC-935-R1393
title: Smoke isolado do plugin de voz no host real OpenCode V2
component: integrations.opencode_voice_tui; OpenCode CLI V2
status: implemented
test_file: tests/test_r1393_opencode_v2_real_host_smoke.py
depends_on:
  - SPEC-935-R1379
  - SPEC-935-R1377
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1393-C1:
      - tests/test_r1393_opencode_v2_real_host_smoke.py::test_release_bundle_and_binary_identity
    R1393-C2:
      - tests/test_r1393_opencode_v2_real_host_smoke.py::test_real_host_launch_was_isolated_and_promptless
    R1393-C3:
      - tests/test_r1393_opencode_v2_real_host_smoke.py::test_real_host_loaded_plugin_and_delivered_only_greeting
    R1393-C4:
      - tests/test_r1393_opencode_v2_real_host_smoke.py::test_global_v1_install_and_existing_service_remained_untouched
    R1393-C5:
      - tests/test_r1393_opencode_v2_real_host_smoke.py::test_r1379_regression_suites_have_a_separate_sanitized_receipt
---

# SPEC-935-R1393 — Smoke isolado do plugin de voz no host real OpenCode V2

## Objetivo

Validar o carregamento real do pacote local `integrations/opencode_voice_tui`
em uma versão OpenCode V2 oficial, sem substituir ou atualizar a instalação
OpenCode V1, sem tocar configurações globais e sem enviar prompt a um modelo.
O teste valida carregamento do plugin e entrega da saudação à interface local
da ponte; não pretende validar síntese Piper nem uma sessão de modelo completa.

## Escopo e segurança

- Usar somente o binário CLI `opencode-linux-x64.tar.gz` do release oficial
  `anomalyco/opencode` tag `v2.4.3`, publicado em 2026-11-29, com SHA-256
  `1bf509e8055b00693bf14d1623fd74712a7c6c107565e2acf38044944e7535d7`.
- Baixar/extrair exclusivamente sob `/tmp/opencode/r1393-v2-real/`; confirmar
  hash antes de executar. Não usar `opencode upgrade --major`: esse comando
  remove OpenCode 1. Não escrever em `/usr/local/bin` ou em `~/.config`.
- Definir `HOME`, as raízes `XDG_*` e `TMPDIR` para diretórios temporários
  exclusivos. `OPENCODE_CLI_CONFIG_CONTENT` contém somente o esquema e uma
  entrada do plugin TUI local; `OPENCODE_V2_SPEECH_CAPTURE` aponta para o stub.
- Iniciar em diretório de projeto temporário vazio, sem prompt, modelo,
  credenciais, MCPs externos, comandos de ferramenta ou tarefas do Core.
- Substituir apenas a opção `python` do plugin por um stub temporário que lê a
  entrada padrão e registra texto/argumentos/`cwd`, sem executar a ponte Piper
  real nem acessar credenciais. O stub grava um marcador sintético (não áudio)
  em `--out`; o host carrega o módulo de voz original, cujo cleanup deve
  remover o marcador após o subprocesso.

## Critérios de aceitação executáveis

- `R1393-C1`: o arquivo baixado tem exatamente o SHA-256 oficial acima; o
  executável isolado reporta versão `2.4.3`.
- `R1393-C2`: a TUI interativa real inicia com todas as raízes de estado
  isoladas, incluindo `TMPDIR`, a configuração tem um único plugin local, o
  ambiente não inclui credenciais dos provedores e a única entrada enviada à
  TUI é Ctrl-C depois da captura (sem prompt).
- `R1393-C3`: o host importa o pacote local `./tui`, executa `setup(context)` e
  o log contém os marcadores de leitura/setup do plugin; o stub registra a
  saudação, confirma os argumentos esperados e que seu arquivo sintético de
  saída foi removido pelo plugin.
- `R1393-C4`: após o smoke, `/usr/local/bin/opencode` continua na versão
  observada antes do teste; os arquivos existentes
  `~/.config/opencode/cli.json` e `tui.json` mantêm conteúdo e metadados
  idênticos antes/depois; o processo do serviço V2.2.7 já ativo conserva PID,
  horário de início e comando.
- `R1393-C5`: regressões V2, V1 e Python de R1379/R1377 têm um recibo
  sanitizado com código de saída, contagens e hashes das fontes; nenhum output
  bruto é persistido.

## Evidência de execução observada

- O teste real foi executado em 2026-11-30 com o release oficial `v2.4.3`, em
  pseudo-terminal, `--standalone --print-logs --log-level debug`. O callback
  local do stub recebeu uma única saudação. Os bytes do terminal foram drenados
  para manter o PTY responsivo; o teste examina apenas marcadores de lifecycle
  `stage=read` e `stage=setup`, sem vocalizar saídas de terminal. Um arquivo
  sintético não-áudio confirma que o cleanup removeu o caminho `--out`; a ponte
  Piper real e áudio não foram executados.
- Recibo estruturado: `/tmp/opencode/r1393-v2-real/host-smoke-manifest.json`,
  SHA-256 `850645a120dd3af2d8b26752af29b22353de1ae1ae3f977cf1cb49f243a0ff5c`.
  O teste Pytest abaixo audita esse recibo e seus artefatos; C1 executa somente
  `--version`, sem iniciar outra TUI ou baixar novamente o host.
- Metadados do release oficial preservados em
  `/tmp/opencode/r1393-v2-real/release-v2.4.3.json`, SHA-256
  `2d2be2ea0987c89da9a291d8ef9d03e20e6bfee3799f6a21b8e54f941bfa1ff1`;
  o JSON da API de releases associa o asset Linux x64 ao digest registrado.
- Linha de base global em
  `/tmp/opencode/r1393-v2-real/global-before-final.json`, SHA-256
  `f9d01a8d3bb61e22a94d1a10c88ec1170968210e99706a24ddbd44054c472946`, com
  timestamp UTC anterior ao início do host e hashes do binário/configurações.
- Após o smoke, `/usr/local/bin/opencode` continuou em `1.19.5`, com SHA-256
  `7df4e4136301f16589b0f30bf91a61380fca5f8ef22dd36570f5ebe1d4ec802c`; hashes
  e metadados de `cli.json` e `tui.json` foram comparados antes/depois. O
  serviço pré-existente V2.2.7 (PID 848) permaneceu com o mesmo início/comando.
- O subprocesso do stub observou as mesmas chaves/configuração isoladas do
  lançador, mais `NO_PROXY`, `OPENCODE_PRINT_LOGS` e `no_proxy`; nenhum nome de
  variável de credencial de provedor foi observado.
- Regressões R1379/R1377 em
  `/tmp/opencode/r1393-v2-real/regression-test-result.json`, SHA-256
  `01f14cca811d4b5ee2ec88c70c97008aeb0e3a174248274d114edc5f96ffbef1`:
  V2 Node 10/10, V1 Node 8/8 e Pytest 32/32.
- SpecVerifier R1393: 5/5 critérios aprovados em escopo `criteria_only`;
  `red_history_valid=false` e `external_validation=false`. O RED dos testes de
  recibo foi observado antes do GREEN, mas o histórico não foi selado pelo
  TDDHistory.
- Recibo do SpecVerifier: `/tmp/opencode/r1393-v2-real/spec-verifier-result.json`,
  SHA-256 `e87c57362f4c9a34b78fe3856e28e1fb467b17b76ec151b7bccf86c11cc9a600`.
- Uma tentativa inicial sem `--standalone` falhou porque a porta gerenciada
  estava ocupada pelo serviço V2.2.7 (PID 848). O serviço foi preservado; a
  execução aprovada usou `--standalone` e terminou com código 0. O log dessa
  tentativa anterior não foi preservado e não é usado como critério de aceite.

## Procedimento de teste

1. Registrar versão/caminho atuais do CLI V1 e verificar a compatibilidade da
   arquitetura Linux x64.
2. Baixar o asset de `https://github.com/anomalyco/opencode/releases/download/v2.4.3/opencode-linux-x64.tar.gz`
   sob `/tmp/opencode/r1393-v2-real/`; conferir digest antes da extração.
3. Executar somente `--version` no binário extraído e confirmar `2.4.3`.
4. Criar configuração inline isolada apontando para o diretório local do
   plugin; executar a TUI V2 interativa em pseudo-terminal com
   `--standalone --print-logs --log-level debug`, por prazo limitado. Drenar
   bytes sem vocalizá-los, registrar o log e examinar somente os marcadores de
   lifecycle necessários; encerrar com Ctrl-C após capturar a saudação.
5. Conferir que a saudação foi entregue ao stub, que não houve tentativa de
   executar Piper/produzir áudio ou enviar prompt, e que o CLI V1 e suas
   configurações permaneceram iguais.
6. Separadamente, reexecutar as regressões V2/V1/Python declaradas pelas specs
   R1379/R1377; registrar somente os códigos de saída, contagens e hashes das
   fontes, sem persistir o output bruto.

## Portabilidade da evidência

O pacote de evidências do host e o recibo do SpecVerifier ficam em
`/tmp/opencode/r1393-v2-real/`, fora do checkout. A auditoria é local, limitada
à máquina/sessão deste teste e não é uma fixture portátil; se os arquivos forem
removidos, os testes do recibo fazem `skip` no pytest geral e a verificação
estrita dos critérios R1393 não pode ser reproduzida até novo smoke autorizado.
O lançador do host foi um procedimento pontual desta sessão, não um script
versionado no checkout.

## Fontes e limites

- Release oficial: `https://api.github.com/repos/anomalyco/opencode/releases/462612441`
  (tag `v2.4.3`, asset Linux x64 e digest SHA-256); o JSON foi preservado e
  hasheado, mas essa trilha local não substitui assinatura criptográfica do
  publicador.
- Configuração de terminal isolável por `$XDG_CONFIG_HOME` e
  `OPENCODE_CLI_CONFIG_CONTENT`: `https://opencode.ai/docs/cli/config`.
- Formato de plugin TUI local e `cli.json`: `https://opencode.ai/docs/cli/plugins`
  e `https://opencode.ai/docs/build/plugins/cli`.
- Este smoke não demonstra síntese Piper, audibilidade, conteúdo didático do
  assistente, silêncio de eventos brutos em uma sessão real, throughput do
  Core sob carga ou ausência de regressões no host conectado a um provedor.
  Esses pontos permanecem separados e não devem ser inferidos do carregamento
  do plugin. Um serviço gerenciado OpenCode V2.2.7 já ativo foi observado em
  porta local; o teste não o reutiliza, reconfigura nem encerra.
