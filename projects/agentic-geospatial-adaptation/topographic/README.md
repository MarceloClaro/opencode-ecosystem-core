# Mapa topográfico R1336 — Campos do Jordão/SP

Primeira produção de mapa topográfico no Core a partir de DEM público real.
Antes desta etapa o Core apenas planejava e auditava pipelines geoespaciais
(R1334/R1335).

## Fonte e proveniência

- Conjunto: **Terrain Tiles**, Mapzen / AWS Open Data —
  <https://registry.opendata.aws/terrain-tiles/>
- URL dos tiles: `https://elevation-tiles-prod.s3.amazonaws.com/terrarium/13/{x}/{y}.png`
- Área: mosaico 2×2 no zoom 13, origem `x=3058, y=4627`, centro aproximado
  `-22.73, -45.59` (Campos do Jordão/SP).
- Cabeçalho `x-amz-meta-x-imagery-sources` observado nos quatro downloads:
  `srtm/S23W046.tif`.
- Decodificação Terrarium: `(R * 256 + G + B / 256) - 32768` metros, em
  EPSG:3857. Documentação:
  <https://github.com/tilezen/joerd/blob/master/docs/formats.md>
- Citação: `Terrain Tiles was accessed on 2026-11-28 from https://registry.opendata.aws/terrain-tiles.`
- Atribuição obrigatória: `SRTM data courtesy of the U.S. Geological Survey.`
  (<https://github.com/tilezen/joerd/blob/master/docs/attribution.md>)
- Material didático de origem: **Ujaval Gandhi**, **Spatial Thoughts**,
  **CC BY 4.0**; obra derivada, sem endosso.

URLs, datas HTTP, ETag, `Last-Modified`, tamanho e SHA-256 de cada tile estão em
`source_audit.json`. O download foi autorizado pelo usuário nesta sessão; nenhuma
credencial foi usada.

## Artefatos

| Arquivo | Conteúdo |
|---|---|
| `tiles/13/{x}/{y}.png` | quatro tiles Terrarium baixados, com sidecar `.json` de proveniência |
| `source_audit.json` | auditoria da fonte: URLs, hashes, cabeçalhos, atribuição e limitações |
| `contours.geojson` | 18 níveis de curvas de nível, `LineString` em EPSG:4326 |
| `map.svg` | mapa esquemático com curvas, legenda, escala e atribuição |
| `map_manifest.json` | hashes SHA-256 das saídas, extensão, níveis e estatísticas |

Estatísticas observadas na grade 512×512: elevações de **1.111 m a 1.922 m**,
18 níveis de 50 em 50 m, 33.104 segmentos de contorno. O hash do manifesto é
`0be18a87178b0935a5857d8def912b8f0898367bb8c291c9a670db60677b04b4`.

## Reprodução

```bash
# download (rede, apenas os quatro tiles declarados)
.venv/bin/python - <<'PY'
import sys
sys.path.insert(0, 'projects')
from agentic_geospatial_adaptation import topographic_map as tm
print(tm.download_tiles({
    "output_dir": "projects/agentic-geospatial-adaptation/topographic",
    "zoom": 13, "x0": 3058, "y0": 4627, "count_x": 2, "count_y": 2,
    "accessed_on": "2026-11-28",
    "imagery_sources": ["srtm/S23W046.tif"],
})["ok"])
PY

# processamento offline e determinístico
.venv/bin/python -m pytest tests/test_r1336_topographic_map_dem_pipeline.py -q
```

## Limites declarados

- SRTM tem resolução nominal de 30 m; os tiles datam de 2017 e são reamostrados.
- Curvas são derivadas dessa superfície reamostrada, sem controle de precisão,
  sem georreferenciamento externo e **sem uso para navegação**.
- O SVG é uma renderização esquemática do Core, não um produto cartográfico
  validado. Não houve revisão externa, publicação, nota, Qualis ou aceite.
- Os testes e o par RED/GREEN foram executados localmente; `externally_validated`
  é `false` nos recibos do `TDDHistory`.
