# SPEC-935-R1292 — Pacote auditável de execução do Solver das RNA em Excel local (TEA)

**ID:** SPEC-935-R1292
**Data:** 2026-11-22
**Orquestrador:** marceloclaro
**Status:** delivered — AC-1..AC-11 verificados por `tests/test_r1292_solver_local_package.py`
**Autorização do usuário:** "execute as abas e seus solver para ver o melhor desempenho"; esclarecido em sessão que o Solver do Excel não roda neste WSL e que o usuário escolheu **preparar pacote para Excel local**
**Relacionada:** SPEC-935-R1282, SPEC-935-R1291

## 1. Objetivo

Entregar um pacote que permita ao **operador**, em um Windows com Microsoft Excel e o complemento Solver, executar as cinco abas de RNA e produzir um log completo o bastante para que o orquestrador compare o desempenho observado **depois que o log for devolvido**. Nenhum resultado numérico de desempenho é produzido, estimado ou prometido nesta etapa.

## 2. Limitação que motiva a SPEC

- O host é WSL2/Linux: ausentes `excel`, `soffice`, `libreoffice`, `wine`, `win32com` e `xlwings`.
- O Solver é um complemento do Excel chamado por `SolverOk`/`SolverSolve` dentro do VBA (`Módulo3.SOLVER1`). Não existe executável equivalente neste ambiente.
- Executar "o mesmo Solver" fora do Excel (SciPy, por exemplo) mudaria motor, inicialização e função objetivo; portanto **não** seria uma execução das abas e não seria comparável.

## 3. Escopo

### Incluído
- Módulo VBA `SOLVER_AUDITORIA.bas` que percorre as cinco abas `Rede Neural |*`, chama exatamente `SOLVER1` já existente e grava um TSV com: timestamp ISO, versão/build do Excel, sistema operacional, versão do complemento Solver, nome/caminho do workbook, aba, status bruto do Solver, semente declarada, objetivo `R16` antes/depois, contagens `TP/TN/FP/FN`, acurácia/sensibilidade/especificidade antes/depois e os 35 pesos antes/depois.
- `INSTRUCOES_SOLVER_LOCAL.md`: pré-requisitos, importação do `.bas`, execução, localização do log, cópia do SHA-256 do workbook e devolução somente do TSV.
- `verificar_log_solver.py`: validação estrutural do TSV, checagem de consistência das métricas, SHA-256 canônico dos vetores de pesos, ranking determinístico por acurácia **observada no log** e avisos explícitos de limite inferencial.
- Gate SDD/TDD `tests/test_r1292_solver_local_package.py` com fixture sintética (rótulo explícito de que não é dado científico).

### Fora de escopo
- Rodar Solver, treinar, reimplementar a RNA em Python ou alterar pesos neste ambiente.
- Modificar o workbook auditado `5dbc6e85...`, suas fórmulas, VBA, gráficos, mídias ou tabelas.
- Integrar imagens, editar a fórmula textual do IC (Onda 3), alegar validade diagnóstica, desempenho validado, superioridade, Qualis, nota ou aceite.

## 4. Critérios de aceitação

| ID | Critério | Verificação |
|---|---|---|
| AC-1 | SPEC formal existe e declara a limitação do WSL | gate L-01 |
| AC-2 | `.bas` chama `SOLVER1` existente, não redefine o Solver | L-02 |
| AC-3 | `.bas` usa `SetCell:="$R$16"`, `Engine:=1`, `RandomSeed:=1`, `SolverSolve(UserFinish:=True)` — paridade com `Módulo3` | L-03 |
| AC-4 | `.bas` cobre exatamente as cinco abas e os 35 pesos em 7 blocos | L-04 |
| AC-5 | `.bas` registra versão do Excel, build, SO, versão do Solver, status e timestamp | L-05 |
| AC-6 | `.bas` grava TSV com cabeçalho estável e sanita tabs/quebras | L-06 |
| AC-7 | Instruções exigem cópia do workbook, ativação do complemento e devolução apenas do log | L-07 |
| AC-8 | Instruções advertem que o resultado não é validade diagnóstica | L-08 |
| AC-9 | Verificador rejeita log estruturalmente inválido e aceita log sintético válido, de forma determinística | L-09, L-10 |
| AC-10 | Verificador calcula SHA-256 dos 35 pesos e ranqueia por acurácia observada, com avisos | L-11 |
| AC-11 | Nenhum artefato do pacote modifica o `.xlsm` auditado | L-12 |

## 5. Riscos conhecidos

- Solver com GRG Nonlinear + multistart pode retornar status diferente de "convergido"; o verificador **registra** o status, não o ignora.
- Versões diferentes do Excel/Solver podem produzir pesos diferentes mesmo com semente 1; por isso versão e build são campos obrigatórios do log.
- O log é autodeclarado pelo Excel do operador; sem assinatura criptográfica, é evidência de execução local, não prova externa.
- Acurácia calculada nas mesmas 30 imagens usadas no ajuste é diagnóstico in-sample; o verificador emite esse aviso no JSON.

## 6. Entrega

Pacote em `producao_cientifica/auditoria/solver_local/`, SPEC em `specs/`, gate em `tests/test_r1292_solver_local_package.py`. Estado dos números de desempenho: **pendente de log do operador**. Nenhuma promoção de confiança por autoavaliação.
