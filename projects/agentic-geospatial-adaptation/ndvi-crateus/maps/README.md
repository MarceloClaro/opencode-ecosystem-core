# Mapas NDVI cartográficos — R1344

Seis mapas para os pares seco→seguinte (2010/2011, 2012/2013 e 2013/2014) na
janela de 40 km × 40 km centrada em Crateús–CE (-5.1667, -40.6667).

## Métrica

Máximo por pixel das composições MOD13Q1 de 16 dias com reliability 0 ou 1
(maximum value composite). O valor é diferente da métrica da série R1342, que
usa o maior valor entre as medianas espaciais das composições válidas.

- 2010: 23 composições válidas, 25921 pixels válidos no máximo anual.
- 2011: 23 composições válidas, 25921 pixels válidos no máximo anual.
- 2012: 23 composições válidas, 25921 pixels válidos no máximo anual.
- 2013: 23 composições válidas, 25921 pixels válidos no máximo anual.
- 2013: 23 composições válidas, 25921 pixels válidos no máximo anual.
- 2014: 23 composições válidas, 25921 pixels válidos no máximo anual.

## Formatos

- `ndvi_SLUG.png`: visualização classificada;
- `ndvi_SLUG.svg`: figura autocontida com título, legenda, norte, escala, grade,
  fonte e limitações;
- `ndvi_SLUG.tif`: matriz float32 de NDVI;
- `ndvi_SLUG.tfw`: world file affine em graus para o GeoTIFF.

Os seis slugs cobrem os seis papéis dos pares: `2010_seco`, `2011_seguinte`,
`2012_seco`, `2013_seco`, `2013_seguinte` e `2014_seguinte`. O ano de 2013
aparece duas vezes, pois é ano seco do par 2012→2013 e ano seguinte do par
2013→2014; cada arquivo tem título próprio.

O GeoTIFF escrito por OpenCV **não contém geotag embutido**. A referência
SIRGAS2000/WGS84 (EPSG:4326 para intercâmbio) é declarada neste README, no SVG e no manifesto; o `.tfw` fornece
a transformação affine.

## Classes

limiares adotados neste estudo; não são norma certificada do IBGE/INPE. A tabela completa está no SVG e em `maps_manifest.json`.

## Atribuição

- Ujaval Gandhi
- Spatial Thoughts
- CC BY 4.0
- Obra derivada, sem endosso.

## Limites

- Mapa observacional: Não estabelece causa nem atribui recuperação à chuva.
- sem validação externa, sem nota, sem Qualis e sem aceite editorial.
- Não usar para navegação; precisão cartográfica não comprovada.
- GeoTIFF escrito por OpenCV não contém geotag embutido; o .tfw declara o affine.

Nenhum dado novo foi baixado nesta etapa; nenhuma credencial foi usada.
Sem alegação de conformidade formal com IBGE/INPE, validação externa, nota,
Qualis, aceite ou precisão cartográfica comprovada.
