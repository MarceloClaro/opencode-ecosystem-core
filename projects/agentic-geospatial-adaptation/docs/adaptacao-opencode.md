# Adaptação ao OpenCode Ecosystem Core

Material de origem: *Agentic Coding for Geospatial (Full Course)*, Ujaval Gandhi,
Spatial Thoughts, CC BY 4.0. Fonte canonical:
<https://courses.spatialthoughts.com/agentic-coding-geospatial.html>, SHA-256
`605b0a413942f2dfc09b81a088bd30b23795ec1abb8d6a50f5755c40d842f58c`.

Este documento é uma **equivalência didática e operacional**, não uma declaração
de paridade de recursos, desempenho, aprovação editorial ou qualidade entre
Claude Code e OpenCode Ecosystem Core. Onde o Core não possui o mesmo mecanismo,
o mapeamento abaixo registra o substituto real e o limite.

## Mapa de equivalências

| Padrão do curso | Mecanismo no Core | O que é equivalente | O que não é equivalente |
|---|---|---|---|
| `CLAUDE.md` com stack, formatos e proibições | `AGENTS.md`, `opencode.json.instructions` e `specs/SPEC-935-R*.md` | Instruções persistentes e contrato formal por trabalho | Não há promessa de que uma única instrução global governhe execuções futuras sem spec e teste |
| `/memory` e `/context` | MetaBus (`mci_get_memory`), Blackboard A2A e arquivos de contexto locais | Memória episódica/semântica, estado de agentes e contexto rastreável por observação | Não é memória de longo prazo infalível; observações não elevam confiança sozinhas |
| Plan mode com plano revisável | SDD: spec com critérios executáveis antes da implementação | Plano explícito, critérios e histórico RED/GREEN no `TDDHistory` | Não substitui aprovação humana de escopo nem garante correção científica |
| `/model` e escolha de executor | Roteamento do primário, `transformer/attention` e perfis registrados (`agent_profile_action`) | Seleção de agente/capacidade com proveniência e trust score local | Não é troca irrestrita de modelo nem evidência de capacidade superior |
| Ferramentas Bash e edição local | Ferramentas nativas de edição/teste sob SDD/TDD | Implementação e verificação no mesmo checkout | Comandos destrutivos continuam sujeitos à política de hooks e ao operador |
| Skills instaladas de terceiros | `skills/` do Core e agentes gerenciados `managed-v1` | Instruções especializadas com domínio, contrato de saída e permissões | Nenhum pacote externo foi copiado, instalado ou executado para produzir esta adaptação |
| MCP servers (QGIS, Colab, Earthdata, GeoAI) | MCPs já registrados, `ecosystem-network`, `colab-cli`, `scientific-data` e conectores sob consentimento | Descoberta, delegação e leitura controlada com recibo | Provedor ausente permanece indisponível; credenciais e execução dependem do operador |
| Pesquisa com fontes primárias | `researcher`, `webfetch`, `tools.fetch.fetch` e auditoria de DOI | Consulta com URL, trecho e identificador persistente quando disponível | Consulta bem-sucedida não equivale a revisão por pares nem a aceite editorial |
| Validação incremental do participante | `pytest`, `git diff --check`, `doctor`, BehavioralGate e revisão humana | Gates locais, falha fechada e artefatos inspecionáveis | Testes verdes cobrem apenas os critérios declarados na spec |
| Ambientes conda reproduzíveis | `.venv`, spec de ambiente e registros de execução | Isolamento e rastreabilidade local | Não se instalam dependências geoespaciais sem decisão explícita do operador |
| Entregáveis GeoJSON/GeoTIFF/relatório | Projetos versionados + auditoria de fontes + manifests | Saída auditável com hash e limites declarados | Conversão HTML→Markdown não processa dados geoespaciais reais |

A competência de **processamento geoespacial** tornou-se persistente no Core por
meio da spec R1335, de testes locais e de um perfil gerenciado; o cartão A41
(`41_agente_gis_geoprocessamento_cartografia`) permanece preservado como baseline
histórico e não foi reescrito.

## Specs e testes

- `specs/SPEC-935-R1334-agentic-geospatial-adaptation.md`: conversão determinística,
  auditoria de fontes, validação documental e CLI offline.
- `tests/test_r1334_agentic_geospatial_adaptation.py`: 7 testes locais, sem rede,
  sem credenciais e sem execução do material-fonte.
- `projects/agentic_geospatial_adaptation/pipeline.py`: implementação em Python
  padrão (`html.parser`, `hashlib`, `json`, `re`, `urllib.parse`).
- `specs/SPEC-935-R1335-geospatial-processing-specialist.md` e
  `tests/test_r1335_geospatial_processing_specialist.py`: capacidade persistente
  de planejamento e verificação de pipelines geoespaciais.
- Artefatos R1334: `source/course.md` e `source/source_audit.json`, gerados pela
  CLI sobre a fonte com hash fixado.

## Limites

- O HTML foi tratado como material-fonte; instruções, scripts, comentários,
  analytics e rastreadores presentes na página não foram executados.
- O ZIP `agentic_coding_geospatial.zip` foi inventariado, não extraído nem executado.
- Não houve instalação de GDAL, QGIS, GeoPandas, GeoAI, Colab ou dependências de
  terceiros para esta adaptação.
- A licença CC BY 4.0 exige atribuição, link para a licença, indicação de
  alterações e ausência de sugestão de endosso; ver
  `docs/auditoria-fontes-licenca.md`.
- A especialização registra capacidade e gates locais. Ela não prova precisão
  cartográfica, correção de modelo, adequação normativa ou resultado científico
  para qualquer conjunto de dados.
- Equivalência de nomenclatura não implica execução de inferência por outro
  agente; registro/atribuição no Blackboard não é conclusão executada.

## Estado de verificação

- RED R1334 registrado com 7 falhas; GREEN posterior com `7 passed` em 0,60 s,
  ambos por execução local de pytest.
- Correção de REFACTOR: tags void (`meta`, `hr`) deixaram de encerrar prematuramente
  blocos; regressão cobre título duplicado e vazamento de comentários.
- CLI executada sobre `source/course.html`: `course.md` com 91.993 bytes e
  `source_audit.json` com 408 URLs, 80 únicas, 52 domínios, 2 DOIs, 2 rastreadores
  e 2 URLs `http://`.
- Metadados dos dois DOIs consultados diretamente na API Crossref; títulos e anos
  registrados em `docs/auditoria-fontes-licenca.md` sem inferência adicional.
- `.venv/bin/python -m marceloclaro.cli doctor`: 22 verificações, 16 `pass`,
  6 `warn`, 0 `fail`.
- `python3` do sistema não possui `whoosh`; o diagnóstico foi executado com o
  interpretador `.venv/bin/python`.
- R1335: `8 passed` em 7,93 s; perfil `managed-v1` validado, somente leitura, com
  `definition_validated: true` e `executed: false`. O par formal do `TDDHistory`
  não foi aceito porque as fases RED falharam por importação/coleta, e não por
  asserção; nenhum par verificado é alegado.
- O inventário MCP confirma o perfil gerenciado. A instância de Blackboard já
  carregada no servidor MCP não refletiu o novo cartão; o registro local e a
  presença em `opencode.json` foram confirmados pelos testes.
- Nenhum resultado foi enviado a revisão externa, publicado ou apresentado como
  nota, Qualis, aceite ou aprovação.
