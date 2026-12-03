---
spec_id: SPEC-935-R1353
title: Revisão editorial e sensibilidade espacial CHIRPS para o artigo de Crateús-CE
component: projects.agentic_geospatial_adaptation.ndvi_crateus.article
status: specified
test_file: tests/test_r1353_revisao_editorial_suporte_espacial.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1353-SPEC:
      - tests/test_r1353_revisao_editorial_suporte_espacial.py::test_spec_is_loadable_and_declares_scope
    R1353-CHIRPS-LOCAL:
      - tests/test_r1353_revisao_editorial_suporte_espacial.py::test_support_audit_uses_all_local_rasters
    R1353-CHIRPS-RECOMPUTE:
      - tests/test_r1353_revisao_editorial_suporte_espacial.py::test_legacy_series_reproduces_existing_summary
    R1353-CHIRPS-SENSITIVITY:
      - tests/test_r1353_revisao_editorial_suporte_espacial.py::test_roi_weighted_p20_and_dry_years_are_reported
    R1353-MODIS-GEOMETRY:
      - tests/test_r1353_revisao_editorial_suporte_espacial.py::test_modis_returned_grid_is_not_mislabeled_as_exact_40_km
    R1353-METHOD:
      - tests/test_r1353_revisao_editorial_suporte_espacial.py::test_method_describes_pooling_and_support_mismatch
    R1353-EDITORIAL:
      - tests/test_r1353_revisao_editorial_suporte_espacial.py::test_readiness_dossier_separates_evidence_and_blockers
    R1353-PAGES:
      - tests/test_r1353_revisao_editorial_suporte_espacial.py::test_pdf_remains_24_pages_and_clean
    R1353-REANCHOR:
      - tests/test_r1353_revisao_editorial_suporte_espacial.py::test_manifest_anchors_new_audit_without_mutating_prior_receipts
    R1353-SCOPE:
      - tests/test_r1353_revisao_editorial_suporte_espacial.py::test_no_new_geospatial_data_or_external_claims
---

# SPEC-935-R1353 — Revisão editorial e sensibilidade espacial CHIRPS

## Objetivo

Elevar o rigor científico e a prontidão editorial do artigo sobre NDVI/CHIRPS em
Crateús-CE por meio de (i) uma auditoria da compatibilidade espacial entre a
janela CHIRPS e a área MODIS, (ii) uma análise de sensibilidade com pesos de
interseção da área estudada, (iii) esclarecimento de procedimentos já executados
no KMeans, e (iv) um dossiê honesto de bloqueadores de submissão. A classificação
R1351 permanece reproduzível e preservada; a análise nova não sobrescreve seus
recibos.

## Requisitos do usuário e restrições preservadas

- O usuário solicitou elevar a qualidade acadêmica e a pesquisa visando revistas
  nacionais de alta seletividade identificadas como Qualis A1.
- Qualis e aceite editorial não são garantidos. A avaliação depende do periódico,
  área e ciclo aplicáveis, ainda não definidos pelo usuário.
- Manter exatamente 24 páginas, sem quebras artificiais.
- Usar somente os 35 GeoTIFF CHIRPS v3 e os rasters MODIS já existentes; nenhum
  novo download, dado sintético ou credencial.
- Manter o desenho observacional e não atribuir causalidade.
- Preservar artefatos congelados R1350, R1351 e R1352 e specs/testes de ciclos
  anteriores, exceto pela única asserção `manifest["spec_id"]` em
  `tests/test_r1352_legendas_clusters_mapas.py::test_anchor_chain_is_reanchored`.
  O usuário autorizou explicitamente essa exceção estreita para que o teste
  legado espere `SPEC-935-R1353`; nenhuma outra linha desse teste, artefato ou
  recibo anterior pode ser modificada. O novo resultado fica em R1353.
- Não substituir autoria placeholder por nomes inventados; autoria, periódico,
  área CAPES e declarações institucionais permanecem decisões humanas.

## Critérios de aceitação

1. **R1353-SPEC**: esta especificação e o oráculo R1353 são verificáveis.
2. **R1353-CHIRPS-LOCAL**: `chirps_support_audit_r1353.json` documenta o
   georreferenciamento lido dos GeoTIFF existentes, os hashes de todos os 35
   arquivos e duas estatísticas por ano (janela legada 9×9 e média ponderada
   pela área de interseção com o retângulo da área de estudo). A ponderação usa
   a área esférica de interseção de células longitude-latitude; seu pressuposto
   e fórmula ficam explícitos.
3. **R1353-CHIRPS-RECOMPUTE**: a série legada 9×9 reproduz os 20 valores
   `rainfall_mm` de `analysis_summary.json` dentro de 1e-9 mm; os recibos
   existentes permanecem inalterados.
