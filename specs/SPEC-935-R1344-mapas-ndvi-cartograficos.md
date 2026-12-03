---
spec_id: SPEC-935-R1344
title: Mapas NDVI cartográficos dos pares seco→seguinte em Crateús-CE
component: projects.agentic_geospatial_adaptation.ndvi_maps
status: implemented
test_file: tests/test_r1344_ndvi_cartographic_maps.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1344-GRID:
      - tests/test_r1344_ndvi_cartographic_maps.py::test_sinusoidal_to_wgs84_maps_center_within_pixel
      - tests/test_r1344_ndvi_cartographic_maps.py::test_regular_wgs84_grid_and_world_file_are_consistent
    R1344-RASTER:
      - tests/test_r1344_ndvi_cartographic_maps.py::test_ndvi_classes_are_deterministic_and_cover_range
      - tests/test_r1344_ndvi_cartographic_maps.py::test_annual_max_composite_masks_invalid_reliability
      - tests/test_r1344_ndvi_cartographic_maps.py::test_render_png_uses_class_colors_and_nodata
    R1344-CARTOGRAPHY:
      - tests/test_r1344_ndvi_cartographic_maps.py::test_render_svg_has_title_legend_north_scale_grid_attribution_limits
    R1344-OUTPUTS:
      - tests/test_r1344_ndvi_cartographic_maps.py::test_build_maps_writes_six_year_pairs_with_hashes
      - tests/test_r1344_ndvi_cartographic_maps.py::test_build_maps_uses_only_downloaded_modis_and_is_reproducible
      - tests/test_r1344_ndvi_cartographic_maps.py::test_real_modis_sources_have_auditable_provenance
---

# SPEC-935-R1344 — Mapas NDVI cartográficos dos pares seco→seguinte

## Objetivo

Produzir 6 mapas NDVI para os pares de anos secos identificados no R1342 e seus
anos seguintes: **2010/2011, 2012/2013 e 2013/2014**, em uma janela de 40 km ×
40 km centrada em Crateús–CE. Cada ano é representado pelo **máximo por pixel**
das composições 16-diais válidas do MOD13Q1 (maximum value composite), com
máscara de `pixel_reliability`. A entrega é visual e descritiva; não estabelece
causa, não certifica conformidade normativa e não alega validação externa, nota,
Qualis, aceite ou precisão cartográfica comprovada.

## Escopo decidido pelo usuário

- Pares seco→seguinte: 2010/2011, 2012/2013 e 2013/2014.
- **Seis papéis de mapa, cinco anos únicos**: `2010_seco`, `2011_seguinte`,
  `2012_seco`, `2013_seco`, `2013_seguinte` e `2014_seguinte`. O ano de 2013
  aparece duas vezes — como ano seco do par 2012→2013 e como ano seguinte do
  par 2013→2014 — com título e arquivo próprios em cada papel.
- Formatos por papel: PNG (visualização), SVG (figura vetorial com legendas e
  títulos) e GeoTIFF float32 acompanhado de world file `.tfw`.
- Referência espacial de saída: grade regular em **SIRGAS2000/WGS84**, com rótulos
  em latitude/longitude. O mosaico MODIS original é sinusoidal; a conversão usa
  a transformação inversa documentada pelo produto, com raio de 6.371.007,181 m.

## Convenções cartográficas adotadas

O acesso automatizado às páginas oficiais do IBGE e do INPE falhou (403/404 e
limite do provedor de busca). Portanto **não se afirma conformidade certificada
com norma específica**. O layout adota elementos usualmente exigidos em produtos
cartográficos dessas instituições:

- título e subtítulo com área, período, sensor e métrica;
- legenda classificada com todas as classes e a condição "sem dados";
- norte orientado para cima, com seta e letra `N`;
- escala gráfica em km e escala numérica aproximada;
- grade geográfica em graus, com rótulos de latitude e longitude;
- fonte, data de referência dos dados, responsável pela geração e atribuição;
- limites explícitos: observacional, sem validação externa, sem uso para
  navegação e sem precisão cartográfica comprovada.

As classes NDVI abaixo são **limiares adotados neste estudo**, inspirados na
visualização de produtos de vegetação do INPE; não são uma norma oficial:

