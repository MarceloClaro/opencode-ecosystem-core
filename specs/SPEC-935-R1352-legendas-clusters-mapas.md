---
spec_id: SPEC-935-R1352
title: Legendas com áreas e percentuais dos clusters em todos os mapas de Crateús-CE
component: projects.agentic_geospatial_adaptation.ndvi_crateus.article
status: specified
test_file: tests/test_r1352_legendas_clusters_mapas.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1352-SPEC:
      - tests/test_r1352_legendas_clusters_mapas.py::test_spec_is_loadable_and_declares_scope
    R1352-PERCENT:
      - tests/test_r1352_legendas_clusters_mapas.py::test_cluster_percentages_are_derived_from_frozen_r1350
    R1352-LEGEND:
      - tests/test_r1352_legendas_clusters_mapas.py::test_all_six_maps_have_cluster_area_legends
    R1352-TABLE:
      - tests/test_r1352_legendas_clusters_mapas.py::test_consolidated_cluster_percentage_table
    R1352-DISTINCTION:
      - tests/test_r1352_legendas_clusters_mapas.py::test_cartographic_and_cluster_metrics_are_distinguished
    R1352-PAGES:
      - tests/test_r1352_legendas_clusters_mapas.py::test_pdf_has_exactly_24_pages_and_clean_log
    R1352-REANCHOR:
      - tests/test_r1352_legendas_clusters_mapas.py::test_anchor_chain_is_reanchored
    R1352-SCOPE:
      - tests/test_r1352_legendas_clusters_mapas.py::test_no_new_downloads_and_prior_receipts_preserved
---

# SPEC-935-R1352 — Legendas com áreas e percentuais dos clusters em todos os mapas

## Objetivo

Atender ao pedido de acrescentar, em **todos os seis mapas** do artigo, legendas
com as áreas identificadas das classes estudadas e com o percentual de cada
cluster em relação à área estudada, sem reabrir os pareamentos RED–GREEN de
R1342, R1344, R1345, R1346, R1347, R1350 e R1351.

## Decisões do usuário

- "ADICIONE AS IMAGENS DO MAPA COM LEGENDAS DA AREAS IDENTIFICADAS DAS CLASSES
  ESTUDADAS E ANALISADAS": cada uma das seis figuras existentes deve exibir,
  além da legenda cartográfica de sete classes já presente no arquivo SVG, uma
  legenda textual com a área em km² e o percentual de cada uma das cinco classes
  de vigor analisadas.
- "MOSTRE O PERCENTUAL DOS CLUSTES DE CADA CLASSE DA AREA ESTUDADA": os
  percentuais devem ser calculados sobre a área válida anual e consolidados em
  tabela, além de repetidos na legenda do mapa do ano correspondente.
- "TODOS OS MAPAS": os seis slugs do manifesto cartográfico devem ser
  contemplados, incluindo o ano de 2013 reapresentado com papel distinto.

## Critérios de aceitação

1. **R1352-SPEC**: a spec carrega no registro; `externally_validated` permanece
   `false`. Nenhuma alegação de Qualis, nota, aceite, endosso, causalidade ou
   validação externa é introduzida.
2. **R1352-PERCENT**: `article/cluster_percentages_r1352.json` deriva os
   percentuais exclusivamente de `article/ml_areas_r1350.json`, preservado.
   Para cada ano, os cinco percentuais somam 100,000 dentro de tolerância de
   0,005 ponto percentual; as áreas replicam o recibo R1350 sem alteração.
3. **R1352-LEGEND**: o módulo `06_mapas.tex` mantém os seis
   `\includegraphics` dos PNGs reais e acrescenta, para cada um dos seis slugs,
   uma legenda com o ano correspondente, as cinco classes, a área em km² e o
   percentual daquele ano. O ano de 2013 aparece duas vezes, com legendas
   idênticas em conteúdo numérico, pois o mesmo raster é reapresentado.
4. **R1352-TABLE**: uma tabela consolidada com rótulo `tab:percentuais_clusters`
   apresenta os cinco anos e os cinco percentuais por classe, com fonte e
   limitações declaradas.
5. **R1352-DISTINCTION**: o texto declara explicitamente que os sete limiares
   cartográficos (máximo por pixel) e os cinco clusters KMeans (mediana temporal)
   são métricas distintas e não comparáveis diretamente. Nenhuma legenda atribui
   ao mapa cartográfico uma classe de vigor que ele não calcula.
6. **R1352-PAGES**: o PDF `build/artigo_crateus.pdf` continua com exatamente 24
   páginas, log sem `Citation`, `undefined`, `Overfull` ou `Underfull`, e sem
   `\newpage` ou `\clearpage`.
7. **R1352-REANCHOR**: corpus, scanners, recibos, auditoria de margens e
   manifesto são regenerados sobre o estado final; o manifesto registra
   `spec_id: SPEC-935-R1352` e o hash do novo artefato de percentuais.
8. **R1352-SCOPE**: nenhum download geoespacial novo, nenhum raster sintético,
   nenhuma credencial, nenhuma alteração de rasters, PNGs, SVGs, GeoTIFFs ou
   specs/testes de ciclos anteriores. A ressalva suavizada permanece uma única
   ocorrência e a atribuição exata permanece preservada.

## Fora de escopo

- Regeneração dos arquivos cartográficos de R1344: as imagens são as reais já
  produzidas; apenas a apresentação no manuscrito é ampliada.
- Alegação de Qualis, nota, aceite, endosso, causalidade, cura ou validação
  externa.
- Quebras de página artificiais, texto duplicado sem conteúdo auditável ou
  mudança no número de páginas.
- Comando `git commit` sem solicitação explícita do usuário.

## Proveniência

- Recibo ML R1350 (congelado): `article/ml_areas_r1350.json`.
- Auditoria numérica R1351 (congelada): `article/numeric_audit_r1351.json`.
- Manifesto cartográfico R1344 (congelado): `maps/maps_manifest.json`.
- Rasters MODIS MOD13Q1 e CHIRPS v3.0 já presentes no projeto; sem novos insumos.
