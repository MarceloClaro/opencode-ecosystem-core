---
spec_id: SPEC-935-R1322
title: Artigo completo aprofundado v16 com exportações e scanners auditáveis
component: producao_cientifica/auditoria/artigo_v16/artigo_completo_r1322/
status: specified
round_id: R1322
test_file: tests/test_r1322_complete_article_scanners.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1322-EX1:
      - tests/test_r1322_complete_article_scanners.py::test_full_manuscript_and_support_files_exist
    R1322-EX2:
      - tests/test_r1322_complete_article_scanners.py::test_article_is_continuous_and_complete_not_a_roadmap
    R1322-EX3:
      - tests/test_r1322_complete_article_scanners.py::test_metric_values_and_confusion_counts_match_documented_results
    R1322-EX4:
      - tests/test_r1322_complete_article_scanners.py::test_scientific_limits_and_editorial_declarations_are_preserved
    R1322-EX5:
      - tests/test_r1322_complete_article_scanners.py::test_citation_reference_map_is_bidirectional
    R1322-EX6:
      - tests/test_r1322_complete_article_scanners.py::test_exports_are_readable_and_conserve_tables_numbers_and_sections
    R1322-EX7:
      - tests/test_r1322_complete_article_scanners.py::test_scanner_receipt_binds_actual_retained_input_and_distinguishes_scopes
    R1322-EX8:
      - tests/test_r1322_complete_article_scanners.py::test_manifest_and_previous_artifacts_remain_consistent
---

# SPEC-935-R1322 — Artigo completo e scanners do manuscrito v16

## Objetivo e autorização

Atender aos pedidos sucessivos de gerar o artigo completo e aplicar scanners
noológico e outros. Produzir nova redação integral, aprofundada e convencional
em português, com resumo/abstract, fundamentação crítica, método, resultados,
discussão, conclusão, declarações e referências. Entregar Markdown, PDF e DOCX,
suplemento de rastreabilidade e relatório da execução real dos scanners.

O artefato será um **rascunho completo, não pronto para submissão**, porque nenhum
novo documento de origem/licença/ética/rótulos/participantes foi fornecido.
Autorização para escrever não equivale a sanar esses bloqueadores. Não haverá
submissão, publicação, recálculo do workbook ou nova análise experimental.

## Entradas e preservação

- Manuscrito original, M0–M9, especialmente M2/M3/M4/M8; SPEC R1314/R1316/R1320.
- Bibliografia já auditada, com fontes adicionais delimitadas e conferidas em
  página primária/registro persistente antes de uso.
- Baseline SHA-256 de 18 arquivos editoriais anteriores retido em
  `/tmp/opencode/r1322_protected_baseline.json` antes da edição.
- Não modificar o manuscrito original, M0–M9, workbooks ou exportações anteriores.
- Não abrir/baixar imagens, embeddings, IDs, linhas OOF ou arquivos Excel; não
  transferir quaisquer desses dados a terceiros.

## Invariantes científicos

- Preservar a coorte de 1.960 pares por imagem, 936 TEA e 1.024 NAO_TEA.
- Preservar 566 registros VGG19 sem par fora da comparação comum dos três braços.
- Reproduzir os 18 valores métricos e 12 contagens das matrizes de M4, sem
  reprocessar scores. Aritmética descritiva entre totais publicados será rotulada.
- Não recalcular em Python as métricas de relevância definidas no workbook nem
  chamá-las de importância condicional da MLP.
- Não tratar 1.960 registros como pessoas; dependência/vazamento permanece risco
  não quantificado, não ocorrência comprovada.
- Não inferir superioridade estatística, equivalência, validade clínica/psicológica,
  generalização, efeito causal, calibração ou validação externa inexistentes.
- Explicitar 64 entradas nos braços individuais e 128 na concatenação; mesma
  configuração de MLP não significa mesma quantidade de pesos de entrada.
- Distinguir pré-processamento no treino externo, validação interna para parada
  antecipada e possível validação agrupada futura, sem declarar reanálise feita.
- Não atribuir à v16 o DOI Mendeley candidato ou a licença daquele depósito.
- Manter autoria, ORCID, financiamento, conflitos e situação ética pendentes;
  declarar assistência de IA efetivamente usada, sujeita à revisão dos autores.

## Entregáveis

No diretório `producao_cientifica/auditoria/artigo_v16/artigo_completo_r1322/`:

1. `ARTIGO_COMPLETO.md` — manuscrito autônomo, não mera lista de recomendações.
2. `SUPLEMENTO_RASTREABILIDADE.md` — proveniência documental, fontes bibliográficas,
   mapa de números/alegações e limitações, sem divulgar dados individuais.
3. `artigo_completo_v16.pdf`, `.docx`, `.tex` — exportações fiéis ao novo Markdown.
4. `build_article.py` — conversor local reutilizando funções do exportador anterior
   em modo de biblioteca, sem executar seu `main` nem sobrescrever suas saídas.
5. `run_scanners.py`, `SCANNERS_RESULTADO.json`, `RELATORIO_SCANNERS.md` — execução
   dos cinco diagnósticos e triagem científica/força de alegação, com hash do texto,
   versão/hash das implementações, parâmetros e distinção de escopo.
6. `MANIFESTO.json` e `QA_ENTREGA.md` — hashes, ferramentas, gates e limites.

Teste focal: `tests/test_r1322_complete_article_scanners.py`.

## Contrato dos scanners

Executar `DiagnosticPipeline` local no domínio `machine_learning`, com
`corpus_mode="retained"`, hash e ID explícitos, metas ligadas ao artigo e módulo
social ativado com as seções corretas. Não usar o modo de autodescoberta do Core
como se fosse avaliação do artigo. Registrar noológico, teleológico, síntese
evolutiva, potencialidade e social; executar também triagem científica lexical e
força de alegação com módulos locais disponíveis. Falha ou módulo não executado
deve permanecer explícito; nunca preencher resultado presumido.

