---
spec_id: SPEC-935-R1342
title: Série NDVI MODIS e recuperação pós-seca em Crateús-CE
component: projects.agentic_geospatial_adaptation.ndvi_pipeline
status: implemented
test_file: tests/test_r1342_ndvi_recovery.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1342-WINDOW:
      - tests/test_r1342_ndvi_recovery.py::test_window_bounds_cover_40_km_around_crateus
      - tests/test_r1342_ndvi_recovery.py::test_chirps_pixel_window_uses_tiepoint_and_scale
    R1342-RAIN:
      - tests/test_r1342_ndvi_recovery.py::test_chirps_window_mean_ignores_nodata
      - tests/test_r1342_ndvi_recovery.py::test_baseline_p20_threshold_is_deterministic
    R1342-MODIS:
      - tests/test_r1342_ndvi_recovery.py::test_parse_modis_dates_filters_analysis_years
      - tests/test_r1342_ndvi_recovery.py::test_date_batches_respect_ten_date_limit
      - tests/test_r1342_ndvi_recovery.py::test_decode_modis_subset_uses_declared_scale
      - tests/test_r1342_ndvi_recovery.py::test_reliability_mask_removes_cloudy_and_fill_pixels
    R1342-ANNUAL:
      - tests/test_r1342_ndvi_recovery.py::test_annual_metric_is_max_of_valid_date_medians
      - tests/test_r1342_ndvi_recovery.py::test_recovery_flags_follow_p20_and_next_year
    R1342-OUTPUTS:
      - tests/test_r1342_ndvi_recovery.py::test_render_svg_has_series_markers_attribution_and_limits
      - tests/test_r1342_ndvi_recovery.py::test_build_report_is_deterministic_and_hashes_outputs
      - tests/test_r1342_ndvi_recovery.py::test_real_downloaded_sources_have_auditable_provenance
---

# SPEC-935-R1342 — Série NDVI MODIS e recuperação pós-seca em Crateús-CE

## Objetivo

Produzir uma série anual de NDVI para uma janela de 40 km × 40 km centrada em
Crateús–CE (latitude `-5.1667`, longitude `-40.6667`) entre 2006 e 2025 e verificar,
com regra explícita e auditável, se o NDVI do ano seguinte foi maior que o do ano
classificado como seco. A entrega é diagnóstica e descritiva: não estabelece causa,
eficácia, validação externa, nota, Qualis, aceite editorial ou qualidade garantida.

## Decisões fechadas pelo usuário

- Sensor: **MODIS MOD13Q1**, produto 250 m, composições de 16 dias.
- Seca: ano com precipitação anual do CHIRPS **abaixo do p20** da baseline
  1991–2020, calculado na mesma janela geográfica.
- Métrica anual de vegetação: **máximo anual de NDVI**, operacionalizado como o
  maior valor entre as medianas espaciais das composições válidas de 16 dias.
- Recuperação: `NDVI(y + 1) > NDVI(y)` para ano `y` classificado como seco.
- Download autorizado: somente MOD13Q1 e CHIRPS pelas fontes públicas abaixo.

## Fontes e proveniência

- NDVI: ORNL DAAC TESViS REST, serviço anônimo, produto `MOD13Q1`:
  <https://modis.ornl.gov/data/modis_webservice.html>.
  - Endpoint de datas: `/rst/api/v1/MOD13Q1/dates?latitude=-5.1667&longitude=-40.6667`.
  - Endpoint de subconjunto: `/rst/api/v1/MOD13Q1/subset` com `kmAboveBelow=20`,
    `kmLeftRight=20`, uma banda por requisição e no máximo 10 datas por requisição.
  - Bandas usadas: `250m_16_days_NDVI` e `250m_16_days_pixel_reliability`.
  - Escala NDVI declarada pelo serviço: `0.0001`; fill value `-3000`; faixa válida
    `-2000..10000`. Pixel reliability válido: `0` e `1`; `2`, `3` e `-1` são
    descartados.
  - O TESViS usa o produto MOD13Q1; a página oficial LP DAAC do produto é
    <https://lpdaac.usgs.gov/products/mod13q1v061/>. O acesso direto a HDF no
    LP DAAC exige Earthdata Login e não é utilizado nesta spec.
