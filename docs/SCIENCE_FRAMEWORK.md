# Core Science Framework — base persistente R1430

> **Estado documental:** 03/12/2026, base `16a046ca`. O retrato do checkout e
> os limites por frente estão em
> [ESTADO_ATUAL_CORE_R1430.md](ESTADO_ATUAL_CORE_R1430.md).

## Escopo honesto

O pacote `marceloclaro.science` é uma **base de engenharia local** para
pesquisa geoespacial, astronômica e planetária. A versão 0.1.0 é
`engineering_alpha`: oferece APIs pequenas, procedência, testes e uma CLI. Não
é produção pronta, validação científica, certificação PDS4 ou revisão externa.
`production_ready=false`, `scientific_validation=false` e
`external_validation=false` são invariantes do status e do relatório.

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
python -m marceloclaro.science.cli geotiff data/science_framework/nasa_modis_nile_2024_08_01.tif
python -m marceloclaro.science.cli fits data/science_framework/WFPC2u5780205r_c0fx.fits
python -m marceloclaro.science.cli sbdb data/science_framework/ceres_sbdb_orbit_48.json
```

`verify` lê apenas os arquivos locais e retorna
`local_engineering_validated` quando os três domínios passam. Ele não baixa
dados nem executa clones SBN. O resultado inclui hashes, valores e limites.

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
  de ida/volta com origem zero.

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
tamanho, crédito, termos e limites de cada artefato. `PROVENANCE.md` contém as
URLs e a explicação documental. `verify_artifact` falha fechado para hash ou
tamanho divergente; `safe_artifact_path` rejeita escape da raiz e symlink.
Nenhuma dessas verificações certifica ciência ou licença.

## O que ainda falta para maturidade científica

1. Dados geoespaciais físicos e mascarados com incerteza, não apenas RGB.
2. Propagação de incerteza, fotometria/astrometria e referências WCS externas.
3. SPICE, efemérides JPL, covariância orbital e comparação com integradores.
4. PDS4: labels, schemas/Schematron, coleções, validação de produto e revisão.
5. Benchmarks independentes, testes de regressão científica e revisão externa.
6. Persistência de ambientes/containers e reprodução em outra máquina.

A conclusão correta é **engenharia local validada**, não “framework científico
certificado”. O gate `criteria_only` do Core comprova a execução dos testes
vinculados; não é validação externa nem histórico TDD selado.
