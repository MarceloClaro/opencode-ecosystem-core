# Diagnóstico editorial e plano de revisão — R1353

**Objeto:** manuscrito sobre NDVI/MODIS e precipitação CHIRPS em Crateús–CE.
**Base do parecer:** inspeção do manuscrito, scripts, recibos e rasters locais
presentes no projeto; execução local R1353. **Fonte local:** artefatos do
workspace do projeto. **Status:** não está pronto para submissão. Este é um
diagnóstico interno, não um parecer externo, uma avaliação de periódico ou uma
previsão de classificação/aceite; não garante classificação ou aceite.

## Síntese executiva

O manuscrito tem pontos fortes de rastreabilidade: os 35 GeoTIFFs CHIRPS locais
foram lidos; a janela CHIRPS legada reproduziu exatamente (`erro máximo = 0`)
os valores de 2006–2025 em `analysis_summary.json`; e a série de precipitação
foi recalculada sob um segundo suporte espacial declarado. Também estão
documentadas a natureza observacional, as métricas distintas de série/mapa/
agrupamento e as limitações de inferência. Esses atributos não substituem
validação científica externa ou revisão por pares.

R1353 identifica uma pendência espacial que deve ser resolvida antes da
submissão: a solicitação MODIS de 20 km por lado é nominal; os arquivos locais
retornam 161 × 161 pixels de 231,656358264 m, ou 37,296674 km (37,297 km
arredondados) por lado no plano
sinusoidal. O retângulo geográfico usado nos textos e na sensibilidade CHIRPS
contém os cantos transformados desse subset, mas não é sua pegada projetada
exata. A análise de suporte é apresentada apenas como sensibilidade e não
substitui a regra principal nem corrige retroativamente R1350–R1352.

O cálculo de sensibilidade produziu p20 de 545,392853 mm na janela CHIRPS
legada 9 × 9 e 559,516032 mm na média ponderada pela área de interseção com o
retângulo geográfico declarado (diferença de 14,123179 mm). Os dois cortes
selecionam 2010, 2012 e 2013 na série 2006–2025. Isso demonstra estabilidade
dos rótulos apenas para essas duas definições, nessa área e nesse período; não
demonstra equivalência espacial, validade do produto ou adequação universal do
percentil.

## Achados prioritários

| Prioridade | Evidência local | Risco editorial | Ação necessária |
|---|---|---|---|
| **Bloqueador** | `modules/02_area_e_dados.tex`; `chirps_support_audit_r1353.json`; metadados MODIS locais: 161 × 161 × 231,656358264 m = 37,296674 km por lado, frente à solicitação nominal de 40 km. O retângulo geográfico não é a pegada projetada exata. | A unidade espacial do NDVI e a área usada na média CHIRPS podem ser descritas como se fossem coincidentes. A sensibilidade atual não resolve esse desencontro. | O autor deve escolher a unidade espacial operacional (retângulo geográfico declarado ou pegada efetiva do subset MODIS). Depois, recalcular e relatar a série CHIRPS para a escolha aprovada, sem apagar os recibos legados. |
| **Bloqueador** | `main.tex`: `\author{Autoria a definir pelo usuário}`. | Identidade, responsabilidade, afiliação, autoria correspondente e contribuições não podem permanecer em aberto numa submissão. | Fornecer nomes, afiliações, ORCID se aplicável, ordem, correspondente e declaração de contribuições. Não preencher por inferência. |
| **Bloqueador** | Não há periódico-alvo, área CAPES ou ciclo de avaliação definidos. | “Qualis A1” não é atributo universal do manuscrito e não pode ser prometido; sem alvo não se pode conferir escopo, tipo de artigo, limites ou classificação aplicável. | Informar periódico(s) candidato(s), área e ciclo. A classificação deve ser verificada em fonte oficial vigente e específica; esta sessão não conseguiu fazer consulta web. |
| **Revisão maior** | `modules/01_introducao.tex` apresenta literatura temática e pergunta local, mas não documenta busca reproduzível que demonstre uma lacuna de pesquisa. `literature_audit_r1350.json` verifica metadados, não constitui uma revisão sistemática. | A originalidade e a contribuição em relação ao estado da arte não estão demonstradas; 24 obras/DOIs não provam uma lacuna. | Com acesso externo funcional e periódico definido, executar busca auditável por bases, consultas, datas, critérios e deduplicação; sintetizar mecanismos, escalas, métodos e resultados divergentes. Até lá, apresentar a contribuição como descrição local, não como lacuna comprovada. |
| **Revisão maior** | `build_r1350_ml.py`, `ml_areas_r1350.json` e `modules/03_metodo.tex`: K-means (implementado como KMeans) com k = 5 sobre 129.605 valores pixel-ano (25.921 posições em cada uma de cinco medianas anuais); silhouette 0,523529 em amostra de 6.481. | Repetição de posições entre anos não equivale a 129.605 unidades espaciais independentes. k não foi comparado sistematicamente nem houve validação de campo; rótulos de “vigor” não são estados ecológicos validados. | Se o autor autorizar, avaliar estabilidade do agrupamento para outros k/sementes com os mesmos rasters; relatar a regra de escolha e manter a interpretação como classes descritivas de NDVI. Sem campo, não afirmar validação ecológica. |
| **Revisão maior** | `modules/03_metodo.tex`, `04_resultados_ndvi.tex` e `07_discussao.tex`: 20 valores anuais, mas somente três anos secos e três pares; 2013 participa como ano seguinte e como ano seco. | Não sustenta tendência, probabilidade de recuperação ou generalização regional. A palavra “recuperação” pode ser lida ecologicamente, embora seja operacionalizada como ΔNDVI > 0. | Manter análise estritamente descritiva; explicitar a definição operacional junto a cada uso e evitar testes que tratem os três pares como amostra inferencial independente. Uma série maior exigiria nova análise, não apenas reescrita. |
| **Revisão maior** | `modules/03_metodo.tex`, `06_mapas.tex` e `07_discussao.tex` usam, respectivamente, maior valor entre medianas espaciais, máximo por pixel e mediana temporal por pixel. | Resultados de métricas diferentes não podem ser apresentados como uma única série ou comparados diretamente. | Preservar definições separadas em resumo, resultados e legendas; qualquer comparação direta requer recomputação harmonizada, não disponível nesta revisão. |
| **Bloqueador de normalização** | `references.bib`: 29 registros BibTeX, mas 24 DOIs únicos; cinco chaves alias repetem cinco obras. A compilação atual contém 29 `\bibitem`. | A lista de referências renderizada contém duplicatas, embora o texto descreva 24 obras únicas; isso compromete acabamento editorial e consistência da bibliografia. | Consolidar as chaves alias e citações antes da versão de submissão, revalidando todas as citações e preservando o recibo histórico R1350. As especificações/testes legados foram mantidos intactos neste ciclo. |
| **Revisão editorial** | `modules/09_referencias.tex` contém parágrafos sobre arquivos JSON, hashes, scanners, Lean e recibos locais. | Esses detalhes de pipeline são documentação de reprodutibilidade, não referências teóricas; ocupam espaço argumentativo que deve ser orientado ao leitor da revista. | Na versão destinada ao periódico, transferir inventário técnico para repositório/apêndice suplementar com URL persistente e licença confirmada; manter no corpo apenas disponibilidade de dados/código e método necessário à reprodução. |
| **Decisão do autor** | A proveniência e a auditoria são locais; não foi informado repositório público, DOI de dados/código, financiamento, conflito de interesses ou declarações institucionais. | A reprodutibilidade local não garante acessibilidade pública nem resolve permissões de redistribuição. | Definir o que pode ser depositado, licença, repositório, identificador persistente e declarações exigidas pelo periódico. Não declarar aprovação ética, financiamento ou ausência de conflito sem confirmação. |

