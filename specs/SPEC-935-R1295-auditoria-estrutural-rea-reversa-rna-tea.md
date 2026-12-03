---
spec_id: SPEC-935-R1295
title: Auditoria estrutural somente leitura do pacote REFEITO R1293 com REA e Reversa
component: producao_cientifica/auditoria/Redes_Neurais_TEA_Dataset_VBA_REFEITO.xlsm
status: delivered
round_id: R1295
test_file: tests/test_r1293_reconstrucao_resumo_botao.py
---

# SPEC-935-R1295 — Auditoria estrutural REA/Reversa do pacote R1293

## 1. Diagnóstico

O pacote `Redes_Neurais_TEA_Dataset_VBA_REFEITO.xlsm` (hash `0842155107e11c7205709bba9eb68778299537ab6c1c60786bccc45002fadb86`) foi reconstruído para substituir a aba `EXPERIMENTOS | RESUMO` e adicionar um botão único. Uma versão intermediária foi reparada pelo Excel por conter 20 tabelas órfãs. A correção foi aplicada, mas a ausência de novos gatilhos de reparo ainda não havia sido verificada com ferramentas de engenharia reversa. O usuário solicitou explicitamente: "use rea e reversa para auiliar".

## 2. Objetivo

Auditar somente leitura o pacote entregue, procurando problemas latentes de consistência OOXML e classificando achados por origem (introduzido vs. preexistente), sem modificar o workbook e sem alegar comportamento observado no Excel.

## 3. Escopo

### Incluído
- REA 6.8.0 via gateway `ecosystem_rea` (`status`, `catalog`, `session`) e via CLI local `inspect-artifact`.
- Metodologia Reversa aplicada localmente nas fases *scout* (inventário) e *archaeologist* (regras implícitas), porque os subagentes `reversa-scout` e `reversa-archaeologist` falharam por assinatura OpenCode Go ausente.
- Verificação determinística de `[Content_Types].xml`, `.rels`, `r:id`, órfãos por categoria, `workbook.xml`, `activeTab`, `calcChain`, tabelas, hyperlinks, defined names e `externalLinks`.
- Relatório com Observação / Inferência / Limite.

### Fora de escopo
- Abertura do arquivo no Excel, execução de Solver, VBA ou qualquer conteúdo.
- Correção de dívida técnica preexistente sem autorização.
- Alegação de acurácia, desempenho, validade diagnóstica, Qualis, nota, aceite ou revisão externa.
- Commit ou publicação.

## 4. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | REA produz Evidence com SHA do alvo idêntico ao arquivo auditado | `ev_3f9fcbe5…`, bundle `89a6aeae…` |
| AC-2 | Inventário REA e `zipfile` coincidem | 288 entradas, conjuntos iguais; 289ª occurrence é a raiz `.` |
| AC-3 | Zero tabelas órfãs e zero overrides fantasma | 84 tabelas referenciadas, 0 órfãs |
| AC-4 | Zero relações quebradas e zero `r:id` não declarados | 516 relações, 511 usos, 0 falhas |
| AC-5 | Zero órfãos em drawings, charts, mídia, comments, VML, printerSettings, externalLinks | contagens no relatório |
| AC-6 | Achados preexistentes separados de regressões | comparação original/pre-r1291/pós-Solver/REFEITO |
| AC-7 | Gate R1293 permanece verde | 13 passed |
| AC-8 | Relatório explicita limites e necessidade de reabertura no Excel | `RELATORIO_AUDITORIA_REA_REVERSA_R1293.md` |

## 5. Achados

1. **Corrigido em R1293:** 20 tabelas órfãs (`table1.xml`–`table20.xml`) removidas com seus overrides; 84 tabelas restantes, todas referenciadas.
2. **Preexistente (baixa):** 17 fragmentos de hyperlink em drawings apontando para abas inexistentes — 15 × `Rede Neural |n79|n119|n33|n89|`, 2 × `1. Introdução` (caixa distinta de `1. INTRODUÇÃO`). Presentes no original `1c4c94ab…`.
3. **Preexistente (baixa):** `xl/externalLinks/externalLink1.xml` com `TargetMode="External"`, tipo `xlPathMissing`, alvo `Tutorial%20de%20fórmula1`. Presente no original.
4. **Ambiental:** `ecosystem_rea(analyze=...)` usa rota JavaScript e rejeita `.xlsm`; a CLI `inspect-artifact` é o caminho correto. Subagentes Reversa exigem assinatura Go ativa. `doctor` exige `.venv/bin/python`.

## 6. Limites

A inspeção é estática. O REA declara que seu inventário cobre apenas entradas do *central directory* e não infere semântica de formato nem execução. Nenhuma abertura no Excel foi realizada; a ausência do diálogo de reparo depende de reabertura pelo operador. Nenhuma promoção de confiança por autoavaliação.

## 7. Entrega

Relatório em `producao_cientifica/auditoria/RELATORIO_AUDITORIA_REA_REVERSA_R1293.md`. Ciclo registrado como R1295 em `evolution/cycles.json`. Nada foi commitado ou publicado.
