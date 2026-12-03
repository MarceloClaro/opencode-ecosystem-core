---
spec_id: SPEC-935-R1364
title: Integração do suporte CHIRPS harmonizado e compilação do PDF R1364
component: projects.agentic_geospatial_adaptation.ndvi_crateus.article.r1364
status: specified
test_file: tests/test_r1364_pdf_suporte_harmonizado.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1364-SPEC:
      - tests/test_r1364_pdf_suporte_harmonizado.py::test_spec_is_loadable_and_bounded
    R1364-SUPPORT:
      - tests/test_r1364_pdf_suporte_harmonizado.py::test_methods_report_harmonized_support_and_limits
    R1364-RAINFALL:
      - tests/test_r1364_pdf_suporte_harmonizado.py::test_annual_rainfall_values_match_r1362_audit
    R1364-SENSITIVITY:
      - tests/test_r1364_pdf_suporte_harmonizado.py::test_percentile_sensitivity_matches_harmonized_series
    R1364-MAPS:
      - tests/test_r1364_pdf_suporte_harmonizado.py::test_maps_match_dry_years_and_reuse_verified_panels
    R1364-PRESERVATION:
      - tests/test_r1364_pdf_suporte_harmonizado.py::test_r1353_and_r1359_remain_unchanged
    R1364-PDF:
      - tests/test_r1364_pdf_suporte_harmonizado.py::test_pdf_and_manifest_are_current_and_within_page_limit
    R1364-MARGINS:
      - tests/test_r1364_pdf_suporte_harmonizado.py::test_margin_audit_and_bibliography_pass
---

# SPEC-935-R1364 — PDF com suporte espacial harmonizado

## Objetivo

Produzir uma nova versão candidata do artigo (R1364) que incorpore, de forma
coerente no resumo, método, resultados, discussão, mapas e conclusão, a série
CHIRPS recalculada sobre a extensão projetada da grade MODIS efetivamente
retornada, conforme a auditoria R1362. Compilar PDF reproduzível e manter R1353
e R1359 intactas.

## Base e decisões autorizadas

- A área operacional é a extensão da matriz local MODIS 161 × 161, com pixels
  de 231,656358264 m e lado projetado de 37,296673681 km; não é o retângulo
  nominal de 40 × 40 km nem limite municipal.
- O p20 harmonizado R1362 é 560,790680006 mm; a série dos 35 anos e as
  sensibilidades 9 × 9/retangular permanecem lado a lado. Os anos secos sob
  p20 continuam 2010, 2012 e 2013.
- Cópia aditiva da fonte R1359 em `article/r1364/`; não sobrescrever R1353,
  R1359, os dados-fonte ou os mapas originais.
- Usar as figuras existentes para os mesmos três pares, porque a seleção dos
  anos p20 permanece igual. Identificar as figuras como produto MODIS e evitar
  sugerir que precipitação foi mapeada por pixel.
- Preservar autoria informada, nenhuma afiliação inventada, o caráter
  observacional e a ausência de alegações de causalidade, recuperação ecológica,
  gap publicado, aceite, Qualis ou validação externa.

## Critérios de aceitação

1. `article/r1364/main.tex`, módulos, referências e figuras formam fonte LaTeX
   completa, com situação R1364 e declaração explícita de que não houve revisão
   independente/externa. O autor/ORCID/e-mail não mudam; afiliação permanece
   ausente.
2. Método descreve pegada MODIS efetivamente retornada e média CHIRPS ponderada
   pela interseção de células, quantil linear 1991–2020, aplicação 2006–2025,
   erro/convergência local e pressuposto de constância dentro de pixel CHIRPS.
3. Tabela anual de precipitação usa os 20 valores 2006–2025 em
   `support_harmonization_audit_r1362.json`; p10/p15/p20/p25/p30, limiares,
   anos secos e contagens de pares são recomputados da mesma série.
4. Resumo, resultados, discussão e conclusão reportam valores coerentes; a
   janela legada e retângulo R1353 aparecem somente como sensibilidades. A
   interpretação mantém que estabilidade de rótulos não prova equivalência,
   CHIRPS não tem validação pluviométrica local e o resumo espacial não é
   co-registro pixel-a-pixel.
5. Os seis painéis cartográficos existentes correspondem aos pares selecionados
   no novo p20; seus hashes permanecem rastreáveis e as limitações cartográficas
   preexistentes não são removidas.
6. PDF R1364 compila com `latexmk -g -pdf -interaction=nonstopmode -halt-on-error`,
   tem no máximo 24 páginas, citações resolvidas, zero `Overfull`/`Underfull`,
   imagens dentro da área textual declarada e hashes/manifesto atualizados.
7. Testes confirmam preservação dos hashes/manifestos R1353 e R1359. Nenhum dado
   geoespacial é baixado e nenhuma dependência é instalada.
8. Manifesto marca PDF como candidato de trabalho, `externally_validated=false`
   e `independent_review_completed=false`. A compilação não equivale a revisão
   por pares ou prontidão de submissão.

## Critérios de aceitação executáveis

- `R1364-SPEC`: a especificação é carregada com contrato granular válido.
- `R1364-SUPPORT`: o método descreve o suporte harmonizado e seus limites.
- `R1364-RAINFALL`: os valores anuais coincidem com a auditoria R1362.
- `R1364-SENSITIVITY`: quantis, séries e anos secos coincidem com o cálculo.
- `R1364-MAPS`: mapas e hashes correspondem aos pares selecionados.
- `R1364-PRESERVATION`: os manifestos R1353 e R1359 permanecem inalterados.
- `R1364-PDF`: PDF e manifesto estão atuais e dentro do limite de páginas.
- `R1364-MARGINS`: auditoria de margens, citações e bibliografia passa.

## Fora de escopo / bloqueios ainda explícitos

- Não alterar R1353/R1359 ou seus manifestos.
- Não baixar novos dados nem executar busca externa adicional.
- Não alegar validação da projeção por levantamento geodésico, validação CHIRPS
  por pluviômetros ou revisão independente. Os agentes de revisão disponíveis
  falharam por restrições do executor; isso deve permanecer declarado.
- Não tratar a pegada de grade como polígono administrativo ou superfície
  municipal; CHIRPS permanece nativamente a 0,05°.
- Não prometer aceite, Qualis, nota, recomendação editorial ou qualidade
  acadêmica certificada.
