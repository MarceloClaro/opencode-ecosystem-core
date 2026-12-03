---
spec_id: SPEC-935-R1408
title: Pesquisa metodológica local e PDF de teste de uso dos três domínios
component: domain-runtimes/three-domain-pilot (sandbox local)
status: draft
---

# SPEC-935-R1408 — teste de uso e relatório científico sintético em PDF

## Pergunta, desenho e dados
Pergunta: três fluxos locais mínimos (geodados raster/vetor, FITS/WCS e órbita kepleriana) podem ser executados de modo isolado e produzir valores consistentes com referências **analíticas** previamente especificadas? Desenho: estudo metodológico de demonstração N=3 fluxos, cada um com entradas sintéticas explícitas e sem inferência sobre cenas, observações ou asteroides reais. Saídas: script reexecutável, teste local, resultados JSON, manuscrito LaTeX e PDF em `/tmp/opencode/domain-runtimes/three-domain-pilot/`.

## Critérios de aceitação local
1. Escrever teste antes do script e registrar RED; implementar script mínimo e observar GREEN, sem instalar dependências novas nem alterar Python do SO.
2. Fluxo terrestre: raster em memória com máscara `nodata`, ponto geográfico no pixel conhecido, CRS e ida/volta EPSG:4326↔3857; valores de referência e tolerâncias explícitos.
3. Fluxo astronômico: FITS e WCS TAN em memória com origem de pixel 0 explicitada, preservação dos valores e erro máximo do roundtrip pixel→céu→pixel calculado.
4. Fluxo planetário: somente `orbit.py` local independente, elementos inventados no teste, período com GM solar IAU 2015, raio em periélio/afélio, invariantes energia/momento e `model_only=True`; não aceitar o cálculo como efeméride.
5. Execução offline em nível Python com `socket`/`urllib` bloqueados durante os três fluxos, `PROJ_NETWORK=OFF` e download IERS desabilitado; não executar clones, baixar produtos PDS, usar AWS ou publicar.
6. O texto diferencia métricas efetivamente computadas, valores de referência analíticos e limitações. DOI/LIDVID e licenças PDS4 não transferem permissão para código/dados SBN; não atribuir DOI de versão 1.25.0 ao excerto 1.26.0.
7. PDF compilado localmente com abnTeX2, BibTeX se citado, log sem referência indefinida, páginas e trechos conferidos por leitor de PDF, SHA-256 registrado para script, teste, JSON, TeX, Bib e PDF. Nenhuma alegação de publicação, revisão por pares ou conformidade PDS4 de produto.

## Gate e limites
O contrato e testes vivem em sandbox temporário (não no runner de evidência selada do Core). A spec é formal, mas critérios narrativos não equivalem à aprovação automática do `SpecVerifier`; relatar separadamente GREEN local, compile e eventual ausência do gate TDD selado. O relatório é pesquisa de **viabilidade técnica com dados sintéticos**, não artigo observacional original nem submissão ao PDS. Para validação científica com dados reais, é necessária nova spec com label/termos e aprovação humana.

## Fechamento local — 1 dez. 2026
- Evidências em `/tmp/opencode/domain-runtimes/three-domain-pilot/`: `red.log` (módulo ausente antes do script), `green-final.log` (**4/4**), `uv-pip-check.log` (23 pacotes), `results.json` determinístico, `build.log`, `main.log`, `main.bbl`, `QA-R1408.md` e `SHA256SUMS` (15 entradas verificadas). O PDF de **4 páginas A4** está em `main.pdf`; SHA-256 `6c4e943145e7bfb6a9edb1432c76d9872134c57488a643cb4a70845610146f3d`. O manifesto registra os hashes de script, teste, JSON, TeX, Bib e PDF, além das dependências e logs; executar `sha256sum --check SHA256SUMS` no diretório do piloto.
- `pypdf` extraiu diretamente o texto do PDF final: título, números arredondados, conclusões e os dois DOI 1.25.0 presentes; os números foram conferidos contra o JSON e o log não acusa overfull/underfull nem citações indefinidas. Avisos do template `babel`/`memoir` são de depreciação; não houve inspeção visual humana da página. A nota metodológica **não é PDF/A** nem produto PDS validado.
- O parecer independente apontou ausência inicial de hashes; a falta foi sanada com o manifesto. Ele confirmou coerência dos números/código, sem consulta externa na revisão. A afirmação de versões 1.25.0 dos DOI baseia-se em consulta DataCite anterior, não em certificado de conformidade dos excertos 1.26.0.
- `SpecVerifier.verify` retornou **`verified=false`, `0/0`, `criteria_only`, `red_history_valid=false`**: não foi realizado o gate automático/selado do Core para esta spec narrativa. O fechamento aqui é **somente operacional local** (RED→GREEN 4/4 + PDF compilado + QA textual/hashes), sem promover grau de confiança, aceite científico, licença de terceiros, execução de clones SBN ou submissão PDS.
- **Revisão posterior:** a versão atual do PDF, com três figuras sintéticas, está em `main.pdf` e é regida pela `SPEC-935-R1412`; `main-sem-figuras.pdf` preserva o PDF de quatro páginas descrito nesta seção. Consulte `QA-R1412.md`; as afirmações desta QA permanecem históricas e não descrevem as figuras acrescentadas depois.