- Chuva: CHIRPS v3 anual, domínio América Latina, GeoTIFF de 0,05°:
  <https://data.chc.ucsb.edu/products/CHIRPS/v3.0/annual/latam/tifs/chirps-v3.0.{ano}.tif>.
  Documentação: <https://www.chc.ucsb.edu/data/chirps3>.
  Anos baixados para análise e baseline: 1991–2025.
- Atribuição do material didático de origem preservada integralmente:
  `Ujaval Gandhi`, `Spatial Thoughts`, `CC BY 4.0`, obra derivada, sem endosso.
- Nenhuma credencial privada é usada, em especial a credencial HEIG mencionada
  anteriormente pelo usuário; ela permanece sem gravação, envio ou uso.

## Contrato computacional

1. `window_bounds` converte o raio de 20 km em graus, usando 111,32 km por grau
   de latitude e o cosseno da latitude central para longitude. A janela é
   rectangular em graus e centered no ponto declarado.
2. `chirps_pixel_window` converte a janela em índices de linha/coluna do GeoTIFF
   latam, com tiepoint `(-120.0, 35.0)` e incremento `0.05°`. A leitura usa
   `cv2`; valores `-9999.0` e não finitos são ignorados. A média espacial é a
   precipitação anual da janela.
3. `baseline_p20_threshold` usa `numpy.percentile(..., 20, method="linear")` sobre
   os 30 anos de 1991–2020. Um ano é seco quando `chuva[ano] < limite`.
4. `parse_modis_dates` filtra as datas devolvidas pelo TESViS para 2006–2025;
   `date_batches` agrupa no máximo 10 datas por requisição, preservando ordem.
5. `decode_modis_subset` converte a lista plana do TESViS em matriz `nrows × ncols`,
   aplicando a escala declarada no payload. `reliability_mask` conserva somente
   pixels finitos, dentro da faixa válida do NDVI, diferentes do fill e com
   reliability em `{0, 1}`.
6. `date_ndvi_summary` resume cada composição válida pela mediana espatial e pela
   contagem de pixels. `annual_metric` toma o máximo dessas medianas por ano e
   registra quantas composições válidas sustentam o valor.
7. `recovery_rows` compara cada ano seco com o ano seguinte disponível. Quando o
   ano seguinte não existe na série, o campo de recuperação fica vazio; nenhum
   valor é extrapolado.
8. `download_chirps` e `download_modis` são as únicas operações de rede. Registram
   URL, data HTTP, status, hashes, tamanho e, no caso do MODIS, o número de datas
   por lote. Respostas com erro ou estrutura inesperada falham fechado.
9. `build_report` opera somente sobre arquivos locais já baixados e grava, em
   `projects/agentic-geospatial-adaptation/ndvi-crateus/`:
   `ndvi_annual.csv`, `drought_recovery.csv`, `ndvi_series.npy`,
   `ndvi_crateus.svg`, `analysis_summary.json`, `source_audit.json`,
   `ndvi_manifest.json` e `README.md`.
10. O manifesto contém hashes SHA-256 das saídas, contagem de origens, limite
    `externally_validated: false` e a atribuição preservada. Duas execuções com
    os mesmos arquivos locais devem produzir o mesmo manifesto.

## Critérios de aceitação

- Suíte R1342 com asserções falhando no RED e passando no GREEN, com o mesmo
  arquivo de teste e o mesmo fingerprint de spec.
- Downloads autorizados efetivamente executados, com auditoria de hashes.
- Séries e figuras geradas a partir dos arquivos baixados, sem dados sintéticos
  na entrega final.
- `git diff --check`, suítes R1334/R1335/R1336, verificação de configuração e
  `doctor` sem falhas.
- Limites declarados no README e no SVG: comparação observacional, sem alegação
  causal; MODIS 250 m e composições de 16 dias; CHIRPS 0,05°; janela rectangular;
  máscara de qualidade; sem validação externa, nota, Qualis ou aceite.

## Fora de escopo

- Não há uso de Landsat, Sentinel-2, NOAA AVHRR, credenciais Earthdata ou HEIG.
- Não há inferência de causa, atribuição de recuperação à chuva, previsão futura,
  intervenção policy ou recomendação agronômica.
- Não há instalação de dependências, execução de scripts de terceiros ou
  modificações fora da pasta de artefatos R1342 e dos arquivos de código/spec/teste
  desta spec.
