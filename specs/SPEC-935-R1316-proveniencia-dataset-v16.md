---
spec_id: SPEC-935-R1316
title: Auditoria de proveniência, rótulos, vínculo amostral e documentação ética do dataset v16
component: producao_cientifica/auditoria/artigo_v16/
status: specified
round_id: R1316
---

# SPEC-935-R1316 — Confirmação documental do dataset v16

## Objetivo

Investigar se é possível confirmar documentalmente (1) a fonte, identidade,
versão e licença do dataset associado ao workbook v16; (2) a proveniência e os
critérios dos rótulos TEA/NAO_TEA; (3) se imagens podem ser relacionadas a
participantes ou a unidades independentes; e (4) consentimento, autorização de
uso secundário e aprovação/dispensa ética aplicável. A solicitação do usuário é
“busque confirmar”; ela autoriza pesquisa e inspeção documental, não download ou
redistribuição de imagens, contato com pesquisadores, inferência biométrica ou
parecer jurídico/ético.

## Escopo e limites

- Reutilizar a linhagem já documentada em `SPEC-935-R1314`, M0, M3, M7,
  `RELATORIO_R1305.md`, `RELATORIO_R1306.md` e artefatos workbook associados.
- Inspecionar localmente apenas documentação, metadados, nomes/identificadores
  de arquivos e células de linhagem necessários; não abrir, renderizar, baixar,
  copiar ou enviar imagens faciais, embeddings brutos ou linha individual.
- Fazer buscas web focalizadas em fontes primárias: repositório oficial do
  dataset, DOI/landing page de depósito, artigo de descrição, página do custodiante
  e documentação ética publicada pelos autores/instituição. Registros secundários
  podem localizar pistas, mas não fechar licença, consentimento ou ética.
- Não contactar autores, depositários, participantes, comitês ou instituição;
  não acessar áreas privadas, cookies, credenciais ou conteúdo sob bypass.
- Tratar “público”, disponibilidade de download, licença CC e autorização de
  reutilização como alegações distintas. Não inferir consentimento/parecer ético
  a partir de acesso aberto, artigo revisado por pares ou status do repositório.
- Não tentar reconhecer pessoas, inferir idade/etnia/gênero, agrupar rostos por
  biometria ou descobrir a correspondência pessoa-imagem a partir dos pixels ou
  embeddings.

## Método e classe de evidência

Manter uma matriz com uma linha para cada questão e, para cada fonte, registrar:
URL/identificador, organização/autoria, tipo de fonte, data de acesso
(2026-11-23), trecho/localizador exato, objeto a que se aplica, hash quando o
conteúdo puder ser preservado sem dados pessoais e conclusão limitada.

Classificar cada questão como:

- `confirmada_documentalmente`: fonte primária identifica explicitamente a
  versão/atributo e a evidência corresponde à linhagem exata do workbook;
- `reportada_na_fonte`: a fonte primária faz a afirmação, mas a correspondência
  com o dataset efetivamente analisado não está fechada;
- `não_confirmada`: busca delimitada não encontrou documentação suficiente;
- `conflitante`: fontes primárias/documentos divergem;
- `não_verificável_sem_documento_do_operador`: dependeria de consentimento,
  protocolo ou arquivo que não está disponível publicamente/localmente.

Ausência de resultado em busca limitada não prova que a documentação inexista.
“Não confirmada” não deve ser convertida em “não houve consentimento/ética”.

## Entregáveis

1. `producao_cientifica/auditoria/artigo_v16/M8_proveniencia_dataset_etica.md` —
   protocolo executado, fontes rastreáveis, matriz de evidências, conclusão por
   questão, divergências, lacunas e recomendações de decisão humana.
2. Atualização de `M0_contrato_academico.md`, `M3_metodo_etica.md` e
   `M7_auditoria.md` somente se a busca acrescentar evidência documentada;
   preservar como pendente qualquer alegação não fechada.

## Critérios de aceitação

| ID | Critério |
|---|---|
| AC-1 | Inventário local e busca pública focalizada registram caminhos/consultas, data, URLs primárias, status/acesso e limites; nenhum resultado descoberto é chamado de confirmação sem correspondência à linhagem v16. |
| AC-2 | Fonte/nome/versão/licença recebe status independente; o termo “público” não é confundido com autorização, consentimento ou direito de redistribuição. |
| AC-3 | Origem, definição, método de obtenção e referência-padrão dos rótulos TEA/NAO_TEA são citados a partir de fonte primária ou marcados não confirmados. |
| AC-4 | A relação imagem-participante, duplicatas e unidade de amostragem só é declarada se houver documentação/identificador explícito; não há identificação facial nem inferência biométrica. |
| AC-5 | Consentimento, autorização de uso secundário, parecer/dispensa ética e responsável institucional recebem estados independentes; fonte ausente permanece não verificável, não negativa. |
| AC-6 | Cada conclusão é classificada pela escala de evidência definida nesta SPEC, com localizador/URL e escopo; fontes contraditórias são preservadas. |
| AC-7 | Nenhuma imagem, embedding bruto, ID por linha ou dado pessoal é baixado, renderizado, copiado para o relatório ou transferido a agente/executor externo. Se uma biblioteca puder parsear mídia incorporada ao abrir um workbook, isso deve ser declarado como desvio e AC-7 não pode ser marcado como plenamente aprovado; não repetir essa leitura. |
| AC-8 | M8 e atualizações passam por QA de citações, links, consistência interna e diff; o desfecho final distingue confirmação, relatório da fonte, não confirmação e requisito de documento do operador. |

## Critério de parada

Encerrar a busca após uma passada reproduzível pelas fontes locais e fontes
primárias encontradas, sem perseguir repositórios homônimos por semelhança de
nome. Se a ligação entre workbook e depósito não puder ser documentada, declarar
que a fonte/versão/licença permanece não confirmada e solicitar ao usuário o
URL/arquivo de distribuição e documentação de ética/licença. Não liberar a
conclusão de prontidão do manuscrito por mera ausência de prova negativa.
