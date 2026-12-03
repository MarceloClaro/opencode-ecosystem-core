---
spec_id: SPEC-935-R1336
title: Pipeline de mapa topográfico com DEM Terrarium real
component: projects.agentic_geospatial_adaptation.topographic_map
status: implemented
test_file: tests/test_r1336_topographic_map_dem_pipeline.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1336-TILES:
      - tests/test_r1336_topographic_map_dem_pipeline.py::test_tile_indices_follow_web_mercator_inverse
      - tests/test_r1336_topographic_map_dem_pipeline.py::test_tile_bounds_are_meters_and_degrees
    R1336-DECODE:
      - tests/test_r1336_topographic_map_dem_pipeline.py::test_terrarium_decode_matches_documented_channels
      - tests/test_r1336_topographic_map_dem_pipeline.py::test_load_dem_mosaics_tiles_and_crops_buffer
    R1336-GATES:
      - tests/test_r1336_topographic_map_dem_pipeline.py::test_load_dem_fails_closed_on_missing_hash_or_source
      - tests/test_r1336_topographic_map_dem_pipeline.py::test_real_downloaded_tiles_have_auditable_provenance
    R1336-CONTOURS:
      - tests/test_r1336_topographic_map_dem_pipeline.py::test_marching_squares_is_deterministic_on_saddle
    R1336-OUTPUTS:
      - tests/test_r1336_topographic_map_dem_pipeline.py::test_geojson_lines_are_in_area_and_carry_attribution
      - tests/test_r1336_topographic_map_dem_pipeline.py::test_svg_has_contours_legend_scale_and_attribution
      - tests/test_r1336_topographic_map_dem_pipeline.py::test_build_map_is_deterministic_and_hashes_outputs
---

# SPEC-935-R1336 — Pipeline de mapa topográfico com DEM Terrarium real

## Objetivo

Produzir, no Core, um mapa topográfico a partir de um DEM público real, com
proveniência auditável: tiles Terrarium baixados de fonte autorizada pelo usuário,
decodificação determinística, mosaicagem, curvas de nível por marching squares e
saídas em GeoJSON (EPSG:4326) e SVG, acompanhadas de manifesto com hashes.

Esta é a primeira etapa de **produção** de mapa topográfico no Core; R1334 converteu
e auditou o curso e R1335 criou a capacidade de planejamento/auditoria. Nenhuma
etapa desta spec instala dependências, executa GDAL/QGIS, usa credenciais ou
alega validação externa, precisão cartográfica comprovada, nota, Qualis ou aceite.

## Fonte autorizada e escopo do download

- Conjunto: **Terrain Tiles**, gerenciado por Mapzen (Linux Foundation Project),
  registry <https://registry.opendata.aws/terrain-tiles/>.
- Bucket público: `elevation-tiles-prod`, região `us-east-1`, sem conta AWS.
- Padrão de URL: `https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png`.
- Formato: PNG Terrarium em EPSG:3857; decodificação documentada em
  <https://github.com/tilezen/joerd/blob/master/docs/formats.md>:
  `elevacao_m = (R * 256 + G + B / 256) - 32768`.
- Área: Campos do Jordão/SP, Brasil; ponto central `-22.73, -45.59`; zoom 13;
  mosaic 2×2 a partir de `x=3058, y=4627`.
- Os quatro tiles responderam HTTP 200 e cabeçalho
  `x-amz-meta-x-imagery-sources: srtm/S23W046.tif` em 2026-11-28. A documentação
  de fontes (<https://github.com/tilezen/joerd/blob/master/docs/data-sources.md>)
  indica SRTM em terra nesse zoom. O cabeçalho real prevalece sobre a inferência.
- Atribuição obrigatória (<https://github.com/tilezen/joerd/blob/master/docs/attribution.md>):
  `SRTM data courtesy of the U.S. Geological Survey.`; citação recomendada:
  `Terrain Tiles was accessed on 2026-11-28 from https://registry.opendata.aws/terrain-tiles.`
  Também é registrada a atribuição do material didático de origem: Ujaval Gandhi,
  Spatial Thoughts, CC BY 4.0, obra derivada, sem endosso.

## Contrato

1. `tile_xy(lat, lon, zoom)` usa a inversa de Web Mercator com `asinh(tan(lat))`;
   `tile_bounds(...)` devolve bbox em metros (EPSG:3857) e graus (EPSG:4326) e o
   tamanho do pixel em metros. Nenhuma biblioteca de projeção é necessária.
2. `decode_terrarium(rgb)` aplica a fórmula documentada, em `numpy`, com canais
   na ordem R, G, B. O carregador converte BGR do `cv2` antes de decodificar e
   remove a borda de 2 pixels quando o tile mede 260×260.
3. `load_dem(...)` falha fechado com `ok=False` quando falta tile, quando o
   SHA-256 não confere ou quando o cabeçalho/fonte declarado não corresponde ao
   esperado. Nunca lança exceção em caminho de dados ausente.
4. `contour_segments(grid, level)` implementa marching squares determinístico,
   incluindo resolução de sela pelo valor do centro da célula. A mesma grade e
   o mesmo nível produzem exatamente os mesmos segmentos.
5. `build_topographic_map(config)` grava `contours.geojson`, `map.svg`,
   `source_audit.json` e `map_manifest.json` em
   `projects/agentic-geospatial-adaptation/topographic/`, com hashes SHA-256 de
   cada saída. Duas execuções com a mesma configuração e os mesmos tiles geram
   os mesmos hashes de GeoJSON e SVG.
6. O GeoJSON contém apenas `LineString` em WGS84, dentro da bbox da área, com
   `level_m` em cada feição e metadados de proveniência no documento.
7. O SVG contém curvas por nível, legenda, escala derivada do tamanho do pixel,
   título, atribuição SRTM/USGS e citação do Terrain Tiles. É uma renderização
   esquemática do Core, não produto cartográfico validado.
8. `download_tiles(config)` é a única operação de rede e só é chamada
   explicitamente pelo operador; registra URL, data, HTTP status, `ETag`,
   `Last-Modified`, `X-Imagery-Sources`, SHA-256 e tamanho de cada tile.
9. O download é limitado aos quatro tiles declarados. Não há varredura de rede,
   credenciais, analytics, scripts de terceiros ou modifications fora da pasta
   `projects/agentic-geospatial-adaptation/topographic/`.

## Critérios de aceitação

- Testes locais com `cv2` e `numpy` já instalados; nenhuma nova dependência.
- RED registrado por falha de asserção (interface presente, comportamento ausente)
  e GREEN executado após a implementação e o download autorizado.
- `git diff --check`, suítes R1334/R1335, `opencode.json --check` e `doctor`
  permanecem sem falhas.
- Limites declarados: SRTM nominal de 30 m, tiles de 2017, curvas derivadas de
  superfície reamostrada, sem controle de precisão, sem uso para navegação e sem
  validação externa.
