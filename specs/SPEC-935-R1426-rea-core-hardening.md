---
spec_id: SPEC-935-R1426
title: REA — endurecimento da implementação do Core (CLI, Evidence nativa, admissão de versão, descoberta isolada e configuração do operador)
component: integrations/rea_layers, integrations/rea_bridge, marceloclaro/rea_cli, marceloclaro/rea_reports, marceloclaro/orchestrator
status: implemented
round_id: R1426
test_file: tests/test_r1426_rea_core_hardening.py
---

# SPEC-935-R1426 — Endurecimento do subsistema REA do Core

## Contexto e evidência (coletada em 2026-12-03)

A rodada R1328 levou a sonda a 15/18 por instalação isolada. A auditoria do
código mostrou defeitos do **Core**, que antes eram contornados na instalação ou
estavam mal diagnosticados:

| ID | Defeito observado | Evidência |
|----|-------------------|-----------|
| D1 | `marceloclaro rea layer --layer evm --encoding hex <caminho>` falha: `unrecognized arguments` | `tests/test_r841_rea_layers.py::test_cli_builds_layer_configuration` vermelho na linha de base; dois posicionais `nargs="?"` intercalados com opções no argparse do Python 3.12.3 |
| D2 | `analyze_binary` é rejeitado no REA 6.8.0 ("limitação residual" registrada na R1294) | `dist/application/analysisView/AnalysisViewService.js`: sem `detail`, `analyze_function` entrega visão `rea-analysis-view`; o catálogo anuncia `detail: ["complete","summary"]`; a ponte não envia `detail` |
| D3 | A sonda declara `firmware` pronta com Binwalk 2.3.3 | `dist/firmware/FirmwareVersion.js` e `dist/contracts/firmware/firmwareToolRequirements.js`: o REA executa `--version` e admite somente Binwalk 3.1.x (verificado com 3.1.0) e Unblob 26.6.x (verificado com 26.6.4); saída ≠ 0 ou banner > 1024 bytes torna a ferramenta indisponível |
| D4 | `adb` e `gdb` só são descobertos por `PATH`; a R1328 precisou de symlinks em `~/.local/bin` (quebra de isolamento) | `engine_environment()` usa `shutil.which` para `REA_ADB_PATH` e `REA_PWNDBG_GDB` |
| D5 | O campo `resolved` de comandos segue symlinks e reporta `/usr/bin/python3.12` para o interpretador do venv pwntools | `_env_state` usa `Path.resolve()`; o REA invoca o caminho do venv, não o alvo do link |
| D6 | Chromium escolhido por ordem lexicográfica (`chromium-1247` antes de `chromium-1252`) | `sorted(PLAYWRIGHT_HOME.glob(...))` + primeiro executável |
| D7 | Insumos comerciais (IDA/Hopper/JEB) só entram por variável de ambiente; editar o `env` do MCP exige reinício e conflita com os testes de cliente sem ambiente nativo | `opencode.json` sem `env`; testes R1294/R1328 |
| D8 | O resumo não distingue pendência instalável pelo Core de pendência que depende de licença do operador | `summary` só tem `total/ready/pending/inspectable` |
| D9 | `test_r842`/`test_r843` falham: os recibos versionados em `outputs/` não existem na árvore | repositório em sparse-checkout cone; `git ls-files -v` marca os recibos com `S` (skip-worktree); conteúdo íntegro em `HEAD` |

## Contratos de aceite

1. **C1 — CLI intercalada.** `run_rea_cli` aceita opções antes e depois do
   caminho (`parse_intermixed_args`); as regras de validação existentes são
   mantidas.
2. **C2 — Evidence nativa completa.** Quando o schema de `analyze_function`
   anuncia `detail` com `complete`, a ponte envia `detail: "complete"` e
   registra `analysis_detail="complete"`. Sem esse campo (REA 6.4.x), os
   argumentos continuam somente `{procedure}`. **O validador não muda**: segue
   exigindo `operation=analyze_function`, `provider.id=ghidra` com versão,
   digest do alvo e vínculo de sessão Ghidra.
3. **C3 — Admissão de versão espelhando o REA.** Para `REA_BINWALK_COMMAND` e
   `REA_UNBLOB_COMMAND`, a sonda executa somente `<motor> --version`. A execução
   não abre alvo, usa stdin nulo e ambiente mínimo, tem prazo de 15 s, encerra o
   grupo de processos no prazo e usa cache por impressão de arquivo com TTL. A
   classificação replica `admitFirmwareVersion`: `verified`, `compatible`,
   `unsupported`, `unresolved`. Saída diferente de zero ou banner acima de
   1024 bytes resulta em `unresolved`. Com `unsupported` ou `unresolved`, a
   camada fica `ready=false`, e o motivo indica o requisito do REA. O espelho
   é conferido contra o contrato do REA instalado, quando presente.
