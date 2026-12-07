# Core Science Framework — base persistente R1430

> **Estado documental:** 03/12/2026. O retrato do checkout e os limites por
> frente estão em [ESTADO_ATUAL_CORE_R1430.md](ESTADO_ATUAL_CORE_R1430.md).

## Escopo honesto

O pacote `marceloclaro.science` é uma **base de engenharia local** para
pesquisa geoespacial, astronômica e planetária. Na versão 0.2.0, `status`
continua declarando o piso estático `engineering_alpha`; `assess` recomputa a
evidência e pode atingir `engineering_beta` quando os 28 controles do protocolo
R1436 passam. Não é produção pronta, validação científica externa, certificação
PDS4 ou revisão por pares. `production_ready=false`,
`scientific_validation=false` e `external_validation=false` permanecem no status
e nos relatórios locais. O protocolo, os resultados e as emendas pós-hoc estão
em [SCIENCE_VALIDATION.md](SCIENCE_VALIDATION.md).

## Instalação e ambiente

O pacote usa dependências científicas opcionais. As versões usadas nesta
rodada estão em `requirements-science-framework.txt`; o arquivo documenta o
ambiente, não instala nada automaticamente. O Python do sistema não foi
alterado. Para testes no ambiente combinado já existente:

```bash
PYTHONPATH=. /tmp/opencode/domain-runtimes/science-unified/.venv/bin/python -m pytest tests/test_r1430_science_framework.py -q
```

A importação do subpacote não carrega o orquestrador. A API pública
`from marceloclaro import MarceloClaroOrchestrator` continua disponível por
importação preguiçosa, sem impor as dependências do orquestrador ao pacote
científico.

## CLI

```bash
python -m marceloclaro.science.cli status
python -m marceloclaro.science.cli verify --output /tmp/opencode/science-verification.json
python -m marceloclaro.science.cli verify --root data/science_framework --output /tmp/opencode/science-verification.json
python -m marceloclaro.science.cli geotiff data/science_framework/nasa_modis_nile_2024_08_01.tif
python -m marceloclaro.science.cli fits data/science_framework/WFPC2u5780205r_c0fx.fits
python -m marceloclaro.science.cli sbdb data/science_framework/ceres_sbdb_orbit_48.json
python -m marceloclaro.science.cli validate --output data/science_framework/validation/report.json
python -m marceloclaro.science.cli assess --output data/science_framework/validation/assessment.json
# Aquisição externa é separada e exige consentimento explícito:
python -m marceloclaro.science.cli acquire --execute --root /caminho/novo
```

`verify` lê apenas os arquivos locais e retorna
`local_engineering_validated` quando os três domínios passam. Ele não baixa
dados nem executa clones SBN. O resultado inclui hashes, valores e limites.
`--root` permite validar outra raiz local; `--output` grava o relatório também
em erro de integridade. `sbdb` retorna código 1 quando `within_tolerance` é
falso, e `provenance_verified=false` separa hash calculado localmente de hash
confiável.

As dependências científicas são importadas sob demanda: `status` roda em um
ambiente sem elas. Sem `astropy`/`rasterio`, `verify` conclui com
`status: failed` e saída 1 (cada domínio registra o módulo ausente) e
`geotiff`, `fits` e `sbdb` retornam `status: error` com saída 2 (observado no
`.venv` mínimo do Core em 03/12/2026). No ambiente científico combinado,
`verify` retornou `local_engineering_validated` com os três domínios aprovados.

## APIs por domínio

### Geoespacial

- `inspect_geotiff(path)`: driver, dimensões, CRS, bounds, transformação,
  tipos, alfa, tamanho e SHA-256.
- `validate_real_geotiff(path, expected)`: compara a leitura real ao manifesto.
- `masked_raster_summary(array, nodata)`: válidos, ausentes, média e extremos;
  falha quando não há pixels válidos.
- `transform_point(lon, lat, source_epsg, target_epsg)`: projeção e ida/volta,
  com erro explícito em graus.

O caso real é MODIS/Terra do Nilo. É RGB georreferenciado, não reflectância
física. O controle sintético 2×2 permanece separado e tem média 20.

### Astronômico

- `inspect_fits(path)`: HDUs, forma, tipo, telescópio, instrumento, hash e
  avisos FITS.
