# Guia Abrangente para a Redação de Artigos Científicos de Alto Impacto

Suporte operacional aditivo, fornecido pelo operador em 2026-12-20. Não substitui
a skill registrada `artigo-cientifico-alto-impacto` (R1425), nem a camada de
pesquisa `pesquisa-artigo-qualis-a1`, nem o pipeline ABNT `artigo-academico-abnt`.
As 229 referências que sustentam este guia estão em `REFERENCIAS-GUIA.json` e
**não foram auditadas uma a uma**: são proveniência do operador, não evidência
verificada pelo Core.

## Regras de uso do Core

1. **Idioma:** toda saída em português do Brasil, inclusive perguntas e
   confirmações. Abstract e Keywords em inglês somente quando o periódico exigir.
2. **Workflow de uma seção por vez:** gere uma seção, apresente-a, aguarde
   confirmação ou pedido de ajustes. **Nunca avançar sem aprovação explícita.**
   O estado é controlado por `integrations/artigo_guia_suporte_r1467.py`.
3. **Proveniência:** nunca inventar referência, autor, ano, página, DOI ou dado.
   O que não foi conferido recebe `[VERIFICAR]`. Sem busca real, diga isso no
   início da entrega.
4. **Anti-overclaim:** não prometer Qualis, nota ou aceite. São metas, não
   resultados. Revisão humana é obrigatória antes de qualquer submissão.
5. **Divisão de trabalho:** planejamento e auditoria em
   `pesquisa-artigo-qualis-a1`; LaTeX e ABNT em `artigo-academico-abnt`; redação
   nesta camada. Os gates SDD/TDD, de auditoria bibliográfica e anti-overclaim
   do Core prevalecem sobre qualquer recomendação deste guia em caso de conflito.
6. **Texto integral** somente pelas políticas vigentes de acesso aberto; este
   suporte não autoriza contornar paywall.

## 1. Título: A Primeira Impressão Estratégica

O título é a porta de entrada da pesquisa: primeira e, muitas vezes, única
introdução que editores, revisores e leitores terão do trabalho. Captura atenção,
descreve o conteúdo com precisão e persuade o público a aprofundar a leitura.
Resume a ideia central, influencia decisões de leitura, acesso e citação, e
afeta a descoberta em bases de dados e motores de busca. Títulos bem formulados
são correlacionados a maiores contagens de citações e pontuações Altmetric;
a correlação não estabelece causalidade.

### 1.1 Características Essenciais de um Título de Alto Impacto

- **Precisão e especificidade:** refletir fielmente conteúdo, tema e escopo;
  evitar títulos genéricos, amplos ou que exagerem descobertas.
- **Concisão:** menor número de palavras que ainda descreva o conteúdo; 10–15
  palavras substantivas ou menos de 12 palavras/95 caracteres. Títulos curtos
  tendem a receber mais citações. Omitir "Um Estudo para Investigar..." ou
  "Uma Análise de...".
- **Informatividade:** comunicar tópicos principais, importância da pesquisa e,
  quando for diferencial, metodologia ou resultado principal; enfatizar o que
  há de novo e útil.
- **Interesse e engajamento:** palavras que criem impressão positiva e estimulem
  o leitor; ousadia é admissível se apropriada ao periódico, sem perder o
  profissionalismo.
- **Otimização para descoberta:** incluir 1–2 palavras-chave principais no
  início, preferencialmente nos primeiros 65 caracteres, para visibilidade em
  resultados de busca.

A elaboração equilibra concisão e informatividade. Brevidade excessiva pode
sacrificar visibilidade ao omitir termos de busca cruciais; a estratégia ótima
é máxima informatividade dentro de restrições estritas de brevidade.

### 1.2 Estrutura e Formatação

- **Tipos:** descritivo/neutro (seguro, mais palavras-chave, interpretação
  imparcial); declarativo (afirma a descoberta, exige cautela); interrogativo
  (pode atrair atenção, mas é geralmente desencorajado em pesquisa primária).
- **Formulação:** frase, não sentença completa; sem ponto final. Gerúndio pode
  tornar o título mais dinâmico quando o estilo do periódico permitir.
- **Subtítulos:** usar se o periódico permitir, para metodologia, escopo
  geográfico/temporal ou teoria/indivíduos específicos.
- **Capitalização:** seguir o guia de estilo do periódico (APA usa *sentence
  case*; outros usam *title case*).
- **Pontuação:** dois pontos podem favorecer citações; interrogação tende a
  reduzi-las; exclamação deve ser evitada.

