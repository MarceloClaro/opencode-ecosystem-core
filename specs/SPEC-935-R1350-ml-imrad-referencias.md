---
spec_id: SPEC-935-R1350
title: Artigo IMRAD de Crateús-CE com agrupamento não supervisionado, níveis de vigor e 24 referências auditáveis
component: projects.agentic_geospatial_adaptation.ndvi_crateus.article
status: specified
test_file: tests/test_r1350_ml_imrad_referencias.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1350-SPEC:
      - tests/test_r1350_ml_imrad_referencias.py::test_spec_is_loadable_and_declares_scope
    R1350-ML-RECEIPT:
      - tests/test_r1350_ml_imrad_referencias.py::test_ml_receipt_exists_and_is_self_describing
    R1350-ML-PARAMS:
      - tests/test_r1350_ml_imrad_referencias.py::test_ml_parameters_are_reproducible
    R1350-ML-AREAS:
      - tests/test_r1350_ml_imrad_referencias.py::test_ml_areas_recompute_from_real_rasters
    R1350-CLASSES:
      - tests/test_r1350_ml_imrad_referencias.py::test_vegetation_quality_levels_and_soil_proxy_disclaimer
    R1350-DELTA:
      - tests/test_r1350_ml_imrad_referencias.py::test_dry_year_transitions_are_quantified_observationally
    R1350-DOIS:
      - tests/test_r1350_ml_imrad_referencias.py::test_24_active_dois_and_legal_oa
    R1350-BIB:
      - tests/test_r1350_ml_imrad_referencias.py::test_bibtex_and_reference_audit_cover_24
    R1350-CITATIONS:
      - tests/test_r1350_ml_imrad_referencias.py::test_all_bib_keys_are_cited_in_body
    R1350-IMRAD:
      - tests/test_r1350_ml_imrad_referencias.py::test_imrad_section_structure_is_explicit
    R1350-ABNT-STATUS:
      - tests/test_r1350_ml_imrad_referencias.py::test_abnt_version_claim_is_recorded_as_inconclusive
    R1350-BUILD:
      - tests/test_r1350_ml_imrad_referencias.py::test_pdf_log_and_margin_audit_remain_clean
    R1350-MANIFEST:
      - tests/test_r1350_ml_imrad_referencias.py::test_manifest_records_r1350_artifacts
---

# SPEC-935-R1350 — IMRAD, agrupamento não supervisionado e 24 referências auditáveis

## Objetivo

Ampliar o artigo de Crateús-CE sem reabrir os pareamentos RED–GREEN de R1345,
R1346 e R1347: (i) transformar a análise observacional em análise quantitativa
de mudança com aprendizado de máquina não supervisionado sobre os rasters MODIS
reais já baixados; (ii) estimar áreas por nível de vigor vegetativo, tratando a
classe mais baixa como proxy NDVI de solo exposto/vegetação esparcida; (iii)
quantificar a variação dessas áreas nos pares seco–seguinte; (iv) reorganizar o
manuscrito em IMRAD com 24 referências de DOI ativo e auditável; (v) registrar
a situação da versão normativa ABNT como inconclusiva, sem certificação.

## Decisões do usuário

- A palavra "provar" é interpretada como **quantificar mudança observada**;
  nenhuma alegação causal, nenhum grupo de controle e nenhuma validação
  externa.
- "Solo" é representado por **proxy NDVI** de menor cobertura, com ressalva
  explícita de que não é mapeamento pedológico.
- As 24 referências são validadas na Crossref REST API, com PDFs open access
  obtidos somente por vias legais e licença observada.
- Nenhum novo download de dados é necessário: os 921 arquivos locais já
  baixados bastam para todo o processamento.

## Critérios de aceitação

1. **R1350-SPEC**: a spec carrega no registro, declara anti-overclaim,
   `externally_validated` permanece `false`, e registra que nenhum novo download
   de dados é necessário.
2. **R1350-ML-RECEIPT**: `article/ml_areas_r1350.json` existe e contém
   esquema, versão, data, proveniência, parâmetros, centróides, limites, áreas,
   transições, métricas de ajuste e hashes dos insumos.
3. **R1350-ML-PARAMS**: o agrupamento usa KMeans com `n_clusters=5`,
   `random_state=42`, `n_init=10`; escala NDVI `0.0001`; `reliability` restrita
   a `{0, 1}`; `raw != -3000`; agregação por mediana temporal por pixel;
   tamanho de célula `231.656358264 m`; anos 2010 a 2014.
4. **R1350-ML-AREAS**: as áreas por classe e ano são recalculadas de forma
   independente a partir dos arquivos `modis/*.json.gz` reais e concordam com
   o recibo em tolerance de 1 km². Nenhum raster sintético é usado.
5. **R1350-CLASSES**: cinco níveis de qualidade vegetativa são nomeados; a
   classe mais baixa é identificada como proxy de solo exposto/vegetação
   esparcida; o manuscrito afirma explicitamente que isso não é mapeamento
   pedológico.
6. **R1350-DELTA**: as transições 2010→2011, 2012→2013 e 2013→2014 são
   quantificadas em km² e em pontos percentuais da área válida, descritas como
   mudança observada, sem verbos causais.
7. **R1350-DOIS**: `article/literature_audit_r1350.json` contém 24 DOIs únicos
   e ativos (`http_status` 200), com título, autores, ano, periódico, tipo e
   relevância. PDFs OA constam somente quando licença observada foi registrada;
   nenhuma fonte não autorizada é usada.
8. **R1350-BIB**: `article/references.bib` e `article/reference_audit.json`
   cobrem os 24 DOIs, preservando as cinco chaves já citadas.
9. **R1350-CITATIONS**: todas as chaves BibTeX são citadas no corpo do artigo.
10. **R1350-IMRAD**: o manuscrito explicita Introdução, Materiais e métodos,
    Resultados, Discussão e Conclusão, preservando os dez módulos e todos os
    invariantes de R1345/R1346/R1347.
11. **R1350-ABNT-STATUS**: `article/abnt_version_check_r1350.json` registra a
    verificação da versão normativa como inconclusiva, com os motivos
    observados; nenhuma alegação de "ABNT 2026 certificada" é feita.
12. **R1350-BUILD**: o PDF é recompilado sem `Citation`, `undefined`,
    `Overfull` ou `Underfull`; a auditoria de margens continua com seis imagens
    dentro da área textual.
13. **R1350-MANIFEST**: `article_manifest.json` registra os hashes dos novos
    artefatos e mantém `externally_validated: false`.

## Fora de escopo

- Alegação de Qualis, nota, aceite, endosso, causalidade, cura ou validação
  externa.
- Novos downloads, Landsat/Sentinel, credenciais ou rasters sintéticos.
- Alteração de `opencode.json` ou criação de novo perfil de agente.
- Modificação dos testes/specs/após o RED aceito neste ciclo.

## Proveniência

- Rasters: 460 composições MOD13Q1 reais (NDVI + `pixel_reliability`) em
  `projects/agentic-geospatial-adaptation/ndvi-crateus/modis/`.
- Série e limiar: `analysis_summary.json` (R1342) e `ndvi_annual.csv`.
- Mapas: `maps/maps_manifest.json` (R1344).
- Bibliografia: Crossref REST API, recibo `literature_audit_r1350.json`.
- Scanners e margens: recibos R1347 revalidados sobre o corpus final.
