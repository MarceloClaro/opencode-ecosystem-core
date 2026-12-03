---
spec_id: SPEC-935-R1430
title: Base persistente do framework científico planetário, geoespacial e astronômico
component: marceloclaro.science; data.science_framework; docs.SCIENCE_FRAMEWORK
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1335
  - SPEC-935-R1408
  - SPEC-935-R1412
  - SPEC-935-R1417
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1430-C1:
      - tests/test_r1430_science_framework.py::test_c1_provenance_integrity_fail_closed
    R1430-C2:
      - tests/test_r1430_science_framework.py::test_c2_geospatial_real_and_synthetic
    R1430-C3:
      - tests/test_r1430_science_framework.py::test_c3_astronomy_real_fits_wcs
    R1430-C4:
      - tests/test_r1430_science_framework.py::test_c4_planetary_real_reference_limits
    R1430-C5:
      - tests/test_r1430_science_framework.py::test_c5_cli_persistent_report
    R1430-C6:
      - tests/test_r1430_science_framework.py::test_c6_validation_and_offline
    R1430-C7:
      - tests/test_r1430_science_framework.py::test_c7_documentation_and_honest_maturity
---

# SPEC-935-R1430 — base persistente do framework científico

## Objetivo e resposta ao déficit de maturidade
Converter os pilotos temporários R1408/R1412/R1417 em um pacote persistente e reutilizável do Core para pesquisa planetária, geoespacial e astronômica. O objetivo desta etapa é **maturidade de engenharia local**: API versionada, validação de entradas, procedência, artefatos reais de referência, testes offline e CLI reproduzível. Não se declara maturidade científica completa, precisão observacional, certificação PDS4, produção científica ou validação externa.

## Escopo e artefatos
1. Novo pacote `marceloclaro/science/` com módulos `provenance`, `geospatial`, `astronomy`, `planetary`, `datasets` e `cli`, versão inicial `0.1.0`. A importação do subpacote não deve carregar o orquestrador nem suas dependências opcionais: `marceloclaro/__init__.py` usa `__getattr__` preguiçoso para `MarceloClaroOrchestrator`, preservando `from marceloclaro import MarceloClaroOrchestrator`.
2. Dados locais persistentes em `data/science_framework/`:
   - MODIS/Terra Nilo 2024-08-01, GeoTIFF 900×600 EPSG:4326, para verificação geoespacial real (imagem verdadeira, não reflectância física);
   - amostra HST/WFPC2 `WFPC2u5780205r_c0fx.fits`, cubo aparado 4×200×200, para leitura FITS/WCS real;
   - resposta JPL/SBDB de `1 Ceres`, `orbit_id=48`, para consistência de elementos orbitais arredondados e período de dois corpos.
3. `manifest.json` com caminho, fonte, data de recuperação, papel analítico, SHA-256, tamanho, crédito, termos e limites; `PROVENANCE.md` com a cadeia documental.
4. CLI `python -m marceloclaro.science.cli status|verify|geotiff|fits|sbdb`, sem rede por padrão. `verify` retorna `local_engineering_validated` somente se todos os controles locais passarem e sempre mantém `external_validation=false` e `scientific_validation=false`.
5. `requirements-science-framework.txt` fixa as versões do ambiente científico utilizado; `docs/SCIENCE_FRAMEWORK.md` documenta instalação, API, exemplos, limites e plano de maturidade.

## Critérios de aceitação executáveis
- `R1430-C1`: procedência verificável e fail-closed: manifesto contém os três artefatos reais; hash/tamanho/caminho são conferidos; divergência, caminho fora da raiz ou campo obrigatório ausente falham. Nenhum dado é baixado durante a verificação.
- `R1430-C2`: geoespacial oferece inspeção de GeoTIFF, resumo raster com `nodata` e transformação de ponto com ida/volta. O GeoTIFF real do Nilo tem 900×600, quatro bandas, EPSG:4326 e bounds esperados; o controle sintético continua média 20, três válidos, um ausente e erro CRS < 1e-8 grau.
- `R1430-C3`: astronômico abre a amostra HST/WFPC2 real, preserva forma (4,200,200), telescópio/instrumento e hash, identifica WCS celeste e executa ida/volta pixel→céu→pixel com erro < 1e-6 pixel na componente celestial. Avisos FITS legados são registrados, não escondidos.
- `R1430-C4`: planetário extrai `a,e,q,ad,per,n` de Ceres, calcula período/periélio/afélio/movimento médio em modelo de dois corpos e compara aos campos SBDB arredondados. Tolerâncias explícitas: 0,5% para período e movimento médio, 0,002 au para q/ad; resultado marca aproximação, não órbita ajustada nem efeméride.
- `R1430-C5`: `status` informa `engineering_alpha`, `production_ready=false`, `scientific_validation=false`; `verify` lê os três artefatos, produz relatório JSON persistente e retorna zero apenas se todos os domínios passarem; subcomandos individuais retornam JSON válido.
- `R1430-C6`: entradas inválidas (a≤0, e fora de [0,1), nodata total, longitude inválida, arquivo ausente, hash divergente) falham; `verify` funciona com `socket`/`urllib` bloqueados no Python e não executa código SBN.
- `R1430-C7`: documentação declara escopo real, comandos, dependências, créditos, limitações e próximos gates; nenhum texto afirma validação científica externa, Qualis, certificação PDS4 ou produção pronta. O contrato geoespacial R1335 existente permanece importável e funcional.

