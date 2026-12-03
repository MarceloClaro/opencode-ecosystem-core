---
spec_id: SPEC-935-R1298
title: Correção da tabela84 e eliminação do reparo do Excel na v3 do workbook RNA/TEA
component: producao_cientifica/auditoria/Redes_Neurais_TEA_Dataset_VBA_REFEITO_v3.xlsm
status: delivered
round_id: R1298
test_file: tests/test_r1298_reparo_tabela84.py
---

# SPEC-935-R1298 — reparo do Excel por `table84.xml`

## 1. Diagnóstico

O usuário reabriu a v2 (R1296) no Excel e recebeu novamente o aviso de reparo:

> O Excel concluiu a validação e o reparo do nível de arquivo. Talvez algumas
> partes da pasta de trabalho tenham sido reparadas ou descartadas.  
> Registros Removidos: Tabela de parte de /xl/tables/table84.xml (Tabela)

Log preservado em `producao_cientifica/auditoria/backup/error017560_01.xml`.
Isso prova que a remoção das 20 tabelas órfãs no R1293 **não foi suficiente**:
existia uma segunda causa, preexistente no original.

`xl/tables/table84.xml` define `Tabela19` (`ref="C178:G179"`, aba
`Rede Neural |n19|n99|n120|n40|`) com quatro `<calculatedColumnFormula>`
apontando para `Tabela1922[n19]`, `Tabela1922[n99]`, `Tabela1922[n120]` e
`Tabela1922[n40]`. **Não existe tabela chamada `Tabela1922` em nenhum dos 84
defs.** As mesmas quatro referências também aparecem nas células
`C179:F179` de `xl/worksheets/sheet20.xml`. O Excel descarta definições de
tabela cujas fórmulas de coluna calculada referenciam tabela inexistente.

Auditoria complementar: 84 nomes únicos, zero duplicatas de `name`,
`displayName`, `id` e `uid`; zero sobreposições de intervalos; zero tabelas sem
dono; zero `dxfId` fora do intervalo; zero nomes definidos com aba inexistente.
A única invalidez encontrada é `Tabela1922`.

## 2. Objetivo

Gerar uma v3 que remova a invalidez sem apagar dados nem alterar a estatística,
o UX, os hyperlinks ou o VBA já entregues.

## 3. Escopo

### Incluído
- Nova cópia `..._v3.xlsm` a partir da v2 (`a7babead…`).
- Remoção dos quatro `<calculatedColumnFormula>` de `table84.xml`.
- Substituição das quatro fórmulas inválidas em `C179:F179` de `sheet20.xml`
  pelos valores numéricos já em cache (congelamento do resultado observado).
- Preservação da v2 e de todos os estados anteriores como evidência.
- Gate SDD/TDD e auditoria estrutural determinística.

### Fora de escopo
- Reconstruir a semântica de `Tabela1922` (não há fonte para isso).
- Executar Excel/Solver/VBA; integrar imagens; commit ou publicação.
- Alegação de que o diálogo desapareceu antes da reabertura pelo usuário.

## 4. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | v2, REFEITO, original e backups preservados | hashes no gate |
| AC-2 | Nenhuma ocorrência de `Tabela1922` em qualquer XML da v3 | varredura |
| AC-3 | `table84.xml` preservado, sem `calculatedColumnFormula` | contagem |
| AC-4 | `C179:F179` numéricos, sem `<f>`, com os mesmos valores em cache | comparação |
| AC-5 | Outras 83 tabelas byte a byte idênticas | comparação por membro |
| AC-6 | 17 hyperlinks, 3 abas novas, botão e VBA inalterados | gates R1296/R1293 |
| AC-7 | ZIP íntegro, 291 entradas, 0 relações quebradas, 0 órfãos | auditoria |
| AC-8 | Gerador determinístico | hash repetido |
| AC-9 | Relatório registra que a confirmação final depende do Excel do usuário | relatório |

## 5. Limites

A causa é inferida pela estrutura OOXML e pelo comportamento relatado pelo
Excel; não há executor de Excel neste ambiente. A ausência do aviso só pode ser
afirmada após nova abertura pelo operador. Nenhuma promoção de confiança por
autoavaliação.

## 6. Evidências observadas

- v3: `4cf8fb17bb4359c7c54efdd837c3b1ff1f039dee3952bb7f1835aaea1434d0be`.
- Log do reparo: `663390a65d992ebbe06fd7f8706e499a95591233837ad79383b707382b20ebe2`.
- Gate R1298: 13 passed (inclui R1296 12 passed e, por encadeamento, R1293).
- Zero `Tabela1922` na v3; 4 fórmulas removidas da tabela e 4 células congeladas.
- Relatório: `producao_cientifica/auditoria/RELATORIO_R1298.md`.