A escolha do tipo sinaliza confiança e escopo percebido. Títulos descritivos são
a norma segura; declarativos implicam forte confiança e risco de viés;
interrogativos são inadequados para publicações primárias voltadas a impacto
duradouro.

### 1.3 Erros Comuns a Evitar

- Excesso de extensão, prolixidade ou confusão.
- Extrema brevidade, generalidade ou vaguidade.
- Falta de precisão ou exagero das descobertas.
- Jargões desnecessários, acrônimos obscuros e abreviações não universais.
- Humor inadequado ou mal interpretado culturalmente.
- Formulação como pergunta sem necessidade.
- Palavras de preenchimento ("Um estudo de...").
- Construção excessivamente nominal, que dificulta a leitura.

### 1.4 Processo e Estratégia de Elaboração

- Escrever o título final após resumo e corpo, para garantir precisão; manter
  um título provisório no início para fixar o foco.
- Abordagem sistemática: responder tema, método, sujeito e achados; extrair
  palavras-chave; combiná-las em frase longa; refinar sem piedade, eliminando
  redundâncias e ajustando a sintaxe.
- Buscar feedback de colegas e supervisores.
- Verificar diretrizes do periódico: limites, estilo e restrições. Título para
  periódico especializado pode usar jargão; periódico de amplo alcance exige
  acessibilidade e relevância geral. As palavras-chave devem usar os termos que
  o público-alvo realmente busca.

## 2. Resumo (Abstract): O Cartão de Visita da Pesquisa

O resumo é sumário conciso e abrangente de todo o trabalho: cartão de visita e
anúncio da pesquisa. É crucial para triagem inicial de editores e revisores e
para o leitor decidir relevância. Frequentemente é a única parte acessível
gratuitamente em bases de dados, o que torna clareza e qualidade essenciais à
descoberta.

### 2.1 Estrutura Ideal: O Padrão IMRAD

O resumo estruturado segundo IMRAD é cada vez mais exigido. Mesmo no resumo de
parágrafo único, a sequência lógica deve ser mantida:

- **Introdução/Contexto/Objetivo (10–20%):** problema, contexto, relevância,
  lacuna e objetivo, questão ou hipótese explicitados.
- **Métodos (30–40%):** desenho, participantes ou amostra, procedimentos-chave,
  materiais e técnicas de análise; detalhe suficiente para julgar validade, sem
  especificidades excessivas.
- **Resultados (30–40%):** achados mais importantes e principais resultados
  quantitativos ou qualitativos, com significância quando aplicável; foco em
  uma ou duas descobertas-chave.
- **Discussão/Conclusão (cerca de 10%):** conclusões, interpretação,
  implicações e contribuição, em relação direta com o objetivo inicial.

O IMRAD funciona como microcosmo do artigo e filtro rápido. Resumo mal
estruturado falha na filtragem e arrisca rejeição prematura.

### 2.2 Conteúdo Essencial e Estilo

- **Precisão:** refletir fielmente o corpo; nada novo ou contraditório.
- **Completude:** cobrir todos os aspectos essenciais (IMRAD).
- **Concissão:** linguagem clara e simples; omitir palavras desnecessárias.
- **Clareza:** compreensível por público ligeiramente fora da especialidade.
- **Autonomia:** fazer sentido isoladamente, sem consultar o texto principal.
- **Palavras-chave:** integrá-las de forma natural à narrativa, não apenas ao
  final, para otimizar descoberta.
- **Objetividade:** apresentar resultados sem interpretação excessiva ou
  exagero; interpretação pertence à Discussão.

### 2.3 Limites de Palavras e Estratégias de Redução

Periódicos impõem limites estritos, em geral 150–300 palavras (PLOS ONE 300;
AIP 250; Springer Nature 350; APA recomenda menos de 250). Verificar sempre a
diretiva do periódico-alvo. Atingir o limite exige omissão estratégica:
background extenso, achados menores, procedimentos estatísticos detalhados,
dados brutos, referências, figuras, tabelas e informações de consentimento/IRB
são tipicamente excluídos. Eliminar advérbios supérfluos, transições
desnecessárias e usar voz ativa.

### 2.4 Erros Comuns a Evitar

- Vaguidade ou generalidade, sem achados específicos.
- Omissão de objetivo, método ou conclusão claros.
- Informação ausente no corpo do artigo.
- Copiar e colar frases do texto principal em vez de parafrasear.
- Excesso de background ou detalhamento metodológico.
- Citações, referências, figuras, tabelas ou equações complexas.
- Abreviações não definidas e jargão excessivo.
- Tempo verbal inadequado: passado para métodos e resultados, presente para
  conclusões e implicações.
