---
spec_id: SPEC-935-R1314
title: Manuscrito interdisciplinar sobre classificação exploratória em embeddings de imagens rotuladas TEA
component: producao_cientifica/auditoria/artigo_v16/
status: specified
round_id: R1314
---

# SPEC-935-R1314 — Artigo interdisciplinar baseado na v16

## Objetivo

Produzir um manuscrito acadêmico provisório em português, orientado a diálogo
entre psicologia, ciência da computação e matemática, a partir dos métodos e
resultados documentados no workbook v16. A classificação Qualis A1 é uma meta
editorial, nunca promessa de enquadramento, nota ou aceite. Não reutilizar nem
sobrescrever o artigo anterior `producao_cientifica/auditoria/artigo/`, que trata
de auditoria de outro workbook e de outro desenho.

## Fonte de dados e linhagem fixada na abertura

- Arquivo indicado: `producao_cientifica/auditoria/Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx`.
- SHA-256 observado na abertura: `34f13a7f33ff4a126c1b8a1a235fd17541ffe5c246c81b935509e66670d7ce6c` (115.179.333 bytes).
- Cópia Downloads observada: SHA-256 `a6f05940f6c41dfd28a3fe3b63aec288dbaa13043e156545b4ab680c908ff8c4` (106.907.676 bytes). Mesmo inventário de 117 membros ZIP, mas 31 payloads diferem. Não presumir equivalência; registrar a discrepância e validar os resultados do arquivo apontado pelo usuário.
- A inspeção de células da v16 não localizou lista de referências bibliográficas, DOI ou citações; a expressão “referências no Excel original” requer o arquivo/aba exatos se for um workbook diferente.
- O workbook atual documenta métricas de 1.960 imagens pareadas (936 TEA, 1.024 NAO_TEA), 566 imagens VGG19 sem par excluídas da comparação e predições OOF. O status de procedência, licença, consentimento e aprovação ética das imagens não está estabelecido.
- Em 23/11/2026, o usuário forneceu no diálogo uma lista bibliográfica de 28 itens. Ela será tratada como bibliografia recebida, não como conteúdo encontrado no workbook; a auditoria verificará correspondência, relevância, DOI e status editorial por item.
- O usuário informou que o dataset é público, sem identificar URL, nome/versão ou licença. Um relatório técnico histórico menciona “Autism Image Database”; isso é pista de proveniência, não confirmação da fonte da v16 nem autorização de uso.
- Preferência editorial declarada: interdisciplinar equilibrado. A discussão pode equilibrar computação, matemática/estatística e psicologia, mas não pode fabricar contribuições empíricas equivalentes: o desenho atual sustenta uma comparação computacional exploratória e uma discussão psicológica/ética limitada.

## Delimitação metodológica provisória

Comparação exploratória, por imagem, de classificadores MLP sob representações
OpenFace (128 atributos), VGG19 (4.096 atributos) e concatenada. O workbook
documenta `StratifiedKFold` de cinco folds, embaralhamento e seed 1306; `StandardScaler`
e PCA randomized com 64 componentes por ramo, ajustados no treino de cada fold;
MLP de 32 unidades ocultas, ReLU, Adam, `alpha=0.0001`, limite de 500 iterações,
early stopping, validação interna 15%, paciência 20; classe positiva TEA e limiar
0,5. A unidade de divisão é imagem, não participante; não há identificador de
participante e, portanto, não se presume independência entre imagens da mesma
pessoa.

Resultados registrados no workbook: OpenFace — acurácia 0,6781, F1 0,6613,
ROC-AUC 0,7338; VGG19 — 0,7480, 0,7335, 0,8145; híbrida — 0,7551, 0,7422,
0,8221, respectivamente. São métricas OOF do conjunto e configuração observados,
sem validação externa, estimativa clínica ou teste de superioridade. As 566
imagens sem par permanecem preservadas fora da comparação. Relevância de
embeddings permanece definida pelas fórmulas do workbook; não a calcular em
Python nem denominá-la importância condicional da MLP.

## Contrato científico e ético

- Enquadrar o trabalho como estudo computacional exploratório/metodológico, não
  como instrumento psicológico, rastreio, diagnóstico ou validação clínica.
- Não tratar rótulos TEA/NAO_TEA como fenótipo clínico validado sem descrição da
  fonte, critérios, população e referência-padrão.
- Não inferir desempenho por participante, generalização, causalidade, ganho
  incremental, importância condicional, validade clínica ou superioridade
  estatística sem desenho e análise adequados.