## Evidência e limites
RED deve ocorrer antes da implementação do pacote. GREEN será executado com o ambiente científico combinado e `PYTHONPATH` do repositório. O runner do Core deve executar os sete nodeids vinculados e o `SpecVerifier` deve receber `TrustedTestEvidence`; escopo `criteria_only` não será chamado de validação externa nem de histórico TDD selado. As cenas MODIS e a amostra FITS são produtos de visualização/amostra; o caso Ceres verifica apenas consistência de campos arredondados e modelo kepleriano simples. Não se executa SBN, não se usa AWS e não se publica.

## Critério de parada desta rodada
Concluir a linha de base quando os sete testes passarem, a CLI gerar o relatório, os hashes forem verificados e a documentação estiver presente. A maturidade científica subsequente exige novas specs: dados científicos físicos (não apenas RGB), efemérides/SPICE, benchmarks independentes, incerteza, validação por especialistas e revisão externa.

## Evidência observada (3 dez. 2026)
- **RED inicial de ambiente:** `/tmp/opencode/r1430-science-framework/red.log` mostrou `jsonschema` ausente porque `marceloclaro/__init__.py` importava o orquestrador. Após importação preguiçosa, `/tmp/opencode/r1430-science-framework/red-corrected.log` mostrou o RED correto: `ModuleNotFoundError: No module named 'marceloclaro.science'`. A API `from marceloclaro import MarceloClaroOrchestrator` foi fumada com sucesso no venv do Core.
- **GREEN:** `/tmp/opencode/r1430-science-framework/green-attempt1.log` e, após revisão, `green-after-lint2.log` registram **7/7 testes** no ambiente científico combinado. `ruff-final3.log` registra lint limpo.
- **Gate do Core:** `TDDRunner` executou os sete nodeids e `SpecVerifier` retornou `verified=true`, `passed_count=7`, `total_count=7`, `verification_scope=criteria_only`, `external_validation=false`, `red_history_valid=false`. Recibo pós-revisão: `/tmp/opencode/r1430-science-framework/spec-verifier-final.json`, SHA-256 `01d39caae5ba67e2e922a312a745ade364ccb929318e2f4dd6e2c0658252b7e9`.
- **Relatório persistente:** `data/science_framework/verification-report.json`, SHA-256 `2ed131d5cdd49893078d0c2024bb217fc80ae2addf2ecba1e4825695b754c1ab`, com os três domínios aprovados localmente e os mesmos campos de limite.
- **Regressão geoespacial:** `tests/test_r1334_agentic_geospatial_adaptation.py` e `tests/test_r1335_geospatial_processing_specialist.py`, combinadas com os sete testes R1430 em `regression-final.log`, totalizam **22/22** testes aprovados. Uma execução anterior sem `jsonschema` falhou por ambiente e foi refeita com os `site-packages` Python 3.12 combinados, sem instalação; as dependências do runner foram adicionadas ao lock documental.
- **Revisão matemática independente:** confirmou fórmulas e tolerâncias de Ceres; apontou divisão por zero se `per`/`n` forem zero. O teste `red-ceres-zero.log` reproduziu `ZeroDivisionError`; a extração agora exige `per>0` e `n>0`, e `green-after-review.log` passou. A tolerância está documentada como específica do artefato, não genérica.
- **Revisão de código independente:** encontrou três falhas fail-open (domínio ausente/duplicado, `expected` vazio e limiar WCS `NaN`), além de ressalvas de symlink, BBOX, alfa, `nodata`, mutabilidade e código de saída. `red-review-blockers.log` reproduziu quatro falhas; após correções, `green-review-extra.log` registra 7/7, `regression-review-blockers.log` registra 22/22 e `ruff-review-blockers2.log` está limpo. O manifesto agora exige os três domínios e campos conhecidos, rejeita chaves duplicadas e `NaN`/`Infinity`; a CLI SBDB retorna 1 fora da tolerância e o relatório agregado marca falha quando qualquer domínio falha.
- **Fechamento residual:** `red-review-residual.log` reproduziu limiar booleano, proveniência SBDB não declarada e ausência de `--root`; `green-review-residual.log` voltou a 7/7 e `ruff-review-final.log` está limpo. `verify --root` permite validar uma raiz alternativa e `--output` grava também o erro de integridade; `computed_sha256` e `provenance_verified=false` distinguem estabilidade local de hash confiável. `bbox_order`/`bounds_order` documentam a ordem lat/lon da API e left/bottom/right/top do GeoTIFF.
- **Persistência:** a exceção delimitada em `.gitignore` permite versionar somente `data/science_framework/`, mantendo os demais diretórios `data/` ignorados. Os três artefatos, o manifesto, `PROVENANCE.md` e o relatório de verificação ficam fora de `/tmp` e podem ser rastreados.
- **Escopo final:** a aprovação é de engenharia local. Não houve validação científica externa, efeméride independente, benchmark de precisão, análise física de reflectância, fotometria/astrometria, PDS4 ou revisão por pares. O ciclo evolutivo registrado é **R1434**.

