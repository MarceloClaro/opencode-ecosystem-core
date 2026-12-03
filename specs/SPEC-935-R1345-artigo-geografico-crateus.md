---
spec_id: SPEC-935-R1345
title: Artigo geográfico modular sobre NDVI e anos secos em Crateús-CE
component: projects.agentic_geospatial_adaptation.ndvi_crateus.article
status: specified
test_file: tests/test_r1345_artigo_geografico.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1345-SPEC:
      - tests/test_r1345_artigo_geografico.py::test_spec_is_loadable_and_declares_anti_overclaim
    R1345-MODULES:
      - tests/test_r1345_artigo_geografico.py::test_main_includes_every_topic_module
      - tests/test_r1345_artigo_geografico.py::test_every_module_has_substantive_content
    R1345-DATA:
      - tests/test_r1345_artigo_geografico.py::test_article_numbers_match_r1342_evidence
      - tests/test_r1345_artigo_geografico.py::test_annual_table_reproduces_real_csv
    R1345-MAPS:
      - tests/test_r1345_artigo_geografico.py::test_map_module_references_six_real_maps
    R1345-ATTRIBUTION:
      - tests/test_r1345_artigo_geografico.py::test_attribution_is_exact_in_manuscript
    R1345-ANTIOVERCLAIM:
      - tests/test_r1345_artigo_geografico.py::test_manuscript_avoid_external_validation_language
    R1345-REFS:
      - tests/test_r1345_artigo_geografico.py::test_citations_resolve_and_reference_audit_exists
    R1345-PDF:
      - tests/test_r1345_artigo_geografico.py::test_pdf_is_compiled_and_free_of_undefined_marks
---

# SPEC-935-R1345 — Artigo geográfico modular sobre NDVI e anos secos em Crateús-CE

## Objetivo

Converter os dados geoespaciais reais já produzidos nos ciclos R1334, R1335,
R1336, R1342 e R1344 em um artigo acadêmico destinado a revista geográfica,
com **cada tópico em um módulo `.tex` independente** e todo o material
**compilado em um único arquivo PDF**. O manuscrito é observacional e
descritivo: não estabelece causalidade, não alega validação externa, nota,
Qualis, aceite editorial, precisão cartográfica certificada nem conformidade
normativa atestada.

## Contrato M0 decidido

- **Área:** geografia física, sensoriamento remoto e climatologia ambiental.
- **Nível:** artigo científico para revista geográfica. O periódico específico
  **não foi fixado** com o usuário; a formatação adota a classe `abntex2` no
  modo `article` como convenção ABNT local, **sem declarar conformidade
  certificada** com norma ou modelo editorial de revista.
- **Pergunta de pesquisa:** qual é a variação observada do NDVI anual máximo
  em Crateús–CE, no período de 2006 a 2025, nos anos classificados como secos
  pela regra empírica p20 de precipitação anual do CHIRPS e nos anos
  imediatamente seguintes?
- **Dados:** exclusivamente os artefatos locais já gerados e auditados em
  `projects/agentic-geospatial-adaptation/ndvi-crateus/`. **Nenhum novo download** é autorizado neste ciclo.
- **Prazo:** não fixado.

## Estrutura modular obrigatória

Pasta: `projects/agentic-geospatial-adaptation/ndvi-crateus/article/`

| Arquivo | Função argumentativa |
|---|---|
| `main.tex` | preâmbulo, metadados e inclusão dos módulos; único ponto de compilação |
| `modules/00_preamulo.tex` | pacotes, configuração de figuras e comandos do manuscrito |
| `modules/01_introducao.tex` | problema, lacuna observacional e pergunta de pesquisa |
| `modules/02_area_e_dados.tex` | área de estudo, janelas temporal/espaçal, MOD13Q1, CHIRPS e proveniência |
| `modules/03_metodo.tex` | p20, máscara de reliability, compósitos e métricas; limites inferenciais |
| `modules/04_resultados_ndvi.tex` | série 2006–2025, anos secos e pares seco→seguinte |
| `modules/05_resultados_chirps.tex` | precipitação anual, limiar p20 e leitura conjunta descritiva |
| `modules/06_mapas.tex` | os seis mapas R1344, legenda, CRS declarado e ressalvas cartográficas |
| `modules/07_discussao.tex` | interpretação coerente com os dados, hipóteses e alternativas não descartadas |
| `modules/08_conclusao.tex` | resposta à pergunta, limites e próximos passos |
| `modules/09_referencias.tex` | chamada à bibliografia; tabela e figuras quando aplicável |
| `references.bib` | referências com DOI verificado no Crossref em `reference_audit.json` |
| `reference_audit.json` | recibo local dos metadados Crossref e das fontes de dados |
| `build/artigo_crateus.pdf` | PDF final compilado |

`main.tex` deve incluir explicitamente os dez módulos, na ordem da tabela, com
`\input{modules/...}`. Cada módulo deve ter conteúdo substantivo (no mínimo
800 bytes e uma seção ou subtítulo LaTeX).

