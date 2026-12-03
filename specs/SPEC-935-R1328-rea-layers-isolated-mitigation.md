# SPEC-935-R1328 — Mitigação isolada das camadas de provedor do REA 6.8.0

## Estado

Proposta em 2026-11-24. Orquestrador: `marceloclaro`. Escopo: somente artefatos
instalados em `~/.local/share/opencode-core/` e pontos de descoberta já previstos
por `integrations/rea_layers.py::engine_environment()`.

## Problema

`ecosystem_rea layers` reporta `8/18` prontas e `10` pendentes. Seis das dez
pendências dependem de motores livres distribuídos por fontes oficiais; duas
dependem de utilitários de sistema resolvidos por `PATH` (`adb`, `gdb`) e uma de
um navegador já presente em cache; três dependem de insumos comerciais do
operador (IDA MCP, Hopper, JEB MCP).

## Critérios de aceitação

1. Nenhuma variável é apontada para caminho inexistente e nenhum validador é
   enfraquecido. `REA_IDA_MCP_CONFIG`, `HOPPER_LAUNCHER_PATH` e
   `REA_JEB_MCP_URL` continuam fail-closed.
2. Os artefatos livres são obtidos de URL oficial, com SHA-256 publicado ou
   registrado em recibo local, e extraídos somente dentro da raiz isolada.
3. `android_jadx`, `android_apktool`, `android_adb`, `firmware`,
   `native_offline_elf`, `native_core_crash` e `browser` passam a
   `ready=true` por descoberta isolada real (`engine_environment()`), sem
   editar bloco `env` de `opencode.json` e sem alterar `PATH` global. O
   resultado observado é `15/18` prontas e `3` pendentes — não `18/18`.
3a. `adb` e `gdb` eram encontrados por symlinks em `~/.local/bin` apontando
   para artefatos isolados; a SPEC-935-R1426 (C4) substituiu esse contorno por
   descoberta isolada primeiro (`NATIVE_ROOT/android/platform-tools/adb` e
   `NATIVE_ROOT/bin/gdb`), e os symlinks foram removidos.
3b. O binwalk efetivo é o pacote Ubuntu isolado `2.3.3`, abaixo do requisito
   declarado pelo REA (`3.1.x`); a fonte oficial `v3.1.0` foi obtida, mas
   não compilada por ausência de toolchain Rust isolada. Esta limitação
   permanece registrada no recibo.
4. `native_ida`, `native_hopper` e `jeb` permanecem `ready=false` até que o
   operador forneça, respectivamente, configuração IDA MCP válida, launcher
   Hopper executável e URL JEB MCP local explícita.
5. A sonda continua sendo `verification=local_readiness_probe`: não abre alvo,
   não executa motor, não promove confiança e não prova execução da camada.
6. Testes RED → GREEN em `tests/test_r1328_rea_layers_isolated_install.py`;
   SpecVerifier e leitura final via `ecosystem_rea layers`.

## Fora de escopo

- Licenças, credenciais e URLs de IDA Pro, Hopper e JEB.
- Execução de qualquer ferramenta contra alvo.
- Instalação global de Java, alteração de `PATH` do sistema ou edição do
  bloco `env` de `opencode.json`.

## Evidência exigida

- Recibo `install-receipt-r1328.json` com URL, SHA-256 e caminho isolado de
  cada artefato.
- Saída de `ecosystem_rea layers` com `summary` observado após a instalação.
