# Resumo e mapa curricular — Agentic Coding for Geospatial

Material: *Agentic Coding for Geospatial (Full Course)*, por **Ujaval Gandhi**
(**Spatial Thoughts**), licenciado sob **CC BY 4.0**. Fonte canonical:
<https://courses.spatialthoughts.com/agentic-coding-geospatial.html> (SHA-256
`605b0a413942f2dfc09b81a088bd30b23795ec1abb8d6a50f5755c40d842f58c`, acessada em
2026-11-27). A página de apresentação do curso informa nível intermediário,
15 horas (5 sessões de 3 horas em 2 semanas) e pré-requisito de Python e
subscrição Claude Pro.

## Tese do curso

Um agente de codificação não substitui o geocientista: ele acelera a construção
de pipelines quando recebe instruções persistentes, um plano revisável, um
ambiente reproduzível e uma etapa explícita de validação humana. O curso
organiza essa tese em seis módulos, todos ancorados em dados reais e em
referências científicas ou documentação oficial.

## Mapa curricular

| Módulo | Seções | Ferramentas / fontes | Entregável | Validação humana |
|---|---|---|---|---|
| 1. Agentic Coding Basics | Introdução; configuração do agente (`CLAUDE.md`, `/memory`, `/context`, plan mode, `/model`); EDA; limpeza e hotspots de furto | Police.uk (City of London 2024), pandas, GeoPandas, matplotlib, relatório NCJ 209393 | Scripts, PNGs, `theft_hotspot_kde_v2.png`, `london_theft_hotspots.geojson` | Revisar o plano; escolher KDE e kernel quartil; conferir limiar ">5x média"; inspecionar GeoJSON no GeoLibre |
| 2. Building Complex Workflows | API web e otimização de rotas; Claude Code no VS Code; notebooks; análise interativa; validação e exportação | OpenRouteService/VROOM, GeoJSON de Washington DC, xyzservices, reportlab | `route_optimization.ipynb`, `routes.geojson`, PDFs por loja | Corrigir atribuição de rotas longas; abrir rotas no GeoLibre; revisar manifestos antes de entregar à operação |
| Assignment | Índice de habitabilidade de edifícios residenciais | OSM via `osmnx`; AreaVibes/PropTiger como referência de critérios | GeoPackage enriquecido + relatório de 1–2 páginas | Justificar critérios, validar amostras e descrever limitações |
| 3. Building an AI Second Brain | Vault Obsidian; ingestão de notas; publicação com MkDocs/GitHub Pages | Obsidian, Web Clipper, template MkDocs, `gh` | `raw/`, `processed/`, `notes/index.md`, `notes/log.md`, site autoatualizável | Revisar resumos e backlinks; checar `log.md`; conferir deploy |
| 4. Agent Skills | Instalar skill; pesquisa com fontes primárias; entrevista de design; criar skill COG | `mattpocock-skills`, `/research`, `grill-me`, GDAL, `rio-cogeo`, `/vsicurl` | Relatório de pesquisa, `PLAN.md`, skill `create-cog`, GeoTIFFs validados | Confirmar decisões de design; validar COG antes e depois; não reconverter COG já válido |
| 5. Using MCP Servers | NASA Earthdata; QGIS MCP; instruções de projeto; overlay multicritério; análise de sensibilidade | NASA CMR, `earthaccess`, QGIS MCP + `uvx`, modelos QGIS | Descoberta de dados, notebook de download, camadas candidatas, `site_stability`, `run_summary` | Checar camadas intermediárias; comparar modelo e execução passo a passo; discutir limiares de buffer |
| 6. GeoAI | Colab MCP; notebooks em nuvem; GPU T4; detecção de edifícios; OpenAerialMap | Colab MCP, GeoAI (`geoai-py`), OpenAerialMap/STAC, ESRI World Imagery | `building_footprint.geojson` em EPSG:4326 | Comparar polígonos com imagem-fonte no GeoLibre; salvar cópia no Drive |

## Fluxo pedagógico recorrente

1. **Instruções persistentes** — um arquivo de contexto do projeto define stack,
   formato de saída e proibições (por exemplo: never modificar dados de entrada).
2. **Plano antes do código** — plan mode produz um plano que o participante lê e
   edita; a execução só começa após aprovação explícita.
3. **Ambiente controlado** — tudo em conda; o agente pergunta qual ambiente usar
   antes de instalar pacotes.
4. **Validação incremental** — cada etapa gera um artefato inspecionável
   (CSV, PNG, GeoJSON, camada QGIS, manifesto PDF); o participante corrige o rumo
   com prompts curtos em vez de refazer do zero.
5. **Grounding** — relatórios de pesquisa, papers, documentação de APIs e
   modelos QGIS são fornecidos como fontes; o agente deve reportar desvios.

## Competências reforçadas

- **Dados vetoriais**: filtragem por categoria, KDE e vetorização de hotspots,
  roteamento com restrições, overlay multicritério e análise de sensibilidade.
- **Dados raster**: COG, reprojeção UTM, redimensionamento para resolução de
  treinamento, mosaicos/tiling e inferência de deep learning.
- **Infraestrutura**: ambientes conda, MCP servers, skills e publicação estática.
- **Epistemologia**: validação humana, rastreabilidade e limites explícitos de
  generalização das decisões.

## O que o curso não promete

O material é livre para estudo autônomo; certificação e suporte são oferecidos
apenas nas turmas pagas. Nenhuma etapa garante correção automática, e o próprio
curso insiste em que limiares, pesos e escolhas de modelo são decisões humanas
que precisam ser justificadas e testadas.

---

Atribuição obrigatória: *Agentic Coding for Geospatial* course by Ujaval Gandhi,
Spatial Thoughts, © 2026 Spatial Thoughts, CC BY 4.0.
Tradução, resumo e reestruturação: OpenCode Ecosystem Core (obra derivada).
