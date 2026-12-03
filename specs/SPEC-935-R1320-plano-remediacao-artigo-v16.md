---
spec_id: SPEC-935-R1320
title: Plano priorizado de remediação científica do artigo v16
component: producao_cientifica/auditoria/artigo_v16/
status: specified
round_id: R1320
---

# SPEC-935-R1320 — Aprofundamento e remediação do artigo v16

## Objetivo

Produzir um plano operacional, priorizado e verificável para aproximar o
manuscrito v16 de um padrão editorial internacional seletivo, sem prometer nota
10/10, Qualis A1, aceite ou prontidão. O produto desta rodada é um plano de
remediação, não uma nova versão dos resultados nem uma declaração de que os
bloqueadores foram resolvidos.

## Entradas autorizadas

- `M0_contrato_academico.md` até `M8_proveniencia_dataset_etica.md` e
  `MANUSCRITO_rascunho.md` no diretório `producao_cientifica/auditoria/artigo_v16/`.
- `SPEC-935-R1314`, `SPEC-935-R1316` e `SPEC-935-R1318`.
- A autorização do usuário para aprofundar e priorizar as ações corretivas.
- Nenhuma imagem, linha individual, embedding, workbook ou identificador pessoal
  será aberto, reprocessado ou enviado a executor nesta rodada.

## Invariantes científicos e de escopo

1. Manter **1.960 pares** na comparação comum, por imagem, sem os descrever como
   1.960 participantes.
2. Manter os **566 registros VGG19 sem par** preservados fora da comparação
   comum; não descartá-los nem incorporá-los artificialmente à comparação.
3. Tratar a fonte Mendeley `10.17632/nfcv6x8n7h.1` apenas como candidato não
   vinculado à v16. Não transferir ao workbook sua licença CC BY 4.0.
4. Não converter a ausência de documentos no dossiê em prova de ausência de
   consentimento, aprovação/dispensa ética ou autorização.
5. Distinguir risco de dependência/vazamento por imagem de ocorrência confirmada.
6. Não alegar diagnóstico, validade clínica/psicológica, generalização por
   participante ou superioridade estatística sem evidência correspondente.
7. Não recalcular em Python as métricas de relevância definidas no workbook nem
   chamá-las de importância condicional da MLP.
8. Não modificar o manuscrito, M0–M8, workbook, PDF/DOCX/TEX ou manifesto de
   exportação nesta rodada.

## Entregáveis

- `producao_cientifica/auditoria/artigo_v16/M9_plano_remediacao_10_10.md` —
  matriz de prioridades, gates, ações, evidências exigidas, dependências,
  critérios de aceitação e lista objetiva de insumos a fornecer.
- `tests/test_r1320_remediation_plan.py` — teste estrutural do contrato do plano.

## Critérios de aceitação

| ID | Critério |
|---|---|
| AC-1 | O plano separa bloqueadores dependentes do operador, análises condicionais à obtenção dos dados/documentos e melhorias editoriais. |
| AC-2 | Fonte/licença, ética/consentimento, proveniência dos rótulos e vínculo imagem–participante são gates anteriores à reanálise e à submissão. |
| AC-3 | O plano preserva explicitamente 1.960 pares e 566 registros VGG19 sem par fora da comparação comum. |
| AC-4 | A rota analítica futura exige divisão por participante quando a unidade de inferência for participante, tratamento compatível da dependência e validação externa apenas quando os dados e a pergunta a sustentarem. |
| AC-5 | O plano trata a falta de ID de participante como limitação/risk não quantificado, não como vazamento comprovado; se o ID não puder ser recuperado, restringe as alegações ao nível por imagem. |
| AC-6 | A proposta de comparação dos braços reconhece as dimensões de entrada diferentes (64 por braço individual; 128 na concatenação) e prevê baselines/controles/ablação antes de atribuir ganho à fusão. |
| AC-7 | O plano proíbe recálculo Python das métricas de relevância do workbook e a denominação dessas métricas como importância condicional da MLP. |
| AC-8 | A lista de insumos ao usuário especifica documentos e dados mínimos, sem pedir envio externo de imagens ou identificadores pessoais. |
| AC-9 | O plano identifica pendências, condições de parada e alternativas quando evidências não puderem ser recuperadas; não declara 10/10, Qualis A1, conformidade ética/legal ou prontidão para submissão. |
| AC-10 | O teste estrutural, `git diff --check` e testes focais pertinentes passam; os arquivos protegidos no AC-8 dos invariantes permanecem inalterados. |

## Plano RED → GREEN → REFACTOR

1. **RED:** criar teste estrutural que falhe porque M9 ainda não existe.
2. **GREEN:** escrever o plano somente com fatos já documentados, separar o que
   depende de evidência do operador e explicitar a rota condicional de reanálise.
3. **REFACTOR:** revisar a matriz por ambiguidade, alegações indevidas, critérios
   impossíveis e coerência com R1314/R1316; não alterar o manuscrito nem dados.
4. **VERIFICAR:** rodar o teste focal, `git diff --check` e conferir que
   manuscrito, M0–M8 e exportações mantêm seus hashes/conteúdo anteriores.

## Gates de parada

- **G0 — direitos e ética:** sem fonte/versionamento/licença e documentação de
  autorização ética/consentimento ou decisão institucional aplicável, não avançar
  para reanálise com imagens nem declarar o estudo submetível.
- **G1 — rótulos e unidade:** sem critério de rótulo e vínculo imagem–participante,
  não alegar significado clínico, desempenho por pessoa ou generalização para
  novos participantes.
- **G2 — análise:** qualquer inferência comparativa depende de pipeline, unidade,
  plano analítico e incerteza adequados e reproduzíveis; resultados atuais não
  serão substituídos por números estimados ou fabricados.
- **G3 — editorial:** adequação final a periódico depende de título, tipo de
  artigo e diretrizes atuais informados pelo usuário.

## Fora de escopo

- Resolver por suposição a identidade do dataset ou atribuir ao workbook a
  licença de um candidato.
- Emitir parecer jurídico, ético institucional, Qualis ou editorial oficial.
- Abrir, baixar, comparar biometricamente ou transferir imagens faciais,
  identificadores pessoais, embeddings ou predições individuais.
- Reexecutar ou recalcular resultados, métricas do workbook ou relevâncias.
- Alterar manuscrito, referências, resultados, exportações ou workbook.
- Garantir uma nota ou aceite editorial.
