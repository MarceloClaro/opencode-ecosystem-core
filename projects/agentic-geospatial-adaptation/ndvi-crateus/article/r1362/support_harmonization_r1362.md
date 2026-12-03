# Mitigação do suporte espacial MODIS–CHIRPS — R1362

**Status:** auditoria local aditiva concluída; resultado ainda não incorporado
ao PDF R1359. Este documento não certifica a qualidade científica do artigo.

## O que foi recalculado

A análise usa como suporte operacional a extensão projetada efetivamente
registrada nos metadados MODIS locais: **161 × 161 células**, resolução de
231,656358 m e lado de **37,296674 km** no plano sinusoidal, totalizando
**1.391,041868 km²**. Isso não é a janela nominal de 40 × 40 km nem um limite
municipal.

Os 35 GeoTIFFs CHIRPS v3.0 locais (1991–2025; EPSG:4326; passo nominal de
0,05°) foram ponderados pela área de interseção de cada célula com a extensão
MODIS, em projeção sinusoidal esférica de igual área. As bordas curvas das
células foram aproximadas com 8, 16, 32 e 64 segmentos; pesos de 32 e 64
segmentos diferiram em no máximo `8,41 × 10⁻¹⁰` da área total da pegada. A
conservação da área teve erro relativo de `2,19 × 10⁻¹²`.

Uma verificação geométrica separada, por integração direta das larguras de
interseção em faixas de latitude (2.048 e 8.192 pontos médios por célula),
concordou com o recorte poligonal: diferença máxima por célula de
`2,81 × 10⁻¹⁰` da área da pegada; erro de área total de `1,34 × 10⁻¹⁴`. São
contraprovas numéricas locais, não validação geodésica externa.

## Resultado e sensibilidades

| Suporte CHIRPS | p20 (mm) | Anos abaixo do p20 (2006–2025) |
|---|---:|---|
| Janela legada 9 × 9 | 545,392853 | 2010, 2012 e 2013 |
| Retângulo ponderado (R1353) | 559,516032 | 2010, 2012 e 2013 |
| Pegada projetada MODIS (R1362) | **560,790680** | **2010, 2012 e 2013** |

O p20 harmonizado foi calculado pelo quantil linear da série 1991–2020 e
aplicado à série 2006–2025. Os 53 pixels CHIRPS que intersectam a pegada
apresentaram cobertura válida de 100% em cada ano. A reconstrução da média
legada reproduziu `analysis_summary.json` com erro absoluto máximo de 0 mm.

A coincidência dos três anos secos não demonstra equivalência entre os
suportes, validação local do CHIRPS, significância estatística ou relação
causal. A regra continua sendo um limiar descritivo de uma linha de base
específica; a precipitação CHIRPS é assumida constante dentro de cada célula.

## Integridade, revisão e próximos passos

- R1353 e R1359 foram preservadas; hashes antes/depois coincidem. Nenhum dado
  geoespacial novo foi baixado e nenhuma dependência foi instalada.
- A auditoria integral e os hashes estão em
  `support_harmonization_audit_r1362.json`; código reexecutável em
  `build_r1362_support_harmonization.py`.
- Testes locais verificam proveniência, geometria, conservação/convergência,
  sensibilidades, reprodução e preservação dos manifestos anteriores.
- Revisão externa ou por pares não ocorreu. O workflow interno
  `workflow-712bad529f204fb89dc53b5cd7789e45` foi bloqueado antes de executar
  etapas por ausência de agente interno elegível. Duas tentativas de especialistas
  também pararam por restrições do executor. Portanto, esta mitigação é uma
  análise técnica local, não revisão independente.
- A atualização do texto completo e a recompilação de uma nova versão do artigo
  permanecem separadas desta auditoria. O PDF R1359 continua reportando as
  sensibilidades anteriores e não deve ser tratado como se já incorporasse o
  p20 de 560,790680 mm.

## Reprodução

```bash
.venv/bin/python projects/agentic-geospatial-adaptation/ndvi-crateus/article/r1362/build_r1362_support_harmonization.py
.venv/bin/python -m pytest -q tests/test_r1362_harmonizacao_suporte_espacial.py
```

SHA-256 do JSON no momento desta redação:
`e02e6514a8c1e25edea114fe1dfdcede8e52d221f899562c7c41309e36417df4`.
