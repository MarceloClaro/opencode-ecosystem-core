---
spec_id: SPEC-935-R1318
title: Exportação local do rascunho de artigo v16 para PDF e DOCX
component: producao_cientifica/auditoria/artigo_v16/exports/
status: completed_locally
round_id: R1318
---

# SPEC-935-R1318 — Exportação do artigo v16

## Objetivo

Gerar, sem reescrever o conteúdo, uma versão PDF e uma versão editável DOCX do
manuscrito `producao_cientifica/auditoria/artigo_v16/MANUSCRITO_rascunho.md`.
O termo “doc” do pedido será atendido como `.docx`, formato atual editável do
Microsoft Word/LibreOffice. O resultado permanece um rascunho provisório,
explicitamente não pronto para submissão.

## Contrato de conteúdo

- Usar o manuscrito fonte acima; não incorporar os memorandos internos M0–M8,
  spec, relatórios de auditoria ou dados individuais.
- Preservar título, metadados e pendências `[A CONFIRMAR]`, resumo/abstract,
  palavras-chave, seções, fórmulas, tabelas, citações, referências e declarações
  editoriais. Não corrigir silenciosamente ou acrescentar achados, autores,
  afiliações, aprovações éticas ou citações.
- Manter visível o status “não pronto para submissão”; o layout é ABNT provisório
  e não representa adequação a periódico específico.
- DOCX deve ser documento Office Open XML válido e permitir extração de texto;
  PDF deve compilar localmente e permitir extração de texto pesquisável.
- Gerar artefatos em `producao_cientifica/auditoria/artigo_v16/exports/`, com
  os nomes `artigo_v16_rascunho.pdf`, `artigo_v16_rascunho.docx`,
  `artigo_v16_rascunho.tex` e `MANIFESTO_EXPORTACAO.json`, além do script
  `build_exports.py` que torna a conversão reproduzível. Não sobrescrever o
  manuscrito-fonte.

## Privacidade e execução

- Conversão local somente. Não chamar executores externos, não instalar pacotes
  ou fontes, não acessar internet e não ler o workbook/dataset nem imagens.
- Usar recursos já instalados (TeX local e python-docx, se disponíveis).
- Registrar hash SHA-256 do manuscrito-fonte e dos artefatos gerados no manifesto
  local da exportação. O manifesto atesta identidade/integridade dos arquivos,
  não qualidade editorial nem prontidão científica.

## Critérios de aceitação

| ID | Critério |
|---|---|
| AC-1 | O conteúdo-fonte corresponde ao hash calculado antes da geração; o arquivo Markdown não é alterado. |
| AC-2 | PDF e DOCX são gerados no diretório e com nomes especificados nesta SPEC; ambos são arquivos não vazios. |
| AC-3 | PDF compila sem erro fatal, tem páginas e texto extraível; DOCX abre com `python-docx` e tem parágrafos e tabelas. |
| AC-4 | Os dois formatos preservam marcadores essenciais de todas as partes: título, estado não submetível, resumo/abstract, método, resultados, discussão, conclusão, lista de referências e declarações; valores principais, três representações, contagens 1.960/566, fórmulas e tabelas não são omitidos. |
| AC-5 | Placeholder de autoria/ética/licença e ressalvas sobre validade, superioridade estatística, participantes e generalização permanecem visíveis; não há preenchimento ou alegação nova. |
| AC-6 | QA verifica extração textual, presença de referências/DOIs/citações e validade estrutural do DOCX/PDF; resultados e limites de formatação são registrados. |
| AC-7 | O manifesto registra fonte, timestamp, hashes, ferramentas/versões e resultados dos gates sem afirmar prontidão para submissão. |
| AC-8 | `git diff --check` e testes focais passam; artefatos de saída são mantidos distintos dos memorandos e do manuscrito Markdown. |

## Plano RED → GREEN → REFACTOR

1. Criar testes focais que falham antes da existência dos artefatos e fixam os
   invariantes textuais/estruturais da exportação.
2. Implementar conversão local Markdown → LaTeX/abnTeX2 → PDF e DOCX, sem
   dependências novas; executar compilação completa e validar ambos os formatos.
3. Refatorar somente se os testes permanecerem verdes; executar diff e conferir
   os hashes e o manifesto final.

## Fora de escopo

Não é revisão científica, aprovação ética, normalização final por periódico,
revisão do conteúdo, criação de referências, transformação em versão submetível,
PDF/A, impressão, assinatura ou publicação/distribuição.

## Registro de execução local

- RED: `tests/test_r1318_article_export.py` falhou 4/4 antes da geração por
  ausência dos artefatos especificados.
- GREEN: geração local com abnTeX2/LaTeX e `python-docx`; teste focal final
  aprovado 4/4. `latexmk-mcp` confirmou compilação sem erro fatal e 11 páginas.
- Limites: o status continua `draft_not_submission_ready`; warnings não fatais
  do abnTeX2/babel e avisos de underfull boxes permanecem registrados no
  manifesto/relatório. Não se declara revisão visual nem prontidão editorial.