| Classe | Intervalo NDVI | Cor |
|---|---|---|
| Água / nuvem / sem vegetação | `< 0.0` | `#6b7f99` |
| Solo exposto / vegetação esparcida | `[0.0, 0.2)` | `#b99a63` |
| Vegetação baixa | `[0.2, 0.4)` | `#d9c45b` |
| Vegetação moderada | `[0.4, 0.6)` | `#8fbf63` |
| Vegetação densa | `[0.6, 0.8)` | `#3f8f4a` |
| Vegetação muito densa | `[0.8, 1.0]` | `#1e5c34` |
| Sem dados / máscara de qualidade | `NaN` | `#d9d9d9` |

## Contrato computacional

1. `sinusoidal_to_wgs84(x, y, radius)` inverte a projeção sinusoidal esférica:
   `lat = graus(y/R)`, `lon = graus(x / (R·cos(lat)))`. O centro de um arquivo
   TESViS de teste deve ficar a menos de um pixel do centro declarado.
2. `grid_definition(bounds, resolution_deg)` cria uma grade regular de centros
   de pixel em WGS84. `world_file_lines(grid)` devolve os seis parâmetros
   afins: `dLon, 0, 0, -dLat, lon_min + dLon/2, lat_max - dLat/2`.
3. `resample_to_grid(source, grid, xllcorner, yllcorner, cellsize, rows, cols)`
   faz vizinho mais próximo por índices calculados pela transformação inversa;
   pixels fora da fonte viram `NaN`.
4. `ndvi_class(value)` é determinístico nos limites da tabela. Valores não
   finitos retornam a classe "sem dados". `CLASS_TABLE` é a única fonte de
   cores, usada tanto no PNG quanto na legenda do SVG.
5. `annual_max_composite(modis_dir, year)` lê somente arquivos locais
   `A*_{NDVI_BAND}.json.gz` e seus pares de reliability, aplica a máscara do
   R1342 e retorna o máximo por pixel entre as datas válidas, a contagem de
   datas e o arquivo vencedor por pixel. Nenhuma operação de rede é feita.
6. `render_png` e `render_svg` produzem figuras determinísticas a partir da
   mesma tabela de classes. O SVG incorpora o PNG como URI `data:` para ser
   autocontido e inclui título, legenda, norte, escala, grade, atribuição e
   limitações.
7. `MAP_SLOTS` define os seis papéis. `build_maps(config)` grava, em
   `projects/agentic-geospatial-adaptation/ndvi-crateus/maps/`, para cada slot:
   `ndvi_{slug}.png`, `ndvi_{slug}.svg`, `ndvi_{slug}.tif` e `ndvi_{slug}.tfw`,
   além de `maps_summary.json`, `source_audit.json`, `maps_manifest.json` e
   `README.md`. A composição anual é calculada uma vez por ano único e
   reaproveitada pelos papéis que compartilham o ano. O GeoTIFF é escrito por
   OpenCV (float32) e **não contém geotag embutido**; o `.tfw` e o README
   declaram o CRS.
8. O manifesto registra hashes SHA-256, resolução, anos únicos, a lista de
   slugs dos seis papéis, contagem de datas por papel,
   `externally_validated: false`, atribuição do curso e a ressalva de que as
   classes são limiares adotados, não norma certificada.

## Critérios de aceitação

- Suíte R1344 com RED e GREEN locais pelo mesmo arquivo de teste e fingerprint.
- 6 papéis × 3 formatos + world files (24 arquivos de mapa) gerados a partir
  dos MODIS já baixados, cobrindo 5 anos únicos; 2013 com dois títulos distintos.
- Centro sinusoidal convertido dentro da tolerância de um pixel; world file
  coerente com a grade; PNG e SVG com as mesmas cores de legenda.
- Elementos cartográficos presentes no SVG: título, legenda, norte, escala,
  grade, fonte, atribuição e limitações.
- `git diff --check` e suítes geoespaciais R1334/R1335/R1336/R1342/R1344 sem
  falhas; nenhuma credencial usada; nenhum novo download.

## Fora de escopo

- Não há download de novos dados, uso de Landsat/Sentinel, credenciais ou
  execução de scripts de terceiros.
- Não há alegação de conformidade formal com IBGE/INPE, precisão cartográfica
  comprovada, validação externa, nota, Qualis, aceite ou uso para navegação.
- Não há inferência causal: os pares servem apenas à comparação visual da
  cobertura vegetal observada.