4. **R1353-CHIRPS-SENSITIVITY**: o novo artefato calcula o p20 linear para a
   linha de base 1991–2020 nos dois suportes, reporta ambos os conjuntos de anos
   secos de 2006–2025 e indica explicitamente se coincidem. Valores preliminares
   devem ser confirmados pela execução do script; não se força resultado esperado.
5. **R1353-MODIS-GEOMETRY**: a auditoria lê metadados MODIS locais
   representativos de cada ano e de ambas as bandas, registra a solicitação
   nominal de 20 km por lado e a dimensão retornada (161×161 pixels,
   231,656358264 m), cujo lado calculado no plano sinusoidal é 37,296674 km.
   O texto não apresenta a extensão solicitada como medida exata da extensão
   retornada; a sensibilidade CHIRPS usa o retângulo geográfico declarado e não
   é descrita como interseção exata com a malha MODIS.
6. **R1353-METHOD**: o método esclarece que as cinco medianas anuais por pixel
   (2010–2014) são concatenadas para ajustar o KMeans (129.605 observações
   válidas), e que `k=5` não foi selecionado por comparação sistemática nem
   validado em campo. O silhouette já registrado é reportado como diagnóstico
   interno, não como validade ecológica. A diferença de suporte espacial CHIRPS
   é explicitada junto da sensibilidade, sem ocultar a análise legada.
7. **R1353-EDITORIAL**: `editorial_readiness_r1353.md` separa bloqueadores de
   submissão, revisões científicas executáveis localmente e decisões do autor;
   inclui evidência e localização no manuscrito; registra indisponibilidade da
   busca externa ocorrida nesta sessão. Não inventa estudos, DOI, autores,
   aprovação ética, financiamento ou classificação Qualis.
8. **R1353-PAGES**: PDF final permanece em exatamente 24 páginas, log sem
   `Citation`, `undefined`, `Overfull`, `Underfull` ou destinos PDF duplicados,
   sem `\newpage` ou `\clearpage`.
9. **R1353-REANCHOR**: corpus, scanners, recibos, auditoria de margens e
   manifesto são reancorados ao estado final; o manifesto muda para
   `SPEC-935-R1353` e contém hashes do novo audit e do dossiê editorial.
10. **R1353-SCOPE**: rasters, recibos R1350–R1352, mapas e arquivos de auditoria
    anteriores permanecem intactos; `new_geospatial_downloads` e
    `externally_validated` ficam `false`.
11. **R1353-LEGACY-ANCHOR**: a única alteração autorizada em teste anterior é
    a expectativa de `spec_id` na função
    `test_anchor_chain_is_reanchored`, agora compatível com o manifesto R1353;
    todas as demais asserções e o conteúdo dos recibos anteriores permanecem
    inalterados.

## Fora de escopo / bloqueadores humanos

- Prometer Qualis A1, publicação, nota, aceite ou revisão por pares.
- Escolher periódico ou área CAPES sem orientação do autor e verificação oficial
  do ciclo pertinente.
- Finalizar autoria, afiliações, ORCID, autor correspondente, contribuição,
  financiamento, conflitos de interesse ou declarações institucionais.
- Alegar que a busca bibliográfica foi atualizada: o web search retornou HTTP 402
  e a consulta Crossref via fetch foi bloqueada por indisponibilidade de conexão;
  a bibliografia existente pode ser auditada localmente, mas não expandida nesta
  execução.
- Resolver sem decisão explícita do autor a discrepância entre a extensão
  nominal solicitada ao serviço MODIS e a extensão projetada dos pixels
  retornados; R1353 a documenta como pendência editorial, não altera a janela.
- Alterar os rasters, dados, mapas R1344, recibos de resultados anteriores,
  specs/testes anteriores (exceto a única asserção autorizada definida acima)
  ou declarar causalidade.

## Aditivo de controle de mudança (29/11/2026)

Após a atualização do manifesto R1353, o teste legado
`test_anchor_chain_is_reanchored` falhou exclusivamente porque sua expectativa
de `spec_id` ainda exigia `SPEC-935-R1352`. Com autorização explícita do usuário,
esta especificação permite alterar somente essa asserção para `SPEC-935-R1353`.
O corpo restante do teste, os recibos e os demais artefatos R1350–R1352 ficam
congelados. O teste focal e as regressões relevantes devem passar após a mudança.

## Proveniência

- Área MODIS: limites registrados em `article/ml_areas_r1350.json` e
  `article/numeric_audit_r1351.json`.
- Janela CHIRPS legada: `CHIRPS_ROWS=slice(799,808)` e
  `CHIRPS_COLS=slice(1583,1592)` em `article/build_r1351_numeric_audit.py`.
- Série de referência: `analysis_summary.json`.
- Código do KMeans: `article/build_r1350_ml.py`.
- Insumos raster: `chirps/chirps-v3.0.1991.tif` a
  `chirps/chirps-v3.0.2025.tif`, sem download novo.
