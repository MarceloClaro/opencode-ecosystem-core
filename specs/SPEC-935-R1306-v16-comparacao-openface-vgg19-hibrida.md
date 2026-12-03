---
spec_id: SPEC-935-R1306
title: v16 — comparação exploratória OpenFace, VGG19 e híbrida para o neurônio e a rede neural
component: producao_cientifica/auditoria/Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx
status: specified
round_id: R1306
test_file: tests/test_r1306_v16_comparacao_openface_vgg19_hibrida.py
---

# SPEC-935-R1306 — v16 comparativa do laboratório RNA TEA

## 1. Problema e decisão

O usuário autorizou uma v16 com comparação entre embeddings OpenFace, VGG19 e
combinação híbrida. A v13 será a base operacional legada; a v15, fonte documental
dos embeddings. Ambas permanecem intactas. A comparação é um módulo experimental
novo do neurônio e da rede neural, não uma validação clínica.

Inspeção local confirmou: as 8.856 fórmulas das 22 abas da v13 são idênticas nas
22 abas correspondentes da v15; OpenFace tem 1.960 amostras × 128 atributos;
VGG19 tem 2.526 × 4.096; 1.960 linhas coincidem por categoria + nome da imagem e
566 linhas VGG19 não têm par OpenFace. As duas tabelas atuais da v15 apontam
indevidamente para `A1:XFD1048576`.

## 2. Objetivo

Gerar `Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx`, derivada
da v13 e acrescida de tabelas limpas, pipeline reexecutável e comparação OOF
(out-of-fold) equitativa entre OpenFace, VGG19 e híbrida. Nenhuma versão anterior
será sobrescrita.

## 3. Método congelado para esta comparação exploratória

- Coorte comparativa: as 1.960 imagens pareadas, identificadas por categoria e
  nome do arquivo. As 566 imagens VGG19 sem par são preservadas como dados brutos,
  mas excluídas da comparação de três ramos para manter o mesmo n.
- Partição: validação cruzada estratificada de 5 folds, embaralhamento e seed
  1306. Os mesmos folds são aplicados aos três modelos. Cada linha recebe uma
  previsão OOF exatamente uma vez.
- Cada fold ajusta `StandardScaler` e PCA somente no treino. São usados 64
  componentes por modalidade, com solver randomized e seed fixo. O ramo híbrido
  concatena os 64 componentes OpenFace e os 64 VGG19 após alinhamento; não mistura
  linhas não pareadas.
- Classificador idêntico nos três ramos: MLP binário com uma camada oculta de 32
  neurônios, ReLU, Adam, `alpha=0.0001`, `max_iter=500`, early stopping, validação
  interna de 15%, `n_iter_no_change=20` e seeds derivados deterministicamente de
  1306 + fold. A classe positiva é `TEA`; corte de classificação = 0,5.
- Relato OOF: matriz de confusão, acurácia, precisão, sensibilidade/recall,
  especificidade, F1 e ROC-AUC. As métricas não são calculadas sobre treino.
- A ausência de identificador de participante/grupo nos metadados impede split
  por pessoa. Portanto, CV por imagem é apenas exploratória, pode ter vazamento
  entre imagens da mesma pessoa e não sustenta generalização para pessoas novas.

## 4. Central compartilhada e explicação autodidata

- A central legada `00 Central RNA` permanece como a única central de comandos.
  O campo `B4` continua sendo o comando compartilhado `TREINAR`, `CLASSIFICAR` ou
  `RESET`; `B6` continua selecionando o registro de 1 a 1.960.
- Acrescentar à mesma central um seletor v16 (`B55`) para OpenFace, VGG19 ou
  Híbrida, um estado que reflete `B4`, classificação OOF por ramo, probabilidades
  OOF e métricas OOF do modelo escolhido. VGG19 e Híbrida devem apontar para os
  resultados calculados do pipeline e não para campos vazios ou métricas OpenFace.
