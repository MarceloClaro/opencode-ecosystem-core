---
spec_id: SPEC-935-R1324
title: Revisão do artigo v16 com esclarecimentos dos extratores e cálculos agregados
component: producao_cientifica/auditoria/artigo_v16/artigo_revisado_r1324/
status: specified
round_id: R1324
test_file: tests/test_r1324_article_revision_calculations.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1324-EX1:
      - tests/test_r1324_article_revision_calculations.py::test_calculations_reconcile_five_metrics_and_preserve_auc
    R1324-EX2:
      - tests/test_r1324_article_revision_calculations.py::test_additional_metrics_reference_and_parameter_counts
    R1324-EX3:
      - tests/test_r1324_article_revision_calculations.py::test_invalid_counts_are_rejected_and_undefined_metrics_stay_undefined
    R1324-EX4:
      - tests/test_r1324_article_revision_calculations.py::test_revised_article_incorporates_user_reports_without_anonymization_claim
    R1324-EX5:
      - tests/test_r1324_article_revision_calculations.py::test_original_results_counts_and_unpaired_records_remain
    R1324-EX6:
      - tests/test_r1324_article_revision_calculations.py::test_calculation_receipt_has_provenance_and_no_inferential_fabrication
    R1324-EX7:
      - tests/test_r1324_article_revision_calculations.py::test_revision_exports_are_readable_and_include_six_tables
    R1324-EX8:
      - tests/test_r1324_article_revision_calculations.py::test_scanner_receipt_and_report_match_revised_text
    R1324-EX9:
      - tests/test_r1324_article_revision_calculations.py::test_manifest_preserves_previous_versions_and_hashes
    R1324-EX10:
      - tests/test_r1324_article_revision_calculations.py::test_revision_bibliography_and_audit_are_traceable
---

# SPEC-935-R1324 — Revisão, cálculos e progresso do artigo v16

## Autorização e objetivo

O usuário autorizou avaliar, revisar, calcular e progredir no artigo, após informar
que OpenFace e VGG19 foram utilizados para extrair embeddings e que a conversão
visava anonimizar as imagens. Incorporar essas informações como relato do
responsável pelo estudo, não confirmação independente de versão/implementação,
nem prova de anonimização. Produzir nova versão integral em pasta separada.

## Plano e limites (seis passos)

1. Congelar baseline dos documentos anteriores e escrever testes; registrar RED
   nativo antes da implementação. Nenhum arquivo anterior será modificado.
2. Implementar calculadora local de agregados e conferir as cinco métricas
   deriváveis das matrizes de M4. ROC-AUC será apenas transcrita: não se deriva
   ordenação de scores de uma matriz de confusão.
3. Calcular acurácia balanceada, F1 negativo, macro-F1, MCC, frequência de classes,
   referência aritmética majoritária e contagem nominal de parâmetros da MLP,
   conforme hipóteses explicitadas. Não fabricar IC, valor-p, discordâncias,
   calibração, curvas, desempenho por participante ou novos treinos.
4. Revisar método/privacidade, atualizar resultados/discussão com os cálculos,
   acrescentar fonte primária pertinente sobre risco de reconstrução de templates
   sem transferir seus resultados para esta base, e compilar novo PDF/DOCX.
5. Reexecutar os cinco diagnósticos no texto retido e triagens complementares,
   expondo taxonomias fora de escopo e pressupostos sociais não observados.
6. Executar GREEN nativo, regressões, SpecVerifier/BehavioralGate, verificar hashes,
   registrar limitações, memória e ciclo evolutivo.

## Dados autorizados

- Somente textos e matrizes agregadas de `M4_resultados.md`, manuscrito e suporte
  de `artigo_completo_r1322/`, esclarecimentos no diálogo e fontes bibliográficas.
- Baseline de 26 arquivos editoriais em
  `/tmp/opencode/r1324_protected_baseline.json`, calculado antes de criar a revisão.
- Não abrir, transferir ou reconstruir imagens; não ler workbook, embeddings,
  identificadores ou predições individuais. Não fazer extração biométrica,
  reconstrução de rostos, deduplicação por reconhecimento facial ou treino.
- Não recalcular em Python estatísticas de relevância definidas no Excel nem
  denominá-las importância condicional da MLP. A calculadora recebe apenas
  TN/FP/FN/TP; essas estatísticas de desempenho não são relevância de atributos.

## Invariantes científicos

1. Preservar 1.960 pares por imagem, 936 TEA e 1.024 NAO_TEA; manter 566 registros
   VGG19 sem par fora da comparação comum.
2. Preservar os 18 valores originais e as 12 contagens de M4; relatar diferenças
   residuais de arredondamento do recálculo, sem sobrescrever métricas históricas.
3. Referência majoritária = regra constante de prever NAO_TEA na coorte observada;
   não é baseline treinado, validado externamente ou estimativa clínica.
4. MCC com denominador zero permanece indefinido (null), não zero inventado;
   células inválidas são recusadas e divisões por zero são qualificadas.
