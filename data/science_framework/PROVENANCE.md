# Procedência dos dados de referência — SPEC-935-R1430

Estes arquivos sustentam testes **locais de engenharia**. Hash e tamanho provam
somente a integridade dos bytes locais; não comprovam qualidade científica,
licença genérica ou validação por NASA/JPL/MAST.

## Geoespacial — NASA MODIS/Terra, Delta do Nilo

- Arquivo: `nasa_modis_nile_2024_08_01.tif`.
- Fonte: NASA EOSDIS Worldview/GIBS, camada
  `MODIS_Terra_CorrectedReflectance_TrueColor`, 1 ago. 2024.
- URL exata: <https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&CRS=EPSG:4326&TIME=2024-08-01&BBOX=30,30,32,33&WIDTH=900&HEIGHT=600&FORMAT=image/tiff>
- Recuperação: 1 dez. 2026; SHA-256:
  `3a93373b1d2e8df8625dc778fc330dcc3bddd28d75ea7ca4d72954bbe20f6235`;
  2.162.054 bytes.
- Recorte: 30–33°E, 30–32°N; GeoTIFF 900×600, EPSG:4326, quatro bandas e
  alfa opaco. A API usa `BBOX=minLat,minLon,maxLat,maxLon`; o GeoTIFF usa
  `bounds=[left,bottom,right,top]`. Por isso `BBOX=30,30,32,33` produz
  `bounds=[30,30,33,32]`, sem divergência geográfica. É uma visualização RGB
  georreferenciada, não reflectância física.
- Termos: uso informacional com crédito à NASA, conforme
  [NASA Media Usage Guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/).
  A página consultada afirma que as imagens **não são domínio público**; a NASA
  não endossa este trabalho. Não foi feita análise jurídica adicional.

## Astronômico — HST/WFPC2, amostra FITS

- Arquivo: `WFPC2u5780205r_c0fx.fits`.
- Fonte: [NASA FITS samples](https://fits.gsfc.nasa.gov/samples/), arquivo
  [WFPC2u5780205r_c0fx.fits](https://fits.gsfc.nasa.gov/samples/WFPC2u5780205r_c0fx.fits).
- A página identifica HST/WFPC2, cubo aparado de 4×200×200 pixels e tabela de
  parâmetros WCS; muitas amostras foram obtidas do MAST.
- Recuperação: 3 dez. 2026; SHA-256:
  `da7c0f1b6643850856cba100e9b3e8db76b80e91583eb088635c416a2b4161b3`;
  699.840 bytes.
- Uso técnico/educacional da amostra pública NASA, com crédito NASA/MAST. Não
  se reivindica licença além da disponibilização oficial; a NASA/MAST não
  endossa este trabalho. Avisos FITS legados são registrados no relatório.

## Planetário — JPL/SBDB, 1 Ceres

- Arquivo: `ceres_sbdb_orbit_48.json`.
- Fonte: [NASA/JPL Small-Body Database API](https://ssd-api.jpl.nasa.gov/sbdb.api?sstr=1%20Ceres),
  assinatura `NASA/JPL Small-Body Database (SBDB) API`, versão 1.3.
- Recuperação: 3 dez. 2026; SHA-256:
  `cbe987a9540138f2972125b64e75a42bfb8b56a92ee2a5ba8afffd19fe240332`;
  1.995 bytes.
- Objeto `1 Ceres (A801 AA)`, `orbit_id=48`, época JD 2461200.5. A verificação
  usa `a=2,77 au`, `e=0,0797`, `q=2,55 au`, `ad=2,99 au`, `per=1680 d` e
  `n=0,214°/d`, campos arredondados da resposta. As tolerâncias usadas são
  específicas deste artefato; outros objetos exigem tolerâncias derivadas da
  precisão publicada, σ ou covariância.
- Uso informacional com crédito NASA/JPL; não se reivindica licença além da
  disponibilização oficial nem endosso. O cálculo é dois corpos, não efeméride.

## Regras de uso

1. A verificação nunca baixa estes arquivos; ela lê os bytes locais.
2. Divergência de hash/tamanho/caminho é erro, não uma advertência ignorável.
3. O resultado é `local_engineering_validated`, com `external_validation=false`
   e `scientific_validation=false`.
4. Nenhum clone SBN, dump de survey ou produto PDS real é executado.
