---
spec_id: SPEC-935-R1417
title: Imagens reais de satélite no relatório sintético dos três domínios
component: domain-runtimes/three-domain-pilot (sandbox local)
status: draft
depends_on:
  - SPEC-935-R1408
  - SPEC-935-R1412
---

# SPEC-935-R1417 — imagens reais de satélite como contexto

## Pedido e delimitação
O leitor rejeitou os esquemas sintéticos como única ilustração e exigiu **imagens de satélite**. Acrescentar duas cenas reais MODIS/Terra, obtidas da API pública NASA Worldview Snapshots, em painéis A/B no PDF, com fonte, data, camada, recorte, CRS, crédito e termos de uso. As cenas são **contexto visual**; não substituem nem alimentam a tabela sintética de `SPEC-935-R1408`/`R1412`. Nenhum clone SBN, produto PDS, survey ou serviço AWS será executado.

## Critérios de aceitação locais
1. Escrever teste antes do código e dos ativos finais; registrar RED por módulo/ativo ausente; implementar mínimo e observar GREEN. Não instalar pacotes nem alterar o Python do SO.
2. Obter duas cenas da camada `MODIS_Terra_CorrectedReflectance_TrueColor`, data `2024-08-01`, 900×600: Delta do Nilo (`BBOX=30,30,32,33`) e Flórida (`BBOX=25,-81,27,-80`). Salvar GeoTIFF e prévia PNG; verificar com Rasterio `GTiff`, `EPSG:4326`, limites esperados, 4 bandas, alfa 255 e correspondência RGB pixel a pixel entre PNG e TIFF. Registrar URLs, data de recuperação, SHA-256 e tamanho.
3. `satellite.json` deve declarar `uses_real_satellite_imagery=true`, `used_in_synthetic_test=false`, camada, data, BBOX, bounds, CRS, dimensões, hashes e crédito. A nota de termos deve dizer que o conteúdo NASA é usado para fim informacional conforme NASA Media Usage Guidelines, com crédito à NASA, sem sugerir endosso e sem chamar a imagem de domínio público.
4. O PDF deve conter os dois painéis reais com legenda conjunta, identificação A/B, fonte, data, camada, recorte, crédito e limite explícito de que são contexto, não medição do piloto. Os três controles sintéticos permanecem no PDF, rotulados como sintéticos; nenhuma figura real pode ser descrita como resultado da Tabela 1.
5. Recompilar com `latexmk -pdf -bibtex -interaction=nonstopmode -halt-on-error -file-line-error -no-shell-escape main.tex`; conferir por `pypdf` pelo menos **5 imagens embutidas** (2 reais + 3 sintéticas), legendas, páginas A4, texto e ausência de overfull/underfull/undefined. Registrar hashes do PDF, dos TIFFs e dos PNGs.
6. Atualizar `README.md`, `QA-R1417.md` e `SHA256SUMS`; verificar `sha256sum --check` e preservar os artefatos anteriores. Se não houver renderizador de página, registrar que a inspeção visual foi feita nas imagens e que a revisão humana do PDF completo continua pendente.

## Gate e limites
As imagens são **contexto real**, não uma validação observacional do piloto. Não se afirma que o raster 2×2, o WCS ou a órbita foram medidos nas cenas MODIS; a Tabela 1 continua sintética. Não há PDF/A, validação PDS4, revisão por pares, licença implícita para outros conteúdos NASA ou autorização para os clones SBN. Como os critérios são narrativos em sandbox temporário, GREEN e QA de PDF não equivalem automaticamente a `SpecVerifier` com histórico TDD selado; relatar o gate separadamente.

## Fechamento local — 2 dez. 2026
- RED em `red-satellite.log`: `ModuleNotFoundError: No module named 'check_satellite'`. O primeiro GREEN teve uma falha do próprio teste (esperava `MODIS/Terra`, mas a camada é `MODIS_Terra`); a asserção foi corrigida e repetida, sem alterar o código de produção. `green-satellite.log` registra **5/5** e `green-all-satellite.log` registra **12/12** (4 de uso + 3 de figuras + 5 de satélite).
- Cenas: Delta do Nilo e Flórida, MODIS/Terra, `2024-08-01`, GeoTIFF `EPSG:4326`, 900×600, alfa 255; PNGs de prévia com RGB idêntico ao TIFF. `satellite.json` contém URLs, data de recuperação, recortes, limites, médias, hashes e termos. Nenhuma cena foi usada no cálculo da Tabela 1.
- PDF final: **8 páginas A4**, **2.005.631 bytes**, **5 imagens** (`/Im1` Nilo 900×600, `/Im2` Flórida 900×600, `/Im3` raster 600×600, `/Im4` FITS 600×600, `/Im5` órbita 900×680), com RGB dos XObjects idêntico aos PNGs de origem. Hash do PDF: `8213a920d6375d0847456da7d53239114672eb965755bdc8982f41e6548f4e6a`.
- `main.log` final sem overfull/underfull, referência indefinida ou erro de compilação; restam avisos não bloqueantes de `babel`, `memoir` e `epstopdf`. As imagens foram inspecionadas diretamente; o layout completo das páginas não foi renderizado por falta de `pdftoppm`/Ghostscript. A revisão visual humana do PDF completo permanece pendente.
- `SHA256SUMS` cobre **38** arquivos (código, testes, os dois JSONs, TeX, BibTeX, os dois PDFs, cinco PNGs, dois TIFFs e logs); `sha256sum --check SHA256SUMS` retornou 38/38 `OK`. SHA-256 do manifesto: `d94338cf122a90471598326896777ea5183361093363e1dde78cad9a44056612`.
- Termos: NASA EOSDIS Worldview/GIBS, MODIS/Terra, uso informacional conforme NASA Media Usage Guidelines, crédito à NASA e sem endosso; a página consultada afirma que as imagens não são domínio público. Não foi feita análise jurídica de reutilização fora desse uso.
- `SpecVerifier.verify('SPEC-935-R1417', ..., require_red_history=False)` retornou `verified=false`, `0/0`, `criteria_only`, `red_history_valid=false`. O fechamento é **operacional local**; não é gate TDD selado, validação científica, PDF/A, licença de terceiros ou submissão PDS.