- `B6` preserva sua semântica legada (posição na ordem tratada/permutada), enquanto
  a tabela OOF está na ordem de origem. A central e o runner devem converter o
  índice usando o mesmo seed efetivo `D20` e a permutação documentada na aba 04:
  `oof_index = MOD((B6-1)*997 + D20, 1960) + 1`. Não indexar diretamente a tabela
  OOF com B6.
- `RESET` mantém o significado legado para os parâmetros da central e, no bloco
  comparativo, define valores efetivos padrão Híbrida/registro 1 sem apagar as
  entradas manuais. Deve ser explicado que isso não apaga o artefato nem os pesos
  treinados.
- Sem VBA/macro, Excel não pode disparar o treinamento Python. A central deve
  declarar explicitamente que `TREINAR` segue treinando as redes legadas por
  fórmulas. O comando local
  `python producao_cientifica/auditoria/executar_central_v16_r1306.py --workbook <arquivo>`
  lê `B4`, `B6` e `B55`: `TREINAR` reconstrói os três modelos; `CLASSIFICAR` retorna
  a predição OOF armazenada do ramo/registro; `RESET` informa os valores efetivos
  padrão Híbrida/registro 1. A central e o runner são um único fluxo de operação,
  mas o Python é iniciado manualmente no host local, nunca pela pasta de trabalho.
  A classificação mostrada é a predição OOF armazenada, não inferência para uma
  nova imagem. Isso é uma integração transparente na central, não um botão que
  inicia o Python.
- Expandir `00 Guia autodidata` com explicação por etapas da central compartilhada,
  do reset efetivo, do ajuste fold-local do PCA, do alinhamento híbrido, MLP,
  predição OOF, matriz de confusão, F1 e ROC-AUC, incluindo exercícios e limites.

## 5. Escopo

### Incluído

- Cópia v16 da v13 com as 22 abas legadas e as 8.856 fórmulas existentes
  preservadas; o título visível da central passa a identificar v16.
- Tabelas canônicas limpas OpenFace (1.960 × 128) e VGG19 (2.526 × 4.096), com
  rótulos e chave de alinhamento; sem caminhos de arquivos de imagem.
- Folha de alinhamento com 1.960 pares e lista explícita dos 566 registros VGG19
  sem par.
- Pipeline Python local reexecutável e determinístico que lê apenas dados
  locais, ajusta os três MLPs e grava as predições OOF.
- Planilha com predições, ROC, métricas com fórmulas e valores de cache gerados
  pelo pipeline local, aba de método/auditoria, proveniência, hashes e limites.
- Integração do seletor, classificação e métricas comparativas na central única,
  reutilizando o comando legado `B4`, seleção de registro `B6` e sem ocultar que
  treinamento comparativo requer executar o pipeline local.
- Guia autodidata atualizado com explicações matemáticas e exercícios v16.
- Intervalos de tabelas limitados às células reais; nenhum `A1:XFD1048576`.
- Cópia em Downloads sem sobrescrita.

### Fora de escopo

- Modificar v13, v15, v8 ou qualquer versão histórica.
- Excel, Solver, VBA, LibreOffice ou runtime Microsoft neste host.
- Botão Excel, macro ou execução de Python disparada pela pasta de trabalho;
  treinamento comparativo é executado pelo runner Python local sob o comando
  `B4`; a classificação central é OOF pré-calculada.
- Alegar diagnóstico de TEA, validade clínica, desempenho externo, causalidade,
  acurácia generalizável, convergência ótima, Qualis, nota ou aceite.
- Inferir independência por participante sem identificadores de grupo.
- Enviar dados, embeddings ou identificadores a executores externos.
- Commit, push ou publicação.