## Contrato de evidência

1. Todos os números do manuscrito devem ser deriváveis de
   `analysis_summary.json`, `ndvi_annual.csv`, `drought_recovery.csv`,
   `source_audit.json` e `maps/maps_manifest.json`. Valores centrais:
   - limiar p20 = `545,392853 mm` (arredondado no texto para `545,39 mm`);
   - linha de base climatológica = 1991–2020, quantil 0,2;
   - período de análise NDVI = 2006–2025; 460 datas MODIS válidas;
   - anos secos = 2010, 2012 e 2013;
   - recuperação observada em 2 pares, não observada em 1 par;
   - NDVI médio anual = 0,80903; primeiro ano = 0,7928; último = 0,8224;
   - janela espacial = 40 km × 40 km centrada em −5,1667°, −40,6667°;
   - manifesto cartográfico R1344 =
     `7388e2c3d8e11875cba22931a261640074220a60c6d0a971b114beb5e2e93f33`.
2. A tabela anual no módulo de resultados deve conter as 20 linhas de
   `ndvi_annual.csv` (2006–2025) com os valores de precipitação e NDVI
   arredondados a três casas, e a coluna de recuperação apenas para anos
   secos.
3. Os seis mapas devem ser referenciados por seus slugs reais: `2010_seco`,
   `2011_seguinte`, `2012_seco`, `2013_seco`, `2013_seguinte`,
   `2014_seguinte`. O módulo de mapas deve declarar que a métrica cartográfica
   é máximo por pixel e difere da métrica da série anual (maior valor entre
   medianas espaciais anuais).
4. A atribuição deve aparecer literalmente em pelo menos um módulo:
   `Ujaval Gandhi`, `Spatial Thoughts`, `CC BY 4.0`, `Obra derivada, sem endosso.`
5. É proibido usar, como afirmação do estudo, as expressões: `Qualis`, `nota
   10`, `aceite`, `validado externamente`, `validação externa`, `causa
   comprovada`, `comprovadamente`, `conformidade certificada`. A palavra
   `causalidade` só pode aparecer em negação explícita. `externally_validated` deve permanecer `false` no recibo do artigo.
6. Toda chave `\cite` usada nos módulos deve existir em `references.bib`, e
   cada entrada acadêmica deve ter DOI conferido em `reference_audit.json`.
   Fontes de dados sem DOI são registradas como `@misc` com URL e data de
   acesso, sem autores inventados.
7. A compilação deve usar `pdflatex → bibtex → pdflatex → pdflatex`, gerar
   `build/artigo_crateus.pdf`, e o log não pode conter `Citation ... undefined`
   nem `Reference ... undefined`. O PDF deve ter pelo menos quatro páginas.
8. Um recibo `article_manifest.json` deve registrar hashes SHA-256 dos
   módulos, do `.bib`, do PDF e dos mapas citados, além de
   `externally_validated: false`.

## Critérios de aceitação executáveis

- `R1345-SPEC`: spec carregável, contrato executável válido e anti-overclaim declarado.
- `R1345-MODULES`: dez módulos `.tex` includados pelo `main.tex` com conteúdo substantivo.
- `R1345-DATA`: números e tabela anual deriváveis de `analysis_summary.json` e `ndvi_annual.csv`.
- `R1345-MAPS`: seis mapas reais R1344 referenciados, com hashes e métricas declaradas.
- `R1345-ATTRIBUTION`: atribuição exata preservada no manuscrito.
- `R1345-ANTIOVERCLAIM`: ausência de linguagem de validação externa, nota, Qualis ou aceite.
- `R1345-REFS`: citações resolvidas e DOI confirmado em `reference_audit.json`.
- `R1345-PDF`: PDF compilado, páginas suficientes e sem citações/referências indefinidas.

## Critérios de aceitação

- Spec R1345 carregável e suíte própria com RED e GREEN pelo mesmo arquivo de
  teste e fingerprint.
- Dez módulos `.tex` presentes, includados e com conteúdo; PDF compilado sem
  referências ou citações indefinidas.
- Números e mapas rastreáveis até os artefatos R1342/R1344, sem novos
  downloads e sem uso de credenciais.
- Perfil gerenciado via `ecosystem_agent_profile` validado, registrado e
  ativado **antes** de qualquer subagente; registro não é inferência.
- `git diff --check` limpo e pares históricos revalidados no estado final.

## Fora de escopo

- Não há submissão a periódico, revisão por pares, nota, Qualis ou aceite.
- Não há novo download, uso de Landsat/Sentinel, credencial ou script de
  terceiros.
- Não há conclusão causal, atribuição da recuperação à chuva, uso
  navegacional dos mapas ou afirmação de conformidade formal com IBGE/INPE.
- Não há autoria de pessoa física inventada: a autoria permanece declarada
  como a definir pelo usuário, com registro de geração assistida e uso de IA.