- Exagero ou alegações não substanciadas.
- Ausência de palavras-chave relevantes.
- Erros de formatação e excesso de palavras.

### 2.5 Processo e Estratégia de Elaboração

- Redigir por último, após finalizar o corpo principal.
- Revisar cada seção (Introdução, Métodos, Resultados, Discussão) e extrair
  pontos e achados principais.
- Focar na mensagem central: um ou dois achados mais importantes.
- Seguir o fluxo IMRAD.
- Refinar para clareza, concisão, gramática e limite de palavras.

A integração de palavras-chave é parte do processo de redação: tecer os termos
que os pesquisadores usariam na busca, em vez de apenas listá-los ao final.

## 3. Palavras-chave (Keywords): As Ferramentas de Descoberta

Termos ou frases curtas que encapsulam conceitos centrais. Facilitam indexação
em bases acadêmicas (PubMed, Scopus, Web of Science) e descoberta em motores
de busca (Google Scholar), conectando o trabalho ao público relevante.

### 3.1 Estratégia de Seleção

- **Relevância:** representar tópico, população, metodologia e achados ou
  aplicações; evitar termos irrelevantes.
- **Especificidade:** frases curtas de 2–4 palavras são mais específicas que
  palavras únicas; "insuficiência hepática crônica" em vez de "doença hepática".
- **Perspectiva do pesquisador:** antecipar o que a pessoa digitaria na busca.
- **Consistência:** usar termos que aparecem de forma consistente no manuscrito.
- **Complementaridade ao título:** adicionar sinônimos e termos relacionados em
  vez de repetir palavras já proeminentes.
- **Termos padronizados:** MeSH no biomedical, IEEE Thesaurus em engenharia;
  verificar diretrizes do periódico.
- **Metodologia:** incluir termos metodológicos centrais quando forem foco ou
  termo de busca provável; evitar técnicas comuns demais, como PCR, salvo se
  forem o foco.
- **Sinônimos e variantes:** abranger diferentes formas de busca, com cautela
  quanto a acrônimos ambíguos.
- **Teste:** buscar nas bases com os termos candidatos para verificar
  relevância dos resultados.

A estratégia mista costuma ser ideal: vocabulários controlados dão uniformidade
de indexação; linguagem natural captura conceitos emergentes e nuances.

### 3.2 Quantidade

A maioria dos periódicos pede 3–8 palavras-chave; APA e IEEE recomendam 3–5;
a maioria dos artigos publicados tem 3–7. Consultar o periódico-alvo. Priorizar
qualidade e relevância, evitar *keyword stuffing*, que prejudica credibilidade
e classificação.

### 3.3 Formatação

- **Localização:** em geral após o resumo.
- **APA 7ª edição:** rótulo `Keywords:` em itálico, dois pontos não itálicos,
  com recuo de parágrafo; termos na mesma linha, em minúsculas (exceto nomes
  próprios), separados por vírgula e espaço, sem ponto final; quebra com
  espaçamento duplo e sem indentação na segunda linha.
- **ABNT (NBR 6028):** abaixo do resumo, precedidas de `Palavras-chave:`,
  separadas por ponto final e finalizadas com ponto final. A NBR 6023 trata das
  referências do trabalho como todo, não da lista de palavras-chave.
- Seguir sempre a diretriz específica do periódico.

As palavras-chave também devem informar título e resumo: algoritmos de busca
atribuem mais peso a termos nesses elementos. Incluir 1–2 termos centrais no
início do título e tecê-los no resumo.

## 4. Introdução: Contextualizando e Justificando a Pesquisa

A Introdução apresenta o tema, estabelece contexto, demonstra relevância,
revisa criticamente a literatura, identifica lacuna específica e declara
objetivos ou hipótese. É um argumento construído para justificar a necessidade
da pesquisa.

### 4.1 Estrutura Lógica: Funil Invertido (Modelo CARS)

- **Passo 1 — Estabelecer território (parágrafo 1):** área ampla e importância
  prática, teórica ou social; gancho quando útil (estatística impactante,
  pergunta retórica, breve anedota); contexto e estado atual da pesquisa.
- **Passo 2 — Estabelecer nicho (parágrafos 2–3):** revisão crítica focada;
  avaliação de pontos fortes, fracos, limitações metodológicas e controvérsias;
  diálogo teórico com autores que apoiam e criticam a abordagem central;
  identificação explícita da lacuna ("No entanto, esses estudos falharam em...").
