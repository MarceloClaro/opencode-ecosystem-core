---
spec_id: SPEC-935-R1362
title: Mitigação aditiva do suporte espacial MODIS–CHIRPS em Crateús
component: projects.agentic_geospatial_adaptation.ndvi_crateus.article.r1362
status: specified
test_file: tests/test_r1362_harmonizacao_suporte_espacial.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1362-SPEC:
      - tests/test_r1362_harmonizacao_suporte_espacial.py::test_spec_declares_scope_and_fail_closed_constraints
    R1362-FOOTPRINT:
      - tests/test_r1362_harmonizacao_suporte_espacial.py::test_support_audit_uses_exact_modis_grid_footprint
    R1362-CHIRPS:
      - tests/test_r1362_harmonizacao_suporte_espacial.py::test_harmonized_series_has_complete_provenance_and_quantile
    R1362-SENSITIVITY:
      - tests/test_r1362_harmonizacao_suporte_espacial.py::test_legacy_and_rectangle_sensitivities_are_retained
    R1362-PRESERVATION:
      - tests/test_r1362_harmonizacao_suporte_espacial.py::test_r1353_and_r1359_artifacts_remain_unchanged
    R1362-CLAIMS:
      - tests/test_r1362_harmonizacao_suporte_espacial.py::test_audit_does_not_claim_external_or_causal_validation
    R1362-REPORT:
      - tests/test_r1362_harmonizacao_suporte_espacial.py::test_human_report_matches_audit_and_keeps_claims_bounded
---

# SPEC-935-R1362 — Harmonização espacial MODIS–CHIRPS

## Objetivo

Mitigar, em uma revisão estritamente aditiva, o desencontro entre o suporte
espacial da grade MODIS efetivamente retornada e o suporte usado para calcular
o p20 da precipitação CHIRPS. O novo cálculo deve usar a pegada projetada da
grade MODIS local (161 × 161 células sinusoidais) como área operacional e
calcular médias anuais CHIRPS pela área de interseção entre essa pegada e as
células CHIRPS. O resultado será uma nova sensibilidade reprodutível, não uma
validação independente.

## Escopo e limites

- Somente arquivos locais já existentes em `ndvi-crateus/modis/` e
  `ndvi-crateus/chirps/`; nenhum download, dado sintético ou serviço externo.
- Criar artefatos sob `article/r1362/`, sem alterar R1353 ou R1359, incluindo
  seus módulos, recibos, mapas, PDFs e manifestos.
- Determinar a pegada pela georreferência sinusoidal efetivamente registrada
  nos metadados MODIS. A caixa nominal de 40 × 40 km e o retângulo de limites
  geográficos não podem ser tratados como a geometria exata.
- Calcular interseções CHIRPS em projeção sinusoidal de igual área, com bordas
  curvas das células CHIRPS densificadas e precisão/convergência documentadas.
  A esfera e o raio empregados devem ser iguais aos da projeção MODIS local.
- Ler os 35 GeoTIFFs de 1991–2025 sem instalar dependências. Preservar a média
  CHIRPS legada 9 × 9 e a sensibilidade retangular R1353 para comparação.
- Calcular quantil linear p20 na linha de base 1991–2020 e selecionar anos
  abaixo do limiar em 2006–2025. Relatar valores anuais, células/interseções,
  pesos, cobertura espacial, diferenças entre suportes e conjuntos de anos.
- Não afirmar causalidade, recuperação ecológica, equivalência estatística,
  validade de CHIRPS no local ou lacuna bibliográfica. O método é descritivo.
- A implementação deve usar somente bibliotecas já disponíveis no ambiente do
  projeto ou código matemático original local; não instalar dependências.

## Critérios de aceitação

1. `article/r1362/support_harmonization_audit_r1362.json` documenta geometria,
   CRS/raio, hashes de todos os 35 GeoTIFFs e metadados MODIS representativos,
   pesos por célula, série anual, p20 e anos selecionados.
2. O algoritmo representa a pegada efetiva da grade MODIS em vez do retângulo
   de R1353; bordas projetadas curvas de células CHIRPS são aproximadas com
   densificação cuja estabilidade é verificada contra ao menos duas resoluções
   crescentes, com tolerância quantitativa pré-declarada. Um segundo cálculo
   geométrico por integração direta das larguras de interseção por faixa de
   latitude confere os pesos por célula sem reutilizar o recorte poligonal.
3. A soma das áreas ponderadas é compatível com a área projetada da pegada
   dentro da tolerância numérica declarada; pesos são não negativos e
   normalizados por ano apenas sobre células válidas.
4. A média legada reproduz os valores de `analysis_summary.json` com erro
   absoluto máximo inferior a 1e-9 mm. O p20 linear usa exatamente 1991–2020;
   a classificação usa exatamente 2006–2025.
5. Os resultados retêm lado a lado suporte legado, retangular R1353 e pegada
   MODIS efetiva, sem apagar os insumos ou conclusões anteriores.
6. O manifesto local identifica a versão do código, a origem/hash de cada
   entrada e as limitações. `externally_validated`, `causal_claim` e
   `new_geospatial_downloads` são `false`.
7. Testes RED→GREEN cobrem geometria, recorte/interseção, convergência, série,
   quantil, preservação dos manifestos R1353/R1359 e limites de alegação.

## Não fazer

- Não editar R1353, R1359, `analysis_summary.json`, dados, recibos ou produtos
  originais.
- Não substituir os anos secos do manuscrito vigente sem resultado auditado,
  discussão explícita e nova revisão do pacote editorial.
- Não instalar `shapely`, `pyproj`, `rasterio` ou qualquer dependência.
- Não tratar estabilidade dos anos secos como prova de equivalência espacial.
- Não executar coleta web, alterar autenticação, usar dados sintéticos ou
  apresentar revisão automatizada como revisão por pares.

## Gate editorial subsequente

Este ciclo produz primeiro a auditoria espacial. A decisão de incorporá-la ao
manuscrito R1362 depende de validação dos testes e de avaliação independente da
geometria e da redação. A R1359 continua sendo uma linha de base imutável.