- `wcs_roundtrip(header)`: componente WCS celeste, cinco pixels e erro máximo
  de ida/volta com origem zero. O resultado é `inverse_roundtrip_only` e
  `independent_reference=false`; `CRPIX` fora do recorte é sinalizado como
  metadado herdado possível, não enquadramento validado.

A amostra HST/WFPC2 é aparada e contém avisos de legado. O teste não afirma
fotometria, astrometria de precisão ou qualidade científica.

### Planetário

- `KeplerianOrbit(a_au, e)`: período, periélio, afélio e movimento médio.
- `validate_sbdb_consistency(record)`: compara campos JPL/SBDB de Ceres ao
  modelo de dois corpos, com tolerâncias explícitas para arredondamento.

Não é ajuste orbital, efeméride, integração de perturbações ou solução SPICE.
As tolerâncias usadas para Ceres são específicas desse artefato arredondado;
para outros objetos, derive tolerâncias da precisão publicada, σ ou covariância.

## Procedência e integridade

`data/science_framework/manifest.json` declara fonte, data, papel, hash,
tamanho, crédito, termos e limites de cada artefato. A exceção delimitada de
`.gitignore` (ancorada em `/data/`) permite versionar somente essa pasta de
referências, sem liberar outros diretórios `data/`, inclusive aninhados. O
`.gitattributes` marca os arquivos como sem conversão de fim de linha e
FITS/GeoTIFF como binários, para que o SHA-256 do manifesto valha em qualquer
checkout (por exemplo, com `core.autocrlf=true`). `PROVENANCE.md` contém as
URLs e a explicação documental. `verify_artifact` falha fechado para hash ou tamanho divergente;
`safe_artifact_path` rejeita escape da raiz e componentes symlink. O manifesto
exige os três domínios, rejeita chaves duplicadas e `NaN`/`Infinity`, e os
validadores exigem campos esperados obrigatórios e conhecidos. Nenhuma dessas
verificações certifica ciência ou licença.

## O que ainda falta para maturidade científica

1. Dados geoespaciais físicos e mascarados com incerteza, não apenas RGB.
2. Propagação de incerteza por estrela, paralaxe/covariância e fotometria; a
   R1436 já compara centroides 2MASS ao Gaia DR3 e o TAN ao astropy, mas não é
   uma solução astrométrica de precisão.
3. SPICE, covariância orbital e integração N-corpos; a R1436 já compara o modelo
   de dois corpos ao Horizons e mede seu envelope de validade.
4. PDS4: labels, schemas/Schematron, coleções, validação de produto e revisão.
5. Replicação independente da R1436, inclusive da emenda pós-hoc de S/N, e
   revisão externa independente do trabalho científico.
6. Persistência de ambientes/containers e reprodução em outra máquina.

A conclusão correta é **engenharia local validada**, não “framework científico
certificado”. O gate `criteria_only` do Core comprova a execução dos testes
vinculados; não é validação externa nem histórico TDD selado.

## Evidência desta rodada

- `tests/test_r1430_science_framework.py`: **7/7** critérios.
- Regressão conjunta R1430 + R1334 + R1335: **22/22** testes.
- `SpecVerifier`: **7/7**, `criteria_only`, `external_validation=false`,
  `red_history_valid=false`.
- `ruff`: limpo para o pacote e para `marceloclaro/__init__.py`.
- Revisão de código independente encontrou três falhas fail-open (domínio
  incompleto, `expected` vazio e limiar WCS `NaN`); `red-review-blockers.log`
  reproduziu esses casos, que foram corrigidos e cobertos por testes de
  domínio ausente/duplicado, `expected` vazio, chave desconhecida, `NaN`,
  symlink, JSON duplicado, falha agregada e `nodata=NaN`.
- Relatório gerado pela CLI: `data/science_framework/verification-report.json`.
- R1436: `validate` recomputa 28/28 verificações contra Horizons/SBDB, Gaia
  DR3/2MASS e PROJ/Geod; `assess` atinge `engineering_beta`, sem registro de
  certificação ou replicação externa. Detalhes, fingerprint e limites:
  [SCIENCE_VALIDATION.md](SCIENCE_VALIDATION.md).