Potencialidade inspeciona capacidades do ecossistema e a síntese evolutiva deriva
de lacunas dos demais módulos: não são pareceres independentes do manuscrito.
Índices de cobertura/SRI/impacto/SROI são heurísticas, não validade científica,
nota, benefício social/financeiro medido, aprovação ética ou aceite. Confrontar
alertas com frases/localizadores; registrar falso positivo sem alterar conteúdo
correto apenas para elevar um score. Não modificar os scanners nesta tarefa.

## Critérios de aceitação

| ID | Critério |
|---|---|
| AC-1 | O novo artigo contém título, resumo/abstract, seis seções centrais, resultados com tabelas, discussão aprofundada, referências e declarações editoriais; tem conteúdo integral, sem fabricar resultados para ampliar extensão. |
| AC-2 | Os 18 valores de métricas e 12 contagens são idênticos aos de M4; coorte e exclusões permanecem explícitas e corretas. |
| AC-3 | Origem/licença/ética, rótulos, participante e validação externa mantêm limites; Mendeley não aparece como fonte confirmada e a análise futura está separada de procedimentos executados. |
| AC-4 | Referências finais são citadas no corpo; cada fonte nova tem identidade/URL/uso/limite registrados no suplemento; fontes retratadas não sustentam resultados. |
| AC-5 | PDF compila sem erro fatal, tem texto extraível e seções/números preservados; DOCX é OOXML legível, conserva tabelas e fórmulas legíveis. |
| AC-6 | Manifesto liga Markdown, exportações e scanners por hashes reais, registra versões e status não submetível, sem alegar revisão independente inexistente. |
| AC-7 | O recibo dos scanners comprova texto retido e os cinco componentes, além das triagens complementares; erros, módulos não aplicáveis e escopo do potencial/social/evolutivo são distinguidos. |
| AC-8 | Relatório interpreta os alertas sem transformá-los em nota de rigor, diagnóstico ou chancela; revisão humana e pendências críticas ficam explícitas. |
| AC-9 | Testes focais/regressões relevantes e higiene de diff passam; baseline de 18 arquivos anteriores permanece inalterado. |

## RED → GREEN → REFACTOR e parada

1. Criar testes de existência/conteúdo, números, exportações, recibo e preservação;
   observar falha inicial porque o novo artigo e saídas não existem.
2. Redigir o artigo/suplemento com resultados conservados e executar conversão e
   scanners locais. Gerar relatório interpretativo separado do artigo.
3. Revisar coerência, citações, alertas e exportações; corrigir redação ou conversão
   somente se necessário, sem adulterar evidência para satisfazer scanners.
4. Verificar testes, hashes, diff, diagnóstico estrutural e registrar reflexão.

Interromper alegações de submissão enquanto faltarem direitos/ética/proveniência;
entregar o rascunho completo com pendências. Nenhuma promessa de 10/10, Qualis A1,
ausência de plágio ou aceitação editorial.

## Critérios de aceitação executáveis

- `R1322-EX1` — Arquivos do artigo e suporte existem e não estão vazios.
- `R1322-EX2` — Manuscrito integral tem estrutura e extensão, não é apenas roteiro.
- `R1322-EX3` — Métricas e contagens reproduzem M4 sem alteração.
- `R1322-EX4` — Limites científicos e declarações de pendências permanecem explícitos.
- `R1322-EX5` — Referências selecionadas estão citadas e têm trilha no suplemento.
- `R1322-EX6` — PDF/DOCX legíveis preservam cinco tabelas, legendas, fórmulas e números.
- `R1322-EX7` — Recibo corresponde ao texto retido e relatório diferencia escopos.
- `R1322-EX8` — Manifesto confere hashes e preservação dos 18 arquivos anteriores.

## Observação de evidência

Os testes e critérios narrativos foram definidos antes da produção; a seção e o
mapeamento executável acima explicitam os mesmos testes no formato aceito pelo
parser nativo. O RED inicial foi executado pelo terminal e seu log foi preservado,
mas não emitiu recibo nativo de TDDHistory. Portanto, qualquer SpecVerifier usado
nesta rodada sem tal recibo deve permanecer `criteria_only`, sem alegar validação
cronológica nativa `software_delivery_gate`. Essa distinção não altera os resultados
observados de pytest nem os transforma em avaliação científica.

## Execução local observada

- RED de terminal: oito falhas pela ausência da nova entrega; correção de legenda
  órfã teve RED adicional específico antes do ajuste do conversor local.
- Artigo integral gerado em Markdown, PDF de 19 páginas e DOCX com cinco tabelas;
  14 referências citadas, suplemento e declarações de pendências.
- Cinco componentes diagnósticos e duas triagens complementares executados; 32
  alertas de força de alegação confrontados com trechos, sem reescrever negações
  corretas para elevar score. Social usa pressupostos não observados e não serve
  como evidência de SROI ou certificação; teleologia exibiu exigências fora do
  escopo. Essas limitações estão expostas, não ocultadas.
- Pytest focal e regressões: 98 aprovados. SpecVerifier: 8/8 critérios runtime,
  `criteria_only`, sem histórico nativo RED válido. BehavioralGate: entrega local
  do rascunho permitida com confiança neutra/default, sem promoção de confiança.
- Dezoito arquivos editoriais anteriores permaneceram com os hashes preservados.
  Revisão independente bloqueada antes de inferência; nenhuma revisão externa,
  aprovação ética ou condição de submissão é alegada.