4. **C4 — Descoberta isolada primeiro.** `REA_ADB_PATH` usa primeiro
   `NATIVE_ROOT/android/platform-tools/adb`; `REA_PWNDBG_GDB` usa primeiro
   `NATIVE_ROOT/bin/gdb`. O `PATH` é só recurso, e esse caso recebe
   `source=system_path`. Os symlinks `~/.local/bin/{adb,gdb}` criados na R1328
   são removidos.
5. **C5 — Caminho de invocação preservado.** Para `kind=command`, `resolved` é
   o caminho absoluto invocado, sem seguir symlinks; `target` informa o
   realpath quando ele difere.
6. **C6 — Revisão numérica.** O Chromium escolhido é o de maior revisão
   numérica executável.
7. **C7 — Configuração do operador.** `NATIVE_ROOT/operator-layers.json`
   (`{"schema": 1, "env": {...}}`) é lido a cada sonda, sem reinício do MCP, e
   segue estas regras:
   - Só aceita variáveis declaradas pelas camadas e valores absolutos sem
     caracteres de controle.
   - O arquivo precisa ser regular, sem symlink, do mesmo dono e sem escrita
     de grupo ou outros. Se não for, é rejeitado por inteiro.
   - A precedência é: ambiente do processo > configuração do operador >
     descoberta isolada > `PATH` > padrão.
   - O processo filho só recebe valores que passam na validação da própria
     camada. Valores inválidos aparecem com `source=operator_config` e motivo.
   - A gravação ocorre somente por `marceloclaro rea configure --set NOME=VALOR
     | --unset NOME`, pelo primário. A escrita é atômica, com modo 0600, e
     recusa valores que não passam na validação. Não há exposição pelo MCP.
8. **C8 — Classificação das pendências.** Cada camada declara `provision`:
   `bundled`, `free_isolated` ou `operator_commercial`. O resumo informa
   `pending_by_provision` e o relatório traz o estado de `operator_config`.
9. **C9 — Recibos sob sparse checkout.** Os testes históricos leem o blob de
   `HEAD` somente quando `git ls-files -v` marca o caminho com skip-worktree
   (`S`); fora desse caso, exigem o arquivo na árvore. A ausência nos dois
   lugares é falha, não skip.
10. **C10 — Instalação isolada.** Binwalk 3.1.0 vem do conda-forge
    (`binwalk-3.1.0-h6a94309_0.conda`), com SHA-256 publicado pelo anaconda.org
    e conferido, e é extraído em `NATIVE_ROOT`. O wrapper `NATIVE_ROOT/bin/binwalk`
    tem banner `binwalk 3.1.0`. Os fallbacks 2.x da R1328 são removidos. O recibo
    `install-receipt-r1426.json` é gerado.
11. **C11 — Prova real por processo novo.** A CLI do primário executa inspeções
    reais em fixtures benignos: `native_offline_elf`, `evm`, `firmware` e
    `analyze_binary` com Ghidra. Cada uma deve ter `success=true` e Evidence
    identificada, e o alvo não é executado. O servidor MCP ativo só carrega o
    novo código após reinício; isso é declarado, não presumido.

## Não objetivos

- Não marcar `native_ida`, `native_hopper` ou `jeb` como prontos sem motor real.
  Também não substituir motor comercial por outro sob rótulo falso.
- Não expor gravação de configuração pelo MCP.
- Não alterar o `env` de `opencode.json`, o `PATH` global, o Java global ou o
  `sparse-checkout`.
- Não executar alvos nem promover confiança ou validação externa.

## Verificação

- RED oficial aceito: `tdd-09cf6dc196aa40bda5fe05a18ea73d3c` (44 testes
  coletados; 41 falhas, todas `AssertionError`; 3 passagens de regressão).
- GREEN executado pelo primário: `tdd-92a5f3e783fb4f2fa15f83d2ca1255ab`
  (44/44 passagens). O gate de pareamento rejeitou o par porque o contexto de
  testes mudou entre as fases (fixture `versioned_text` adicionada ao
  `tests/conftest.py` e três arquivos de teste ajustados após o RED) — o gate
  exige contexto idêntico e agiu como projetado; o histórico não foi forjado.
- Suíte REA completa (R808, R823, R824, R841–R843, R850, R851, R860, R863,
  R868, R1294, R1328, R1426): **338 aprovados, 1 skip, 0 falhas**.
- Prova real C11 por processo novo (CLI do primário): `native_offline_elf`,
  `evm`, `firmware` e `analyze_binary` (Ghidra, `analysis_detail=complete`,
  sessão fechada) com `success=true` e Evidence identificada; recibo
  `install-receipt-r1426.json` (SHA-256
  `b2fc7d00b9c484237cf5d3c9efc8cda236808d6da5ae5dc32df7c83a32f1df03`).
- Ciclo evolutivo registrado.
