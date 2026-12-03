# NDVI Crateús–CE — R1342

Série observacional de NDVI entre 2006 e 2025 para uma janela de
40 km × 40 km centrada em Crateús–CE (-5.1667, -40.6667).

## Método

- NDVI: MODIS MOD13Q1, composições de 16 dias, 250 m, obtidas pelo serviço REST
  anônimo do ORNL DAAC TESViS. Escala 0,0001; pixels com reliability fora de
  {0, 1}, fill value ou valores fora da faixa válida são descartados.
- Métrica anual: maior valor entre as medianas espaciais das composições válidas
  de cada ano.
- Chuva: CHIRPS v3 anual, GeoTIFF latam de 0,05°, média dos pixels da janela.
- Ano seco: precipitação anual menor que o p20 linear de 1991–2020
  (545.4 mm na janela).
- Recuperação: NDVI(y+1) > NDVI(y) quando y é ano seco. Esta é uma comparação
  observacional, sem alegação causal.

## Achados descritivos

- Anos secos pela regra adotada: 2010, 2012, 2013.
- Anos secos com aumento de NDVI no ano seguinte: 2.
- Anos secos sem aumento: 1.
- Anos secos sem ano seguinte disponível: 0.
- Composições MODIS válidas usadas: 460.

## Arquivos

- `ndvi_annual.csv`: série anual com chuva, NDVI e classificação.
- `drought_recovery.csv`: somente anos secos e a comparação com o ano seguinte.
- `ndvi_series.npy`: array estruturado com uma linha por composição válida.
- `ndvi_crateus.svg`: figura vetorial da série com anos secos marcados.
- `analysis_summary.json`: resumo numérico e limites da análise.
- `source_audit.json`: URLs, status HTTP, hashes e tamanho de cada origem.
- `ndvi_manifest.json`: hashes das saídas e metadados de reprodutibilidade local.

## Atribuição

- Ujaval Gandhi
- Spatial Thoughts
- CC BY 4.0
- Obra derivada, sem endosso.
- CHIRPS v3 data accessed on 2026-11-28 from https://data.chc.ucsb.edu/products/CHIRPS/v3.0/annual/latam/tifs/
- MODIS MOD13Q1 data obtained through ORNL DAAC TESViS on 2026-11-28 from https://modis.ornl.gov/data/modis_webservice.html

## Limites

- Não estabelece causa nem atribui recuperação à chuva.
- Sem validação externa, sem nota, sem Qualis, sem aceite editorial.
- Nenhuma credencial privada foi usada; autorização de download restrita a MODIS e CHIRPS.

## Repetição local

Com os arquivos já baixados em `chirps/` e `modis/`:

```python
from agentic_geospatial_adaptation.ndvi_pipeline import build_report
build_report(config)  # config igual ao usado na geração, sem operação de rede
```

Os arquivos brutos e a auditoria de origem permanecem nesta pasta; nenhuma
etapa de download é disparada por `build_report`.