5. Parâmetros nominais: uma camada oculta de 32 e uma saída binária, com pesos e
   vieses; cálculo estrutural condicionado, não inspeção de pesos ou custo medido.
6. Sem IDs/estrutura de dependência, não emitir inferência de participante nem IC
   ou testes ingênuos sobre linhas OOF como se fossem independentes.
7. Extratores e finalidade de anonimização são informações do responsável. Não
   presumir versão OpenFace 2.0, camada VGG19, pesos, descarte das fotos originais,
   irreversibilidade ou anonimização formal comprovada.
8. Origem/licença/consentimento/ética/rótulos/periódico seguem pendentes; nenhum
   DOI candidato é convertido em origem comprovada da v16.
9. Scanners permanecem heurísticas. Não acrescentar conteúdo fictício para elevar
   cobertura, não usar SROI/certificação derivados de defaults como evidência.

## Entregáveis na nova pasta

- `ARTIGO_REVISADO.md`, `artigo_revisado_v16.pdf`, `.docx`, `.tex`.
- `calcular_agregados.py`, `CALCULOS_AGREGADOS.json`, `NOTA_CALCULOS.md`.
- `revisar_e_exportar.py`, `SUPLEMENTO_REVISAO.md` e `MANIFESTO.json`.
- `run_scanners.py`, `SCANNERS_RESULTADO.json`, `RELATORIO_SCANNERS.md`.
- `QA_REVISAO.md` e, ao final dos testes, `GATES_RESULTADO.json`.
- Nenhum arquivo em M0–M9, `exports/` ou `artigo_completo_r1322/` será alterado.

## Critérios de aceitação executáveis

- `R1324-EX1` — Recálculo de acurácia, precisão, recall, especificidade e F1 confere com M4 na precisão exibida; AUC não é estimada da matriz.
- `R1324-EX2` — BA, MCC, macro-F1, referência majoritária e parâmetros nominais têm oráculos aritméticos independentes e limites explícitos.
- `R1324-EX3` — Calculadora recusa células negativas/não inteiras/bools e total zero; valores matematicamente indefinidos não viram números inventados.
- `R1324-EX4` — Artigo incorpora os dois relatos do usuário, preserva distinção entre finalidade de anonimização e avaliação não realizada, e não inventa versão/camada/descarte.
- `R1324-EX5` — Resultados originais, coorte, exclusões e limite por imagem permanecem rastreáveis na nova versão.
- `R1324-EX6` — Recibo numérico liga fonte por hash, registra fórmulas/resultados/resíduos e não fabrica p-valores, IC, AUC ou significância.
- `R1324-EX7` — Novo PDF e DOCX abrem, têm texto extraível, seis tabelas, fórmulas legíveis e declarações de rascunho não submetível.
- `R1324-EX8` — Cinco diagnósticos/triagens realmente executados têm hash do texto novo; relatório diferencia seus escopos e limitações.
- `R1324-EX9` — Manifesto liga arquivos revisados e verifica que os 26 documentos anteriores permanecem iguais ao baseline.
- `R1324-EX10` — Referências são citadas, fonte nova tem identidade/URL/uso/limites rastreáveis, e revisão distingue correções de bloqueadores ainda não resolvidos.

## Critério de parada

Entregar no máximo rascunho revisado com cálculos descritivos e dossiê. Não chamar
de 10/10, Qualis A1, anonimizado, clinicamente validado ou pronto para submissão.
Se faltar evidência para inferência, registrar bloqueio em vez de inventar números.

## Execução observada e ressalvas do gate

- Baseline de 26 documentos anteriores retido e verificado. Nova versão em pasta
  R1324, sem modificar artigo, suplementos, scripts ou exportações anteriores.
- Cinco métricas conferidas na precisão exibida; BA/MCC/macro-F1/F1 negativo,
  frequências, referência majoritária e parâmetros nominais calculados. AUC
  transcrita e inferência mantida bloqueada.
- Relatos dos extratores/finalidade de anonimização incorporados como informação
  do responsável; sem versões, descarte, avaliação de privacidade ou ética inventados.
- PDF de 21 páginas e DOCX com seis tabelas; 15 referências citadas, incluindo
  Mai et al. (2019) conferido por Crossref e resumo primário arXiv.
- Scanners reexecutados sobre texto retido; 36 alertas de alegação cotejados em
  contexto. Scores genéricos, taxonomias inadequadas e pressupostos sociais
  não observados não são usados como notas ou resultados científicos.
- A tentativa de RED nativo teve o comando interrompido por timeout externo,
  deixando arquivos parciais sem recibo final validado. RED de terminal observou
  dez falhas antes da implementação. Não se fabrica selo nativo retrospectivo.
- GREEN: 108 testes; SpecVerifier 10 critérios runtime aprovados em modalidade
  `criteria_only`, com `red_history_valid=False`; BehavioralGate neutro permitiu
  entrega local do rascunho, não submissão. O aceite cronológico estrito não é alegado.
- Workflow de revisão bloqueado antes de inferência; nenhuma revisão independente
  obtida. Pendências científicas, documentais e éticas continuam explícitas.
