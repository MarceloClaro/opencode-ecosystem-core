---
spec_id: SPEC-935-R1412
title: Figuras verificáveis para o PDF sintético dos três domínios
component: domain-runtimes/three-domain-pilot (sandbox local)
status: draft
depends_on:
  - SPEC-935-R1408
---

# SPEC-935-R1412 — figuras do piloto de três domínios

## Pedido, desenho e limites
Revisar o PDF local de `SPEC-935-R1408` para responder à ressalva do leitor: faltam **imagens**. Produzir três figuras PNG determinísticas incorporadas ao PDF, uma por domínio, sem imagens de satélite/astronomia reais e sem executar os clones SBN. O PDF anterior deve ser preservado como `main-sem-figuras.pdf` (hash documentado). Recompilar `main.pdf` no mesmo endereço WSL anteriormente fornecido, para que a versão atual contenha figuras. Manter bibliografia e notas de que fontes 1.25.0 não identificam excertos 1.26.0.

## Hipótese operacional e critérios de aceitação locais
1. Testes escritos antes da implementação: registro RED por gerador de imagens inexistente ou campo FITS ausente; GREEN após código mínimo e reexecução dos testes de uso anteriores. Sem instalações novas nem alterações no Python do SO.
2. `results.json` passa a conter a matriz FITS 3×3 efetivamente lida do objeto em memória; teste confere células 0 a 8, soma 36 e a origem 0 do WCS. Manter flags de dados sintéticos e `model_only`.
3. Gerador somente com biblioteca padrão do Python lê `results.json`, verifica coerência com raster/nodata/média, FITS/soma e órbita/periélio/afélio, e cria **três PNGs válidos** em `figuras/`: (a) grade raster 2×2, cinza marcado para nodata e quadrado selecionado; (b) grade FITS 3×3 em luminância com centro destacado; (c) trajetória elíptica plana do modelo $a=1$ au, $e=0,1$ com Sol no foco e marcas distintas para periélio e afélio. Não extrair imagem da internet, não simular medição astronômica, não usar plataforma externa. Cores acompanhadas de rótulo/forma e legenda/descrição textual; nenhuma alegação de mapa/efeméride reais.
4. LaTeX inclui os três PNGs como imagens reais com `\includegraphics`, com rótulo/título, descrição do que se vê, fonte local (`results.json` e código gerador), método/denominador/unidades e limite de inferência. Não retirar aviso de uso de IA nem alterar os resultados numéricos sem cotejo com o JSON.
5. PDF recompilado localmente com `latexmk -pdf -bibtex -interaction=nonstopmode -halt-on-error -file-line-error -no-shell-escape main.tex`, sem citações indefinidas e sem overfull/underfull relevantes. QA direta por `pypdf` confirma pelo menos 3 imagens embutidas, 3 legendas, texto/números/citações, páginas A4, hash do PDF. Se não houver renderizador visual local, registrar expressamente esse limite e não declarar revisão visual humana.
6. Manifesto SHA-256 atualizado para código, testes, JSON, TeX, Bib, PDF, 3 PNGs e demais evidências; `sha256sum --check SHA256SUMS` aprovado. Evidências e comandos de reprodução em `QA-R1412.md` e `README.md`. Preservar informação histórica R1408 sem tratá-la como manifesto válido da versão revisada.

## Gate
Este é um **ensaio técnico sintético**; não é produto PDS4, PDF/A, publicação científica, imagem observacional nem prova de validade científica. Como os critérios desta spec são narrativos em sandbox temporário, GREEN e inspeção de PDF não equivalem automaticamente a `SpecVerifier` com histórico TDD selado; relatar o resultado do gate separadamente.

## Fechamento local — 1 dez. 2026
- RED preservado em `red-figures.log`: `ModuleNotFoundError: No module named 'make_figures'` e `KeyError: 'fits_values'`. Após implementação, `green-figures.log` registra **7/7** testes (4 de uso + 3 de figura); `red.log`/`green-final.log` continuam como histórico do piloto inicial.
- Três PNGs determinísticos foram gerados exclusivamente de `results.json` com biblioteca padrão: raster 600×600, FITS 600×600 e órbita 900×680. O PDF de **6 páginas A4** contém três XObjects de imagem; os pixels RGB decodificados de `/Im1`, `/Im2` e `/Im3` coincidem exatamente com os três PNGs de origem. Hash do PDF: `32b896d0938b7a6169ba5c56ad13d58da55dde0e7df7eee42d6bae6d23823461`.
- `main.log` final não contém overfull/underfull, referência indefinida ou erro de compilação; restam avisos não bloqueantes de `babel`, `memoir` e `epstopdf`. As imagens foram inspecionadas diretamente; o layout completo das páginas não foi renderizado por falta de `pdftoppm`/Ghostscript. A revisão visual humana do PDF completo permanece pendente.
- `main-sem-figuras.pdf` preserva a versão anterior (4 páginas, SHA-256 `6c4e943145e7bfb6a9edb1432c76d9872134c57488a643cb4a70845610146f3d`). O manifesto `SHA256SUMS` cobre **26** arquivos, incluindo código, testes, JSON, TeX, BibTeX, os dois PDFs, três PNGs e logs; `sha256sum --check SHA256SUMS` retornou 26/26 `OK`. SHA-256 do manifesto: `79403262d4c42336e9ab5e1ec72e34eb9902832fee21c55956d62972a1d0757d`.
- **Revisão posterior:** a versão atual de 8 páginas acrescenta duas cenas reais MODIS/Terra (Nilo e Flórida) como contexto e é regida pela `SPEC-935-R1417`; esta seção permanece histórica para a versão de 6 páginas com apenas figuras sintéticas.
- `SpecVerifier.verify('SPEC-935-R1412', ..., require_red_history=False)` retornou `verified=false`, `0/0`, `criteria_only`, `red_history_valid=false`. O aceite desta rodada é **operacional local**: RED/GREEN 7/7, figuras determinísticas, PDF de 6 páginas e QA de pixels/texto/hashes. Não é gate TDD selado, validação científica, licença de terceiros, PDF/A ou submissão PDS.

