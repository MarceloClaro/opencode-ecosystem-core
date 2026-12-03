# Auditoria de fontes e licença — Agentic Coding for Geospatial

## Material-fonte

- Página canonical: <https://courses.spatialthoughts.com/agentic-coding-geospatial.html>
- Cópia local: `projects/agentic-geospatial-adaptation/source/course.html`
- Bytes: 152.292
- SHA-256: `605b0a413942f2dfc09b81a088bd30b23795ec1abb8d6a50f5755c40d842f58c`
- Consulta da fonte: 2026-11-27
- Obra: *Agentic Coding for Geospatial (Full Course)*
- Autoria e titularidade: **Ujaval Gandhi**, **Spatial Thoughts**, © 2026 Spatial Thoughts
- Licença declarada: **CC BY 4.0** — Creative Commons Attribution 4.0 International
  (<https://creativecommons.org/licenses/by/4.0/>)

A atribuição exigida pelo material está preservada em todas as peças derivadas
produzidas neste projeto:

> Agentic Coding for Geospatial course by Ujaval Gandhi, Spatial Thoughts,
> © 2026 Spatial Thoughts, CC BY 4.0.

Tradução, resumo, reestruturação e auditoria: OpenCode Ecosystem Core (obra
derivada). Não há endosso, patrocínio ou aprovação da autora ao Core.

## Inventário determinístico

`projects/agentic-geospatial-adaptation/source/source_audit.json` foi gerado por
função pura e offline (`audit_sources`), sem abrir sockets nem executar conteúdo
da página:

| Medida | Valor observado |
|---|---:|
| Ocorrências de `href`/`src` | 408 |
| URLs absolutas únicas | 80 |
| Domínios e sufixos registrados | 52 |
| Links DOI | 2 |
| URLs `http://` | 2 |
| Detectores de rastreamento | 2 |

As duas URLs inseguras são `http://spatialthoughts.com` e
`http://vroom-project.org/`; elas foram registradas, não promovidas nem
seguidas automaticamente. Os detectores de rastreamento são
`https://utteranc.es/client.js` e
`https://www.googletagmanager.com/gtag/js?id=G-PDGF11RK4Z`. O conversor remove
`script`, `style`, `head`, `nav`, `iframe`, `svg`, sumário automático
(`id="TOC"`) e comentários; por isso esses trechos não aparecem em `course.md`.

Domínios estruturantes citados na fonte incluem `spatialthoughts.com`,
`data.police.uk`, `opendata.dc.gov`, `openrouteservice.org`, `vroom-project.org`,
`nasa.gov`, `earthdata.nasa.gov`, `qgis.org`, `docs.ogc.org`, `geolibre.app`,
`colab.research.google.com`, `github.com`, `modelcontextprotocol.io` e
`creativecommons.org`. A presença de um domínio no inventário indica apenas que
a página o referencia; não implica avaliação do domínio nem acesso autorizado.

## DOIs conferidos

Os dois identificadores foram consultados na API Crossref em 2026-11-27. As
respostas HTTP 200 trouxeram os metadados abaixo:

| DOI | Título | Ano | Fonte |
|---|---|---|---|
| `10.1057/palgrave.sj.8350066` | *The Utility of Hotspot Mapping for Predicting Spatial Patterns of Crime* | 2008 | Crossref; periódico *Security Journal*, volume 21, páginas 4–28 |
| `10.21105/joss.09605` | *GeoAI: A Python package for geospatial artificial intelligence and deep learning* | 2026 | Crossref; *Journal of Open Source Software* |

Esses registros confirmam a existência e os metadados bibliográficos dos DOIs na
API consultada. Eles não substituem leitura integral, revisão por pares própria
ou julgamento de adequação metodológica.

## Obrigações da licença observadas

1. **Atribuição** — autora, projeto e licença aparecem no resumo, na adaptação e
   neste documento.
2. **Link da licença** — `https://creativecommons.org/licenses/by/4.0/` está
   registrado acima e preservado no Markdown convertido.
3. **Indicação de mudanças** — a conversão para Markdown, o resumo e o mapa
   curricular são declarados como obras derivadas; nenhum trecho foi apresentado
   como transcrição literal integral.
4. **Sem endosso** — não se sugere que Ujaval Gandhi ou Spatial Thoughts apoiam
   o OpenCode Ecosystem Core ou esta adaptação.
5. **Material de terceiros** — presentations, notebooks, imagens, vídeos e o ZIP
   do curso não foram redistribuídos. O ZIP local foi apenas inventariado (34
   entradas), sem extração ou execução.

## Estado da verificação

- Hash da fonte recalculado e comparado com o registrado na spec R1334.
- Conversão e auditoria executadas localmente com Python padrão, sem rede nos
  testes (`socket` bloqueado por monkeypatch).
- Documento verificado por `pipeline.validate_documents()`: tokens de atribuição
  presentes e ausência da expressão proibida de sobre-alegação.
- Consultas Crossref e à página canonical foram leituras pontuais registradas;
  não houve envio de artefatos, publicação, submissão editorial, nota, conceito
  Qualis ou solicitação de aceite.