- Descrever a origem dos arquivos, seleção de imagens, duplicatas e possibilidade
  de múltiplas imagens por pessoa; requerer confirmação de consentimento, licença,
  base legal/ética, anonimização e condições de compartilhamento antes de
  declarar qualquer uma delas.
- Restringir qualquer análise externa a agregados e metadados bibliográficos; não
  transferir imagens, embeddings, identificadores ou linhas OOF a executores
  externos sem autorização específica.
- Auditar metadados de cada referência por Crossref/DOI resolvível ou fonte
  primária; registrar identificador, URL de auditoria, data, metadados conferidos,
  relevância e limite de uso. DOI ativo, por si só, não comprova pertinência.
- Verificar explicitamente retratações/correções; DOI ativo não torna um artigo
  formalmente retratado utilizável como evidência positiva.
- Usar ABNT provisória enquanto não houver periódico-alvo. Não declarar Qualis A1
  como fato nem compatibilidade editorial sem consultar as instruções vigentes do
  periódico escolhido.

## Entregáveis planejados

1. `artigo_v16/M0_contrato_academico.md` — escopo, unidade de análise, entregáveis
   e pendências.
2. `artigo_v16/M1_problema_lacuna_arquitetura.md` — pergunta, objetivos,
   contribuições e matriz de coerência.
3. `artigo_v16/M2_protocolo_busca.md` — protocolo, fontes, limites e matriz
   integrada de referências/DOIs, pertinência e status editorial. Não é necessário
   duplicar a matriz em um segundo arquivo.
4. `artigo_v16/M3_metodo_etica.md` e `M4_resultados.md` — método, limites,
   auditoria dos números do workbook e tabelas rastreáveis.
5. `artigo_v16/MANUSCRITO_rascunho.md` — versão provisória com lacunas
   explicitamente marcadas `[A CONFIRMAR]`.
6. `artigo_v16/M7_auditoria.md` — coerência, referências, alegações, ética e
   prontidão editorial, sem alegar revisão externa quando não obtida.

## Critérios de aceitação

| ID | Critério |
|---|---|
| AC-1 | A fonte efetivamente analisada tem hash registrado; diferenças em relação à cópia Downloads são explicitadas e não mescladas por suposição. |
| AC-2 | Coorte, exclusões, unidade de análise, método e métricas são reconciliados com o workbook e com o manifesto, sem calcular relevância em Python. |
| AC-3 | Cada afirmação numérica do manuscrito tem célula/aba ou artefato de origem; cada interpretação é distinguida de resultado observado. |
| AC-4 | Todas as referências citadas têm metadados conferidos e DOI resolvível ou identificador alternativo confiável; referências pendentes permanecem rotuladas e não são chamadas de auditadas. |
| AC-5 | A busca bibliográfica, as strings, datas, bases, critérios e limites ficam documentados; “lacuna” não é apresentada como inexistência universal. |
| AC-6 | O texto separa classificação de imagem de avaliação psicológica individual, não faz alegação diagnóstica/clínica e explicita a ausência de agrupamento por participante e validação externa. |
| AC-7 | Consentimento, origem/licença dos dados, ética, autoria, financiamento, conflitos e periódico ficam confirmados ou marcados `[A CONFIRMAR]`; nada é inventado. |
| AC-8 | Manuscrito e matriz bibliográfica passam verificações de citações↔referências, consistência interna e rastreabilidade; status final indica pendências e não promete Qualis/aceite. |

## Pendências que não podem ser inferidas

- Identificação do “Excel original” que contém as referências, caso não seja o
  workbook v16 indicado. A lista recebida no diálogo será auditada, mas não prova
  que foi extraída do Excel original.
- Fonte/dataset original das imagens, critérios dos rótulos, duplicatas por
  participante, país/idade/composição demográfica e representatividade.
- Consentimento, licença, parecer/dispensa ética ou outra base legal aplicável.
- Autoria, afiliações, ORCID, financiamento, conflitos e disponibilidade de dados.
- Periódico-alvo e suas instruções atuais.

## Critério de parada

Entregar no máximo um rascunho acadêmico com limitações enquanto essas pendências
persistirem. Não chamar de pronto para submissão, não declarar Qualis A1 e não
apresentar como estudo psicológico/diagnóstico validado. Se a origem/licença dos
dados ou o uso ético não puderem ser estabelecidos, bloquear a divulgação dos
resultados centrados nas imagens até avaliação humana apropriada.