## Pesquisa externa e independência da revisão

A bibliografia existente foi auditada localmente em ciclo anterior quanto a
metadados Crossref; essa confirmação não verifica a interpretação dos artigos.
Nesta execução, as consultas web de literatura e Qualis retornaram HTTP 402 e
as consultas Crossref via `fetch` falharam por conexão/robots.txt. Não foi
possível atualizar o corpus bibliográfico ou conferir instruções de um
periódico-alvo. O workflow de revisão editorial independente ficou bloqueado;
uma nova tentativa do workflow reportou “Nenhum agente interno elegível foi
atribuído pelo orquestrador” e concluiu zero etapas. As tentativas de
subagentes também falharam por requisito de assinatura OpenCode Go ou
indisponibilidade regional. Portanto, não houve parecer externo independente.
Essa limitação não é substituída por este diagnóstico local.

Os scanners textuais locais retornaram `moderate_rigor` (SRI 60; metodologia
33,33) e `requires_refinement` (super-rigor 55; `passed=false`). São resultados
de heurísticas lexicais/compositivas, não medem validade científica ou risco
de viés e não constituem revisão independente. A exigência de revisão humana
permanece.

## Plano de ação recomendado

1. **Decisão espacial:** escolher a pegada operacional e autorizar sua
   harmonização. A sensibilidade R1353 atual continua identificada como cálculo
   sobre o retângulo geográfico declarado, não sobre a pegada exata MODIS.
2. **Decisão editorial/autoral:** fornecer periódico, área/ciclo, autoria e
   declarações institucionais.
3. **Revisão bibliográfica:** repetir a busca externa e construir a síntese
   crítica específica ao escopo do periódico, sem tratar a auditoria de DOI como
   demonstração de lacuna.
4. **Análises locais adicionais:** se autorizadas, comparar estabilidade do
   KMeans para alternativas plausíveis de k e semente usando somente os rasters
   MODIS locais; não adicionar rótulos ecológicos sem validação independente.
5. **Normalização e pacote:** remover duplicatas de referências, mover detalhes
   de recibos para suplementação, revisar disponibilidade/licenças e conferir
   as instruções do periódico escolhido.
6. **Revisão independente:** obter avaliação externa real antes de qualquer
   afirmação de prontidão editorial.

## Perguntas pendentes ao autor

1. Qual é o periódico-alvo (ou até três candidatos) e a área/ciclo CAPES a
   considerar?
2. A área de análise deve ser o retângulo geográfico nominal, o footprint
   efetivo dos 161 × 161 pixels MODIS ou outra delimitação documentada?
3. Quais são os autores, afiliações, ORCID, ordem, correspondente e contribuições
   aprovadas?
4. Há financiamento, conflito de interesses, aprovação/isenção institucional ou
   declaração específica que deva ser informada?
5. O autor autoriza uma análise local adicional de estabilidade do KMeans,
   limitada aos rasters existentes?

## Limites do dossiê

Este dossiê não é busca sistemática, revisão por pares, conferência oficial de
Qualis, verificação normativa ABNT, validação de campo ou garantia de aceite.
Não acrescenta dados geoespaciais, não altera resultados congelados R1350–R1352
e não converte o desenho observacional em inferência causal.