- **Passo 3 — Ocupar o nicho (parágrafo final):** propósito, objetivos, questões
  ou hipóteses; como o estudo preencherá a lacuna; abordagem metodológica
  sucinta; novidade e significância.
- **Visão geral do artigo (parágrafo 5, opcional):** mapa da estrutura restante.

### 4.2 Integração da Literatura e Discussão Crítica

- **Citação com propósito:** contexto, definição, estado da arte, lacuna e
  justificativa.
- **Síntese:** conectar ideias de diferentes fontes, mostrando concordância,
  divergência e desenvolvimento.
- **Avaliação crítica:** analisar metodologia, escopo e conclusões.
- **Engajamento com visões opostas:** apresentar contra-argumentos e teorias
  alternativas de forma justa, sem falácia do espantalho, explicando como o
  estudo as aborda ou desafia.
- **Diálogo:** linguagem que indique concordância ("Similarmente, Autor X
  argumenta..."), discordância ("Em contraste, Autor Y descobriu...") ou
  extensão ("Baseando-se em Z, A propôs...").

Expor debates e contradições revela um campo ativo e não resolvido, elevando a
importância da lacuna. Ignorar visões opostas enfraquece a justificativa.

### 4.3 Erros Comuns a Evitar na Introdução

- Contexto amplo ou restrito demais.
- Introdução vaga, sem problema ou lacuna claros.
- Revisão exaustiva em vez de focada na justificativa da lacuna.
- Ignorar pontos críticos ou opostos.
- Listar resumos sem síntese ou avaliação crítica.
- Não declarar claramente questão, objetivos ou hipótese.
- Exagerar importância do trabalho.
- Reivindicar novidade sem busca adequada na literatura.

Introdução e Discussão devem formar arco narrativo coeso: a "conversa" definida
na Introdução é a mesma que a Discussão modifica ou amplia.

## 5. Objetivos da Investigação: Direcionando o Estudo

Declarações claras e específicas do que o estudo se propõe a realizar. Guiam
desenho, análise e conclusão e definem escopo e profundidade.

### 5.1 Estrutura e Posicionamento

- **Localização:** ao final da Introdução, após lacuna e justificativa; podem
  ser resumidos no Abstract.
- **Formato:** frequentemente lista numerada.
- **Distinção:** objetivo geral (*aim*), declaração ampla do propósito
  principal; objetivos específicos, passos concretos e mensuráveis, em geral
  3 a 4.

### 5.2 Características Essenciais: Critérios SMART

- **Specific:** claros, sem ambiguidade, sobre o quê, por quê, quando e como.
- **Measurable:** progresso quantificável ou avaliável objetivamente; variáveis
  principais identificadas.
- **Achievable/Attainable:** realizáveis com recursos e conhecimento disponíveis.
- **Relevant/Realistic:** ligados ao problema e à lacuna; contribuem para o campo.
- **Time-bound:** com prazo ou período definido.

### 5.3 Estilo de Redação

- Linguagem clara e concisa.
- Cada objetivo começa com verbo de ação no infinitivo: Analisar, Comparar,
  Identificar, Avaliar, Determinar, Descrever, Explorar, Investigar.
- Declarações afirmativas claras.

### 5.4 Justificativa e Ligação com a Literatura

Os objetivos derivam logicamente da contextualização e da revisão na
Introdução: são a resposta direta à lacuna. A justificativa deve ser explícita,
com citações que defendam a relevância de cada objetivo — por exemplo, usar
autor que sustente que a heterogeneidade setorial modula resultados de adoção
tecnológica, ou que pede evidência empírica comparativa. Assim os objetivos
deixam de ser arbitrários e passam a responder a debates reconhecidos.

Os verbos de ação sugerem os desenhos apropriados; objetivo mal formulado leva
a desenho deficiente. Objetivos claros também limitam o que pode ser
legitimamente concluído na Discussão.

### 5.5 Erros Comuns a Evitar

- Objetivos vagos, genéricos ou amplos demais.
- Objetivos não mensuráveis ou não alcançáveis.
- Objetivos sem relação direta com problema e lacuna.
- Número excessivo de objetivos.
- Objetivos como tarefas ("Coletar dados") em vez de metas de pesquisa
  ("Determinar a prevalência de...").
- Falta de distinção entre geral e específicos.
- Ausência de justificativa baseada na literatura.

## 6. Revisão de Literatura: Construindo sobre o Conhecimento Existente

Vai além do resumo de trabalhos anteriores: análise crítica e síntese que
demonstram familiaridade com o campo, estabelecem o quadro teórico,
contextualizam a pesquisa e identificam lacunas ou controvérsias.

### 6.1 Estrutura e Organização

- **Introdução da revisão:** tópico, escopo, critérios de inclusão e exclusão,
  objetivos da própria revisão e organização adotada.
- **Corpo:** temática (agrupa conceitos e sub-temas; comum nas ciências sociais
  e comportamentais), cronológica (evolução e mudanças de paradigma, sem mera
  lista de datas), metodológica (qualitativo versus quantitativo, ensaios versus
  observacionais) ou teórica (comparação de teorias e quadros conceituais).
- **Conclusão da revisão:** síntese dos achados, lacunas e controvérsias
  significativas e posicionamento do estudo atual.

A revisão é argumentação: seleção, organização e avaliação das fontes constroem
uma narrativa sobre o estado do conhecimento e a lógica da pesquisa atual.

### 6.2 Análise Crítica e Síntese

- **Avaliação crítica:** proveniência do autor, adequação e rigor metodológico,
  tamanho de amostra, análise, objetividade (viés, tratamento de dados contrários)
  e força dos argumentos; identificar pressupostos, limitações e conceitos
  equivocados.
- **Síntese:** conectar fontes além de compará-las; identificar padrões,
  tendências, concordâncias e discordâncias; criar novo entendimento integrado,
  expresso na voz do autor da revisão, sem confundir ideias citadas com análise
  própria. Matrizes de síntese podem auxiliar.

### 6.3 Incorporando Diálogo e Visões Opostas

- Apresentar debates e controvérsias existentes no campo.
- Citar autores representativos de correntes favoráveis e críticas, de forma
  equilibrada.
- Engajar-se diretamente: analisar a validade das críticas, explicar por que a
  abordagem escolhida é preferível ou como o estudo testa visões conflitantes.
- Usar linguagem de concordância, discordância, qualificação, refutação e
  extensão de ideias anteriores.

Confrontar visões opostas força reflexão sobre a própria premissa e leva a
posicionamento mais nuanciado e autoconsciente.

### 6.4 Seleção de Fontes e Citação

- Priorizar literatura dos últimos 5 anos, sem descartar trabalhos seminais
  mais antigos.
- Basear a revisão primariamente em artigos revisados por pares e livros
  acadêmicos.
- Ler integralmente as publicações citadas antes de incorporá-las.
- Citar com precisão, no estilo exigido pelo periódico; usar vocabulários
  controlados quando aplicável.

### 6.5 Erros Comuns a Evitar

- Revisão meramente descritiva, sem análise crítica ou síntese.
- Falta de estrutura lógica ou fluxo coerente.
- Ignorar estudos conflitantes ou visões opostas.
- Cobertura insuficiente ou dependência excessiva de poucas fontes.
- Não conectar a revisão à questão de pesquisa e à lacuna identificada.

## 7. Materiais e Métodos: Garantindo Rigor e Replicabilidade

É a espinha dorsal técnica: descrever com clareza e detalhe suficiente como a
pesquisa foi realizada, permitindo replicação e avaliação da validade. Demonstra
rigor e integridade; métodos obscuros comprometem a credibilidade de resultados
e Discussão.

### 7.1 Conteúdo Essencial e Estrutura

Responder o quê, como, onde, quando e por quê, com subseções claras:

- **Desenho:** tipo de estudo (ensaio randomizado, coorte, transversal,
  qualitativo, laboratorial, estudo de caso), prospectivo/retrospectivo,
  controlado/não controlado, cego/aberto.
- **Participantes/amostra:** população-alvo, inclusão e exclusão, amostragem,
  tamanho e como foi determinado (cálculo de poder quando aplicável),
  recrutamento e características relevantes.
- **Materiais/instrumentos:** reagentes, equipamentos com fabricante e modelo
  quando relevantes, questionários, escalas, software; validade e
  confiabilidade dos instrumentos.
- **Procedimentos:** narrativa passo a passo da coleta ou geração de dados,
  intervenções, observação, entrevistas, grupos focais, aplicação de
  questionários; ordem cronológica costuma ser adequada.
- **Análise de dados:** preparação (limpeza e transformações) e análise.
  Quantitativo: testes estatísticos, software e nível de significância.
  Qualitativo: abordagem analítica, codificação e interpretação.
- **Considerações éticas:** aprovação de comitê/IRB, consentimento informado,
  anonimato e confidencialidade; registro de ensaios clínicos.

### 7.2 Justificativa das Escolhas Metodológicas

- **Racional explícito:** por que cada escolha significativa foi feita em
  detrimento de outras.
- **Adequação:** demonstrar que o método responde à questão e aos objetivos.
- **Apoio na literatura:** citar protocolos padronizados e estudos que validaram
  a técnica ou instrumento.
- **Discussão crítica com citações:** autores que defendem o método e autores
  que apontam limitações; explicar por que as vantagens superam a limitação
  no contexto.
- **Alternativas:** mencionar métodos considerados e descartados.
- **Métodos não convencionais:** justificativa reforçada, com vantagens únicas.

Justificar conecta o como ao porquê e ao contexto teórico; citar valida a
escolha e discutir críticas demonstra planejamento consciente das limitações.

### 7.3 Estilo de Redação e Formatação

- Linguagem direta, inequívoca e tecnicamente apropriada.
- Detalhe suficiente para replicação, sem informações supérfluas; diretrizes
  como CONSORT e STROBE ajudam.
- Predominância do passado; voz passiva ou ativa conforme clareza.
- Subseções claras e procedimentos em ordem lógica.

### 7.4 Erros Comuns a Evitar

- Detalhes insuficientes que impedem replicação.
- Resultados ou interpretações incluídos nos Métodos.
- Falta de justificativa das escolhas metodológicas.
- Descrições vagas de procedimentos, instrumentos ou critérios de amostragem.
- Estrutura desorganizada.
- Detalhes irrelevantes ou excessivamente básicos.
- Tratamento do texto como diário cronológico em vez de explicação lógica.
- Ausência de considerações éticas.

## 8. Resultados: Apresentação Objetiva dos Achados

Os dados são apresentados de forma clara, concisa e objetiva. O propósito é
relatar o que foi encontrado em relação às questões ou hipóteses, sem
interpretação, discussão ou contextualização. Esta seção é a base factual da
Discussão.

### 8.1 Conteúdo Essencial

- Achados que respondem diretamente às questões ou testam hipóteses.
- Texto narrativo, tabelas e figuras como suporte.
- Fluxo da amostra (recrutamento, retenção, atrito) e características
  demográficas ou clínicas relevantes.
- Estatística: n, testes, graus de liberdade, p, intervalos de confiança e
  tamanhos de efeito quando apropriado.
- Qualitativo: temas, padrões e categorias, ilustrados com citações
  representativas.
- Resultados negativos e inesperados devem ser relatados: omiti-los compromete
  a integridade científica.

### 8.2 Estrutura e Organização

- Sequência lógica: ordem das questões, hipóteses ou métodos; alternativamente,
  importância dos achados ou temas.
- Breve frase introdutória reorientando o leitor para a pergunta abordada.
- Texto que resume tendências e destaca o que observar nos elementos visuais.
- Referência explícita a cada tabela e figura, numeradas na ordem de menção.
- Qualitativo: tema ou achado seguido de evidência direta (citações, notas de
  campo).
- Parágrafo final opcional de transição para a Discussão.

A estrutura espelha a investigação e cria narrativa coesa com Introdução e
Métodos.

### 8.3 Objetividade e Clareza na Apresentação

- Relatar fatos sem interpretação, explicação causal, comparação com a
  literatura ou especulação.
- Tom neutro e imparcial.
- Linguagem precisa e direta, com frases de tópico claras.
- Tempo passado para resultados de ações concluídas.

Separação rigorosa entre observação empírica e interpretação protege a
credibilidade; qualquer indício de viés aqui compromete a confiança do leitor.

### 8.4 Uso Eficaz de Tabelas e Figuras

- Complementar o texto, não duplicá-lo; usar apenas quando melhorarem a
  compreensão. Dados simples ficam no texto.
- Cada elemento é compreensível por si só: título descritivo, legenda clara e
  explicação de abreviações não padronizadas.
- Consistência de formatação, terminologia, abreviações e níveis de
  significância.
- Formatação APA (ou do periódico): numeração, títulos, notas gerais,
  específicas e de probabilidade, bordas mínimas e fontes sem serifa em imagens.
- Evitar apresentar os mesmos dados em tabela e figura.
- Sempre convocar cada elemento no texto, indicando o que o leitor deve notar.

### 8.5 Erros Comuns a Evitar

- Interpretar, analisar ou discutir resultados nesta seção.
- Apresentar dados brutos em vez de resumos ou estatísticas.
- Falta de organização lógica.
- Tabelas ou figuras confusas, sem rótulos adequados.
- Não referenciar tabelas e figuras no texto.
- Duplicar dados em múltiplos formatos.
- Omitir resultados relevantes, especialmente negativos ou inesperados.
- Incluir dados não pertinentes à questão de pesquisa.

## 9. Discussão: Interpretando e Contextualizando os Achados

Aqui os resultados ganham significado: interpretar achados, explicar
implicações, relacioná-los ao conhecimento revisado na Introdução e aos
objetivos, reconhecer limitações e sugerir pesquisas futuras. Movimento da
apresentação objetiva para a análise contextualizada.

### 9.1 Estrutura e Fluxo Lógico

Padrão de pirâmide invertida, do específico para o amplo:

- Reafirmar brevemente os achados principais, ligando-os às questões da
  Introdução, sem repetir dados detalhados.
- Interpretar cada achado: o que indica, se suporta ou refuta hipóteses.
- Contextualizar com a literatura: confirma, estende ou contradiz trabalhos
  anteriores; explicar diferenças metodológicas, amostrais ou contextuais.
- Engajar visões diferentes: alinhar-se a algumas teorias e divergir de outras,
  posicionando a contribuição do estudo.
- Explicar achados inesperados e considerar explicações alternativas.
- Discutir implicações teóricas e práticas: responder "E daí?".
- Reconhecer limitações com honestidade e sem tom apologético; discutir efeito
  sobre validade e generalização.
- Recomendar pesquisas futuras de forma concreta, decorrentes das limitações.

A Discussão retorna à conversa da Introdução. Termos, estilo e tempo verbal
devem ser coerentes: presente para implicações e conhecimento estabelecido,
passado para resultados do próprio estudo e de estudos anteriores.

### 9.2 Interpretação e Contextualização

- Ir além da superfície: padrões, relações e mecanismos subjacentes.
- Avaliar interpretações possíveis e argumentar a favor da mais plausível com
  base em evidência e literatura.
- Enfatizar significância estatística, prática e teórica.

### 9.3 Abordando Limitações e Implicações

- Identificar fraquezas de desenho, amostra, metodologia e vieses potenciais e
  seu impacto na validade e generalização.
- Reconhecer limitações aumenta a credibilidade e demonstra rigor e
  autocrítica.
- Articular consequências para teoria, prática, política ou pesquisa futura;
  enquadrar limitações como oportunidades é estratégia eficaz.

### 9.4 Estilo de Redação

- Tom analítico e interpretativo, distinto da objetividade dos Resultados.
- Fluxo lógico que conecta interpretações a resultados e literatura.
- Presente para implicações e teorias; passado para resultados específicos.
- Coerência com a Introdução.

### 9.5 Erros Comuns a Evitar

- Simplesmente repetir ou reorganizar os Resultados.
- Introduzir novos resultados.
- Fazer alegações exageradas não suportadas pelos dados.
- Não relacionar achados à literatura e às questões da Introdução.
- Ignorar ou minimizar resultados contraditórios e inesperados.
- Falhar em reconhecer e discutir limitações.
- Não oferecer implicações claras nem sugestões futuras.

## 10. Conclusão: Síntese Final e Perspectivas Futuras

Fechamento que oferece síntese final e impressão duradoura. Não é mero resumo:
reitera importância, responde "E daí?" e aponta o futuro. Em alguns periódicos
é o parágrafo final da Discussão; em outros, seção separada.

### 10.1 Estrutura e Conteúdo Essencial

Tipicamente 1–3 parágrafos:

- Reafirmar problema e objetivos, sem clichês como "Em conclusão...".
- Sintetizar descobertas e conclusões mais importantes, sem detalhes da
  Discussão: a "mensagem para levar para casa".
- Reiterar significância e implicações teóricas, práticas e sociais, e como a
  lacuna da Introdução foi preenchida.
- Reconhecer brevemente limitações significativas e seu efeito na interpretação.
- Sugerir direções futuras específicas, ligadas a limitações ou novas questões.
- Situar a conclusão no debate acadêmico: autores que a apoiam e autores cujas
  ressalvas antecipam limitações que o estudo também sugere.
- Terminar com frase que reforce a contribuição, sem nova informação.

O movimento é do específico (achados) de volta ao geral (campo), em contraste
com o funil da Introdução.

### 10.2 Estilo de Redação

- Linguagem clara e simples.
- Concisão e objetividade, sem detalhes metodológicos ou de resultados.
- Tom conclusivo, sem clichês.

### 10.3 Erros Comuns a Evitar

- Introduzir dados, argumentos ou citações novos.
- Ser apenas resumo, sem síntese, implicações e perspectivas.
- Repetir a Discussão em vez de sintetizá-la em nível superior.
- Ser excessivamente longa.
- Não conectar achados ao contexto amplo do campo.
- Ignorar limitações ou resultados negativos não tratados na Discussão.
- Fazer recomendações trivialmente óbvias.

## 11. Referências: Fundamentando a Pesquisa

Dar crédito aos autores, permitir localização das fontes, demonstrar extensão
da pesquisa bibliográfica e evitar plágio.

### 11.1 Conteúdo

- Incluir todas e somente as fontes citadas no corpo do texto.
- Priorizar literatura revisada por pares e dos últimos 5 anos; trabalhos
  seminais antigos são admissíveis quando essenciais.
- Evitar fontes não acadêmicas ou sem rigor científico.

### 11.2 Formatação

- Seguir rigorosamente o estilo do periódico (APA, ABNT, Vancouver, MLA,
  Chicago, CSE) e as Instruções aos Autores.
- Ordem alfabética pelo sobrenome do primeiro autor; em Vancouver, ordem
  numérica de citação no texto.
- Elementos suficientes para identificação única: autores, ano, título, fonte
  (periódico, volume, número, páginas; livro, editora); DOI ou URL para fontes
  online.
- APA 7ª: título "References" centralizado e em negrito, lista alfabética,
  espaçamento duplo e recuo deslocado nas linhas seguintes.
- ABNT NBR 6023:2018: título "Referências" alinhado à esquerda, lista
  alfabética, espaçamento simples intra-referência e 1,5 ou duplo entre
  referências, sobrenomes em maiúsculas, títulos de periódicos e eventos em
  negrito. Consultar a norma e guias institucionais.
- Precisão em nomes, datas, títulos, páginas e demais detalhes.

### 11.3 Erros Comuns a Evitar

- Incluir referências não citadas no texto.
- Omitir referências citadas.
- Formatação inconsistente ou incorreta para o estilo exigido.
- Erros em detalhes da referência.
- Uso de fontes não confiáveis ou não acadêmicas.
- Citar fontes secundárias sem consultar a primária quando apropriado.
- Citar trabalhos sem tê-los lido integralmente.
- Erros de pontuação e capitalização específicos do estilo.
- Ordem incorreta (alfabética ou numérica, conforme o estilo).

Gerenciadores de referência ajudam na organização, mas a verificação manual
cuidadosa continua essencial.

## 12. Agradecimentos (Opcional): Reconhecendo Contribuições

Espaço formal para reconhecer indivíduos, grupos ou instituições que
contribuíram para a pesquisa ou o manuscrito sem atender aos critérios de
autoria. Questão de cortesia, transparência e honestidade acadêmica.

### 12.1 Conteúdo Típico

- **Financiamento:** declarar todas as fontes (agências, bolsas, fundações,
  empresas), com números de projeto ou bolsa quando aplicável; alguns
  periódicos exigem seção "Funding" separada.
- **Assistência técnica:** técnicos, assistentes, estatísticos e profissionais
  de apoio especializado.
- **Contribuições intelectuais:** colegas, supervisores e mentores com
  discussões valiosas, insights e críticas que não justifiquem coautoria.
- **Acesso a materiais ou instalações:** equipamentos, amostras, reagentes,
  dados ou instalações cedidos.
- **Participantes:** agradecimento geral, respeitando anonimato e
  confidencialidade.
- **Revisores anônimos:** comentários construtivos do peer review.
- **Preparação do manuscrito:** editores, tradutores e revisores de linguagem,
  quando utilizados, conforme diretrizes como as do ICMJE.
- **Apoio pessoal:** comum em teses e dissertações, geralmente omitido em
  artigos de periódico.

### 12.2 Quem Não Agradecer

- **Coautores:** contribuição significativa é reconhecida pela autoria, não
  pelos agradecimentos; alguns periódicos pedem seção separada de contribuições.
- **Apoio pessoal sem relação acadêmica:** inadequado em artigos de periódico.

### 12.3 Estilo e Formatação

- Tom profissional e sincero; primeira pessoa é aceitável.
- Seção breve e focada nas contribuições relevantes.
- Especificidade: dizer como a pessoa ou instituição ajudou.
- Nomes completos e afiliações corretas, quando pertinente.
