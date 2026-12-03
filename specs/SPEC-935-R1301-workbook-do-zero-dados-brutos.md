---
spec_id: SPEC-935-R1301
title: Workbook RNA/TEA do zero com dump completo e VBA novo
component: producao_cientifica/auditoria/Redes_Neurais_TEA_Dataset_VBA_NOVO_v6.xlsm
status: specified
round_id: R1301
test_file: tests/test_r1301_workbook_do_zero.py
---

# SPEC-935-R1301 — workbook do zero, dados brutos completos e VBA novo

## 1. Problema

O usuário pediu: “faça uma versão do zero usando os dados brutos” e, ao ser
questionado, escolheu:

- entregável: **workbook `.xlsm` com VBA novo**;
- dados brutos: **todas as células numéricas das 5 abas**, esclarecidas no
  diálogo como **dump completo das abas de RNA, com fórmulas e valores em
  cache, sem filtrar**.

As versões v1–v5 são evidência histórica e devem permanecer intactas. A v5
contém o `vbaProject.bin` herdado da cadeia original; reaproveitá-lo silently
contrariaria a escolha do usuário.

## 2. Objetivo

Gerar uma v6 nova, determinística e auditável, com:

1. dump completo das 5 abas de RNA da v5, preservando coordenada, tipo,
   fórmula e valor em cache de cada célula não vazia;
2. workbook `.xlsm` reconstruído do zero, sem copiar membros OOXML da v5;
3. `vbaProject.bin` emitido por gerador novo, com contêiner OLE e streams
   MS-OVBA escritos pelo próprio gerador, sem reaproveitar streams do projeto
   antigo;
4. módulos VBA novos: `Módulo1` com `EXECUTAR_TUDO` e `Módulo2` com
   `SOLVER1`, sem redefinir `SOLVER1` fora do botão;
5. botão único vinculado a `EXECUTAR_TUDO`, executando `SOLVER1` nas 5 abas em
   ordem fixa;
6. aba `EXPERIMENTOS | RESUMO` recalculada por fórmulas, com caches derivados
   do dump;
7. relatório e gates SDD/TDD, sem alegação de execução real, desempenho,
   validade diagnóstica, Qualis, nota, aceite ou revisão externa.

## 3. Escopo

### Incluído

- Leitura somente leitura da v5 (`840ed689…`) para extrair as 5 abas de RNA.
- Artefato `dump_celulas_rna_v6.json` com todas as células não vazias das 5
  abas: coordenada, tipo, fórmula, valor e cache.
- Geração nova de OOXML via `openpyxl`, seguida de injeção determinística de:
  caches `<v>` nas células de fórmula, `vbaProject.bin`, relacionamento
  macro-enabled, tipo MIME VBA e forma de botão com `macro="EXECUTAR_TUDO"`.
- Gerador `gerar_v6_r1301.py`, com saída configurável por argumentos e hashes
  reproduzíveis.
- Abas: 5 RNAs, `EXPERIMENTOS | RESUMO` e `AUDITORIA | R1301`.
- Gate `tests/test_r1301_workbook_do_zero.py`, RELATÓRIO_R1301.md e registro
  do ciclo R1301 em `evolution/cycles.json`.

### Fora de escopo

- Executar Solver, VBA, Excel, LibreOffice ou qualquer runtime Microsoft neste
  host.
- Reaproveitar `xl/vbaProject.bin` da v5 ou de qualquer versão anterior.
- Integrar imagens, alterar dados brutos, inventar métricas ou promover cache a
  evidência de desempenho.
- Commit, push, publicação ou alteração de arquivos pré-existentes no working
  tree sem autorização explícita.

## 4. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | v1–v5 preservados; v5 mantém SHA-256 `840ed689…` | gate |
| AC-2 | v6 existe, é ZIP íntegro e contém 7 abas | gate |
| AC-3 | Dump JSON cobre exatamente 14.077 células, 8.520 fórmulas e 12.345 caches numéricos | gate |
| AC-4 | Cada célula das 5 abas da v6 coincide com o dump em coordenada, fórmula/valor e cache | gate |
| AC-5 | `vbaProject.bin` novo contém somente PROJECT, PROJECTwm, VBA/dir, VBA/_VBA_PROJECT e dois módulos | olefile |
| AC-6 | Nenhum stream `__SRP_*`, nenhum módulo de documento e nenhum GUID do projeto antigo | olefile + varredura |
| AC-7 | `EXECUTAR_TUDO` e `SOLVER1` são recuperáveis por `oletools`; `SOLVER1` não é redefinido | oletools |
| AC-8 | `EXECUTAR_TUDO` chama `SOLVER1` 5 vezes, em ordem fixa, sem `SolverOk`/`SolverSolve` fora de `SOLVER1` | varredura |
| AC-9 | Workbook contém relationship e content-type VBA, `fullCalcOnLoad="1"` e exatamente uma forma com `macro="EXECUTAR_TUDO"` | XML |
| AC-10 | `EXPERIMENTOS | RESUMO` D7:I11 usa `COUNTIFS`, `(D+E)/C` e Wilson corrigida, com caches derivados do dump | XML/openpyxl |
| AC-11 | Nenhuma imagem é incorporada | ZIP |
| AC-12 | Gerador reproduz o mesmo SHA-256 em duas execuções isoladas | gate |
| AC-13 | Spec, relatório e ciclo R1301 registram explicitamente que nada foi executado no Excel | artefatos |
| AC-14 | Gates R1300, R1299, R1298, R1296 e R1293 permanecem verdes | pytest |
| AC-15 | Nenhum commit, push ou publicação é realizado nesta rodada | histórico git |

## 5. Abas de RNA

1. `Rede Neural |n120|n40|n116|n86`
2. `Rede Neural |n120|n40|n116|n50`
3. `Rede Neural |n119|n72|n1|n73`
4. `Rede Neural |n120|n40|n119|n72`
5. `Rede Neural |n19|n99|n120|n40|`

## 6. Limites e honestidade epistêmica

O dump preserva o que estava gravado na v5; não confirma que esses valores são
corretos, que o Solver convergiu ou que o modelo tem desempenho válido. A
geração do `vbaProject.bin` é validada estruturalmente por `olefile`/`oletools`,
mas a abertura sem reparo, a vinculação do botão e a execução dos 5 Solver só
podem ser confirmadas pelo operador no Excel com Solver. Nenhuma autoavaliação
promove confiança. Nenhuma alegação de Qualis, nota, aceite, desempenho ou
revisão externa é feita.
