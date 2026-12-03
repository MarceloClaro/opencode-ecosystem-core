---
spec_id: SPEC-935-R1359
title: Diagnóstico científico, benchmark editorial e revisão cartográfica do artigo de Crateús
component: projects.agentic_geospatial_adaptation.ndvi_crateus.article.r1359
status: specified
test_file: tests/test_r1359_diagnostico_gap_cartografia.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1359-SPEC:
      - tests/test_r1359_diagnostico_gap_cartografia.py::test_spec_is_loadable_and_declares_scope
    R1359-REPORT:
      - tests/test_r1359_diagnostico_gap_cartografia.py::test_diagnostic_report_is_evidence_linked_and_didactic
    R1359-SCANNERS:
      - tests/test_r1359_diagnostico_gap_cartografia.py::test_scanner_receipts_identify_inputs_and_limits
    R1359-BENCHMARK:
      - tests/test_r1359_diagnostico_gap_cartografia.py::test_benchmark_sources_have_persistent_identifiers
    R1359-GAP:
      - tests/test_r1359_diagnostico_gap_cartografia.py::test_gap_is_distinguished_from_local_contribution
    R1359-MAPS:
      - tests/test_r1359_diagnostico_gap_cartografia.py::test_new_maps_have_legends_provenance_and_hashes
    R1359-AUTHOR:
      - tests/test_r1359_diagnostico_gap_cartografia.py::test_author_metadata_matches_user_supplied_values
    R1359-PDF:
      - tests/test_r1359_diagnostico_gap_cartografia.py::test_revision_pdf_is_24_pages_and_matches_manifest
      - tests/test_r1359_diagnostico_gap_cartografia.py::test_margin_audit_matches_final_pdf
    R1359-PRESERVE:
      - tests/test_r1359_diagnostico_gap_cartografia.py::test_r1353_baseline_remains_unchanged
---

# SPEC-935-R1359 — Diagnóstico científico, benchmark editorial e cartografia

## Objetivo

Produzir uma avaliação didática, crítica e rastreável do manuscrito observacional
sobre NDVI/CHIRPS em Crateús-CE; identificar um gap de pesquisa que a evidência
permita sustentar e mitigar sem extrapolação causal; comparar o manuscrito com
artigos-modelo e diretrizes editoriais relevantes; executar scanners do Core;
gerar mapas mais legíveis com legenda e proveniência; e preparar uma revisão
aditiva do manuscrito para futura avaliação editorial.

## Restrições e decisões já autorizadas

- O usuário autorizou informar como autor **Marcelo Claro Laranjeira**, ORCID
  `0000-0001-8996-2887` e e-mail `marceloclaro@gmail.com`. O checksum do ORCID
  é válido; a indisponibilidade de consulta pública não será apresentada como
  confirmação externa da correspondência entre perfil e pessoa.
- Não inventar afiliação, contribuição CRediT, financiamento, aprovação ética,
  conflito de interesses ou declaração institucional. Campos não fornecidos
  ficam explícitos como pendentes ou são omitidos conforme a norma editorial.
- Manter o desenho observacional, sem alegação causal ou de “recuperação
  ecológica”; não fabricar dados, referências, métricas editoriais ou resultados.
- Usar exclusivamente os rasters e tabelas locais já presentes no projeto; não
  baixar novos dados geoespaciais nem substituir entradas congeladas R1342–R1353.
- Preservar a versão R1353. A revisão será construída em
  `article/r1359/`, com fontes, figuras, recibos e manifesto próprios.
- A versão candidata manterá o limite de 24 páginas. Se a melhoria cartográfica
  não couber sem reduzir legibilidade ou apagar ressalvas, registrar bloqueio em
  vez de forçar paginação.
- A meta de 10/10 é alvo de melhoria, não nota prometida. Qualquer escore interno
  deve ter rubrica, evidência por critério, incerteza e limite; scanners são
  heurísticos e não substituem revisão por pares.

## Critérios de aceitação

1. **R1359-REPORT**: `article/r1359/editorial_diagnostic_r1359.md` apresenta
   diagnóstico didático, rubrica explícita, achados com localizadores no
   manuscrito, prioridade, ação corretiva e critério de verificação; distingue
   falhas bloqueadoras, melhorias e decisões autorais.
2. **R1359-SCANNERS**: recibos em `article/r1359/scanner_receipts_r1359.json`
   identificam ferramenta/versão quando disponível, arquivo e hash de entrada,
   saída observada e limitações; resultado ausente ou bloqueado é registrado,
   nunca simulado. O corpus medido é a versão R1359; resultados históricos
   R1353 permanecem diferenciados. Monetização SROI sem premissas locais não
   será tratada como evidência.
3. **R1359-BENCHMARK**: `article/r1359/benchmark_sources_r1359.json` e o
   relatório registram busca, data, critérios de seleção, artigos e diretrizes
   pertinentes com DOI/URL persistente e função de benchmark. Métricas de
   periódico só são incluídas quando verificáveis em fonte identificada, com
   ano e definição; rankings não equivalem a qualidade científica, Qualis ou
   probabilidade de aceite.
4. **R1359-GAP**: o relatório separa (a) lacuna publicada sustentada por fontes,
   (b) lacuna operacional mitigável com os dados locais e (c) contribuição
   limitada deste estudo. Deve fornecer pelo menos uma formulação falsificável
   ou explicitamente descritiva e indicar explicações alternativas e o que
   permanece sem resposta.
5. **R1359-MAPS**: novos arquivos em `article/r1359/figures/` têm legenda visual
   legível, título e ano/papel, escala NDVI e unidade, classe Sem dados, fonte,
   CRS/limite espacial e paleta distinguível; barra de escala só aparece se
   recalculada e validada. Os artefatos derivam dos rasters locais, preservam a
   atribuição CC BY 4.0 aplicável e têm hashes em `map_manifest_r1359.json`.
6. **R1359-AUTHOR**: a versão candidata contém o nome, ORCID e e-mail exatos
   fornecidos pelo usuário; não acrescenta afiliação nem outros dados pessoais
   não fornecidos. A versão R1353 continua intacta.
7. **R1359-PDF**: PDF candidato compilado a partir das fontes R1359, com no
   máximo 24 páginas (sem preenchimento artificial), citações/referências e
   âncoras resolvidas, sem `Overfull` ou `Underfull`; manifesto e auditoria de
   margens correspondem ao PDF final e todos os seis painéis ficam dentro da
   área textual A4 declarada.
8. **R1359-PRESERVE**: fontes, recibos, manifesto, PDF e mapas R1353 não são
   sobrescritos. Scanners não são tratados como prova de validade, e não se
   afirma revisão independente se nenhum revisor externo elegível executar a
   etapa.

## Benchmark e interpretação

O benchmark deve privilegiar estudos observacionais comparáveis em sensoriamento
remoto, ecologia da vegetação, seca e semiárido, além de instruções de autores e
diretrizes de reporte aplicáveis. A seleção considera adequação metodológica,
transparência, reprodutibilidade, cartografia e força das alegações; não apenas
prestígio ou fator de impacto. Métricas indisponíveis ou não verificáveis ficam
como lacuna, não como estimativa.

## Fora de escopo

- Garantir 10/10, Qualis A1, aceite, publicação ou recomendação editorial.
- Alterar a pergunta, inventar validação de campo ou converter associação em
  causalidade.
- Alterar R1353 ou reescrever resultados numéricos sem nova trilha de evidência.
- Criar mapas por geração de imagem não baseada nos dados ou incluir elementos
  geográficos sem fonte/verificação.
