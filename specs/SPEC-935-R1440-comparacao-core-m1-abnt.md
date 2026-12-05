---
spec_id: SPEC-935-R1440
title: Relatório técnico ABNT que compara o Core com as práticas do M1 e declara os limites
component: docs/comparacao-core-m1 (main.tex; references.bib; build.py; MANIFEST.json; PDF e DOCX)
status: specified
test_file: tests
depends_on:
  - SPEC-935-R1439
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1440-1:
      - tests/test_r1440_documento_comparacao.py::test_artefatos_existem_e_o_manifesto_confere_os_hashes
      - tests/test_r1440_documento_comparacao.py::test_pdf_tem_a_estrutura_abnt_e_o_sumario
    R1440-2:
      - tests/test_r1440_documento_comparacao.py::test_referencias_reais_sem_doi_inventado
    R1440-3:
      - tests/test_r1440_documento_comparacao.py::test_numeros_do_relatorio_conferem_com_o_codigo_e_o_registro
    R1440-4:
      - tests/test_r1440_documento_comparacao.py::test_declara_autoavaliacao_e_nao_afirma_validacao_externa
      - tests/test_r1440_documento_comparacao.py::test_limites_obrigatorios_estao_declarados
    R1440-5:
      - tests/test_r1440_documento_comparacao.py::test_docx_tem_margens_abnt_quadros_e_nenhum_resto_de_latex
      - tests/test_r1440_documento_comparacao.py::test_docx_traz_as_mesmas_referencias_e_secoes
    R1440-6:
      - tests/test_r1440_documento_comparacao.py::test_justificativa_do_codigo_do_m1_foi_corrigida_e_nao_reaparece
---

# SPEC-935-R1440 — Relatório ABNT: comparação Core × M1

**Pedido (05/12/2026):** transformar a comparação registrada em `docs/ADOCOES_M1_R1439.md` em
documento ABNT auditável (PDF e DOCX), com método, quadro comparativo, fontes e limites. Tudo local,
sem publicar.

## Problema

O registro da rodada R1439 é um arquivo operacional em Markdown. Não tem estrutura ABNT, não amarra
cada número à sua fonte, e repetia uma justificativa que não se sustentava: dizia que o código do M1
"não é público", quando o repositório do M1 é público (Apache-2.0) e só o código da arquitetura
reduzida descrita na auditoria é privado.

## Critérios de aceitação executáveis

- `R1440-1` — **Artefatos amarrados.** `main.tex` (abnTeX2) compila com `latexmk` e gera `main.pdf`
  com resumo, abstract, sumário, capítulos 1 a 5 e referências, em ordem, e com os dois quadros
  rotulados "Quadro" e acompanhados de "Fonte:". `MANIFEST.json` guarda o SHA-256 de `main.tex`,
  `references.bib`, `main.pdf` e do DOCX; um `main.tex` editado sem reconstrução reprova.
- `R1440-2` — **Referências reais.** O `.bib` traz exatamente os três DOIs conferidos nos registros
  (DataCite e Crossref) mais o repositório do M1, nenhum DOI inventado, nome completo do autor,
  data de acesso e sufixo a/b/c nas obras do mesmo autor e ano. Toda citação do texto tem entrada.
- `R1440-3` — **Números fiéis.** Os números derivados do código vivo (226 regras, 11 redundantes,
  7 portões, 31 fatos) e do registro R1439 (181 testes, ciclos, 12 achados, 10 corrigidos e 2
  limites, valores corrigidos do README) conferem com o relatório.
- `R1440-4` — **Nenhuma promoção de evidência.** O relatório declara autoavaliação local, ausência de
  validação externa, de revisão por pares, de aceite editorial e de classificação Qualis; não traz
  alegação indevida; e declara os limites: custódia na mesma conta, mutação sobre a árvore
  sintática, medição parcial de intervenções, integração contínua que não executou, consulta
  dirigida ao M1 e práticas do M1 não adotadas.
- `R1440-5` — **DOCX da mesma fonte.** O DOCX tem A4 com margens ABNT (3/3/2/2 cm), os dois quadros,
  as mesmas seções e referências, sumário como campo, número de página só no texto e nenhum resto de
  LaTeX.
- `R1440-6` — **Correção do R1439.** A justificativa errada sobre o código do M1 não aparece mais em
  `docs/ADOCOES_M1_R1439.md`, em `SPEC-935-R1439` nem no relatório; os dois primeiros trazem a
  redação correta (repositório público, Apache-2.0, nada copiado nem executado).

## Fora de escopo

- Submeter a periódico, emitir DOI, publicar ou enviar ao GitHub.
- Reproduzir qualquer resultado científico do M1 ou afirmar equivalência com as práticas que o Core
  não adotou.
- Revisão visual humana do PDF e do DOCX.

## Evidência e limites desta rodada

- Metadados conferidos à mão em 05/12/2026: DataCite (dois preprints), Crossref (artigo de Wurzel e
  Hsu) e API do GitHub (repositório do M1). O construtor e os testes não acessam a rede.
- Consulta ao M1 dirigida: resumo do estudo de caso, README do repositório e da auditoria, e as
  seções de métodos, limitações e conclusão do texto-fonte da auditoria. O texto integral dos dois
  preprints não foi lido.
- O PDF não foi inspecionado visualmente por uma pessoa: a diagramação foi conferida pelo log do
  LaTeX (sem *overfull*), pela extração de texto por página e pelos testes. O DOCX também não foi
  aberto no Word; o sumário dele é um campo que o Word atualiza.
- `*.pdf` está no `.gitignore` como artefato de build. O PDF é entregue de propósito, com o hash no
  manifesto, como os outros PDFs de artigos já rastreados.
- Autoavaliação local: não é validação externa, revisão por pares nem aceite editorial.