## 6. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | SHA-256 de v13, v15 e v8 preservados | gate |
| AC-2 | v16 ZIP íntegra, .xlsx sem VBA, v13/v15 intocadas | gate |
| AC-3 | 22 abas legadas preservadas; todas as 8.856 fórmulas legadas idênticas nos mesmos endereços; 10 fórmulas aditivas do painel comparativo na mesma central; título atualizado | gate OOXML |
| AC-4 | OpenFace limpo com 1.960×128 e igualdade numérica exata das 250.880 entradas com o OpenFace compacto da v13 | gate |
| AC-5 | VGG19 limpo com 2.526×4.096; somente categoria, id de imagem e atributos | gate |
| AC-6 | Alinhamento 1.960/1.960 por categoria + nome; 566 VGG19 sem par preservadas fora do teste | gate |
| AC-7 | Nenhuma tabela/worksheet nova excede a área usada; sem refs de grade inteira | gate |
| AC-8 | 1.960 predições OOF para cada ramo, cada amostra em um único fold compartilhado | gate |
| AC-9 | Scaler, PCA e MLP ajustados por fold apenas no treino; configuração congelada registrada | gate |
| AC-10 | ROC-AUC e demais métricas OOF reproduzíveis a partir das predições; fórmulas e caches coerentes | gate |
| AC-11 | Manifesto inclui hashes de fontes, seed, versões NumPy/SciPy/scikit-learn, classes e limites | gate |
| AC-12 | Relatório explicita ausência de split por participante e proíbe interpretação diagnóstica | auditoria |
| AC-13 | Cópia em Downloads idêntica; v13 e v15 não sobrescritas | gate |
| AC-14 | Testes focal, regressão R1303–R1305 e doctor passam | evidência |
| AC-15 | Central conserva `B4` e seu menu TREINAR/CLASSIFICAR/RESET, compartilha `B6` e acrescenta `B55` com menu OpenFace/VGG19/Híbrida | gate OOXML |
| AC-16 | Central retorna classificação/probabilidades OOF por ramo e métricas selecionadas VGG19/Híbrida/OpenFace; RESET usa Híbrida/registro 1 como valores efetivos | gate de fórmulas e caches |
| AC-17 | Central explica limite de treinamento comparativo sem macro e aponta o comando Python local; não afirma que Excel executa os novos MLPs | gate textual |
| AC-18 | Guia autodidata contém percurso, explicações matemáticas e exercícios sobre comparação, central, reset, leakage e limites clínicos | gate textual |
| AC-19 | Runner lê `B4/B6/B55`, executa modo TREINAR somente em fontes locais, informa classificação OOF sem identificador bruto e declara reset efetivo sem apagar pesos/arquivo | testes unitários |
| AC-20 | Central e runner mapeiam o índice tratado de B6 para a linha OOF pela permutação 997 e seed efetivo D20; nunca usam B6 diretamente como índice OOF | gate de fórmula e teste unitário |
| AC-21 | Ao executar TREINAR, o runner preserva B4/B5/B6/B7, seletores B55 e entradas legadas B12:C25 na reconstrução v16 | teste de dispatch/OOXML |

## 7. Integridade e limites científicos

A aba OpenFace compacta da v13 é mantida inalterada para compatibilidade das 10
redes neurais legadas. A nova aba tabular OpenFace é a representação canônica do
módulo comparativo e deverá ser verificada numericamente contra essa fonte
legada. As fórmulas legadas não mudam; 10 fórmulas novas na central fazem o
roteamento/consulta comparativa por `B4`, modelo e registro. A central não executa
Python, e suas classificações comparativas são apenas as previsões OOF existentes.
O runner local lê os mesmos controles e fornece a operação explícita para TREINAR,
CLASSIFICAR ou RESET sem macro e sem transferência externa de dados.

Uma validação cruzada por imagem pode superestimar desempenho caso existam
imagens correlacionadas da mesma pessoa em folds diferentes. Os dados disponíveis
não expõem identificador de participante; essa lacuna será destacada. Os resultados
são apenas uma comparação computacional exploratória nesse dataset, sem inferência
clínica ou confirmação de recálculo nativo no Excel.
