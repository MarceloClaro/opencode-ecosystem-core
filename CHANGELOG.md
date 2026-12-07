# Changelog

Todas as mudanças notáveis no **OpenCode Ecosystem Core** serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/), e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [Não lançado] - 2026-12-03

### Adicionado
- **Framework científico local (SPEC-935-R1430; ciclos R1434–R1435)**: pacote `marceloclaro.science` 0.1.0 (GeoTIFF, FITS/WCS, SBDB e corpo orbital), CLI `status|verify|geotiff|fits|sbdb` e três artefatos reais em `data/science_framework/` com manifesto, SHA-256, créditos e limites. Engenharia local: sem PDS4, SPICE, efeméride independente ou validação científica externa.
- **Geoespaço (R1334–R1344)**: capacidade geoespacial persistente, mapa topográfico com DEM Terrarium e série/mapas NDVI de Crateús–CE.
- **Voz e memória (R1371–R1429)**: ponte de voz WSL2, plugin Piper para o TUI V2, briefing/dossiê/modo aula, explicador local, memória declarativa do usuário (`UNVERIFIED`, R1424) e skill de artigo de alto impacto (R1425).
- **Outras frentes**: dublagem PT-BR governada (R1370), REA (R1294, R1326 `rea-video`, R1426), túnel MCP (R1275), atenção multiagente (R1276) e câmeras MediaMTX (R1329–R1333).
- **Guia `docs/CLAUDE_CODE_CLI_CORE.md`**: instalação, login, executor de leitura e limites do Claude Code CLI no Core.
- **Vídeo de apresentação do Core (SPEC-935-R1437)**: piloto `pilots/r1437-core-apresentacao/` com roteiro de 28 cenas em PT-BR, ledger `claims.json`, narração sintética local (Piper), renderizador próprio em Pillow + FFmpeg, testes C1–C8 e manifesto com SHA-256. Não publicado; revisão humana pendente.

### Corrigido
- `.gitignore`: a exceção para `data/science_framework/` é ancorada em `/data/`; sem a âncora, `!data/` reabria todo diretório `data/` aninhado (por exemplo, `external/claude-bughunter-snapshot/cbh/data`).
- `.gitattributes`: artefatos científicos com SHA-256 sem conversão de fim de linha; FITS e GeoTIFF como binários.
- CLI de ciência: dependências importadas sob demanda; `status` roda no `.venv` mínimo, `verify` conclui com `failed` (saída 1) e as demais operações com `error` (saída 2).
- Documentação de estado: R1275, R1276, R1327 e R1334 tinham sido descritas como não implementadas a partir do `status` do front-matter, e o piloto de três domínios como em aberto; os testes passam e os artefatos existem fora do Git (ver `docs/ESTADO_ATUAL_CORE_R1430.md`).

### Documentado
- `README.md`, `docs/README.md`, `ARCHITECTURE.md`, `MANUAL.md`, `CLAUDE.md`, `PROGRESS.md` e instaladores atualizados para o retrato de 03/12/2026 (**341 agentes, 27 MCPs, 40 comandos e 22 checks**); novo `docs/ESTADO_ATUAL_CORE_R1430.md` com evidência de testes e limites.
- Notas sobre o empacotamento npm do Claude Code CLI em `installer/README.md` e `installer/ONECLICK.md`.

### Verificação
- Em checkout isolado (worktree descartável de `HEAD` e HOME descartável), 34 de 83 arquivos de teste das specs R1275–R1430 passam (213 testes); 16 dos que falharam passam fora dele (15 no ambiente real do Core e R1430 no ambiente científico) e 32 (cadeia RNA/TEA e artigo de Crateús) não foram reexecutados.
- R1393: 3 de 5 testes comparam hashes e PID do instante da captura com o estado atual e falham.
- Testes ligados aos documentos (64 arquivos): os 17 com falhas têm IDs idênticos em `HEAD` pristino e com as edições (0 regressões); as falhas restantes já existiam e não foram investigadas, exceto R448 (`100%` em atributos HTML do README) e R453 (7 arquivos com formatos de token, não verificados como credenciais).
- Pendências conhecidas: o instalador verificado deixa o `claude` como *stub* na 2.1.336 (`--ignore-scripts --offline`); o caminho orquestrado do Claude não foi exercitado.

## [Não lançado] - 2026-11-12

### Adicionado
- **Proxy local do `opencode_console` (SPEC-935-R1110)**: `scripts/opencode_console_proxy.py` lê o token de membro da integração `opencode` no banco local e injeta `Authorization` no transporte Streamable HTTP, sem gravar segredo no `opencode.json`. Unit systemd `--user` em `~/.config/systemd/user/opencode-console-proxy.service`, 13 testes herméticos e `mcp list` conectado com 11 ferramentas.
- **Diagnóstico upstream do `opencode_console` (R1110 / issue #59806)**: `scripts/opencode_console_eligibility.py` compara a elegibilidade do token de membro (`eligible=true`) e do token OAuth do MCP (`eligible=false`) sem expor tokens, e-mail ou IDs; dossiê em `docs/upstream/opencode-59806-mcp-eligibility.md`; comentário publicado em [issuecomment-6835517254](https://github.com/anomalyco/opencode/issues/59806#issuecomment-6835517254); PR aberto em [anomalyco/opencode#63608](https://github.com/anomalyco/opencode/pull/63608).
- **MCP Tiangong local (SPEC-935-R1089-MCP)**: servidor stdio `integrations/tiangong_mcp.py`, com `tiangong_catalog`, `hdr_handler`, `rsir_handler` e `vrp_handler`; PNG 8 bits sem Pillow, vetor 784, comparação L1/L2/cosseno e CVRP clássico. `recognize`, `analyze`, `classify` e `upload` retornam `unavailable`, sem dígito, rótulo ou confiança fabricados. Entrada `tiangong-hdr` no gerador e em `opencode.json`.
- **Skill Tiangong publicada (R1108)**: `.opencode/skills/tiangong-harness/{HDR,RSIR,VRP}` agora contém `SKILL.md`, `skill.py` que delega ao MCP e testes próprios; os stubs que simulavam resultados foram substituídos por contrato honesto.
- **Agentes Tiangong**: três cartões em `agents/catalog/tiangong/` com evidência REA, hashes e limites.
- **Autonomia e métricas (SPEC-935-R1103–R1107)**: dossiê `docs/research/iit-autonomia-r1103/` com 12 fontes e 11 lacunas; correções P0 em `mci/iiit_metrics.py` e `mci/__main__.py`; harness `benchmarks/autonomy_harness.py` com tarefas reservadas; `EcosystemRunAdapter` e `OpenCodeCliAdapter`.
- **MCP Colibri recuperado (SPEC-935-R1088)**: comando migrado para `python -m integrations.colibri.colibri_mcp_server`, validação JSON-RPC antes do provedor e entrada `colab-mcp`.
- **Skills MindSpore**: `skills/mindspore-config/` e `.opencode/skills/mindspore-summary/` para parsing, validação e resumo de configurações JSON.
- **Checkpoint automático (SPEC-935-R1109)**: `scripts/autocommit_push.sh`, hook `post-commit` e timer systemd `--user` de 2 minutos; commit e push automáticos, com PAT lido de arquivo `600` via `GIT_ASKPASS`, guarda de 50 MB e log fora do repositório. Push real validado em 2026-11-12 (`6bb51e9` e `26c450e` em `origin/main`).

### Corrigido
- `federation/activated.json` restaurado como JSON válido (`federation-activated-mcp/v2`) após ter sido sobrescrito por Markdown; `federation/activation.md` reflete o smoke real do `playwright`.
- `evolution/cycles.json` limpo de entradas de teste (`R-test-001`, `R1102-iit-003/004/005`); permanece apenas o ciclo `R1108`.
- 13 testes obsoletos do Colibri em `tests/test_r660_mcp_validation.py` alinhados à API JSON-RPC atual; validação de `prompt`, `max_tokens`, `temperature` e `messages` ocorre antes do provedor.
- `integrations/harness_federation/artifact.py` e `harvest.py` passam a reconhecer licença declarada em `metadata.license`; o gate `harness emit --require-license` deixou de recusar 9 skills legítimas.
- `tests/test_r394_opencode_cli_commands_real_execution.py` envia `argv` explícito para `/federacao` e deixa de tratar a ausência de subcomando como falha do produto.
- `tests/test_r652_awesome_mcp.py` aceita o binário local versionado e o fallback `npx`.
- `.gitignore` bloqueia o pacote externo `educacao_quantica_bohm-*` (177 MB) e o staging `.skills/`/`.specs/`.

### Documentado
- `README.md`, `docs/README.md`, `ARCHITECTURE.md`, `MANUAL.md`, `CLAUDE.md`, `PROGRESS.md` e instaladores sincronizados para **337 agentes, 32 MCPs, 39 comandos e 22 checks**.
- `PROGRESS.md` recebeu o checkpoint R1088–R1109 e `CHANGELOG.md` registra a rodada.

### Verificação
- `pytest tests/test_r1088_mcp_recovery.py tests/test_r1089_tiangong_mcp.py tests/test_r1103_iit_research.py tests/test_r1104_iit_metrics_p0.py tests/test_r1105_autonomy_harness.py tests/test_r1106_ecosystem_adapter.py tests/test_r1107_opencode_cli_adapter.py` → **95 passed**.
- `pytest tests/test_r1110_opencode_console_proxy.py tests/test_r1110_opencode_console_eligibility.py` → **18 passed**; proxy real `--check` → HTTP 200 (`server=opencode_console`); `mcp list` → `opencode_console connected`; `get_context` → workspace `Default`, role `owner`; elegibilidade: membro `true`, token OAuth do MCP `false`.
- `pytest .opencode/skills/tiangong-harness/*/test_*_skill.py` → **20 passed**.
- `pytest tests/test_r660_mcp_validation.py tests/test_r1088_mcp_recovery.py` → **86 passed**.
- `pytest` da bateria final (R394, R621, R660, R1088–R1109, federação, R652 e skills Tiangong) → **322 passed** + **4 passed** R1109.
- `doctor` (`.venv/bin/python -m marceloclaro.cli doctor`) → **16 pass, 6 warn, 0 fail**.
- Limites: nenhum modelo real foi executado pelos adaptadores R1106–R1107; nenhum Φ foi calculado; nenhuma validação externa, publicação ou aceite editorial foi emitido.

## [Não lançado] - 2026-10-07

### Adicionado
- **Pesquisador polímata com rede de 16 laboratórios auditados (SPEC-935-R711–R742)**: curadoria allowlist de 21 repositórios por tipo de raciocínio, pinagem viva com hashes, federação por classes de frescor, intenções com decisão humana nominal, readiness, inventário, minuta, pareceres, vigia de frescor e dossiê — `integrations/polymath_*`, 3 agentes de catálogo (46–48), skill `pesquisador-polimata-labs`, MCP `polymath-labs-mcp` (8 ferramentas, 15 MCPs no `opencode.json`), rede em `workbench/rede_polimata` (16 federados no escopo polímata, fora do harness R621).
- **CI segregado por escopos** (`.github/workflows/ci-escopos.yml`): gates verdes obrigatórios (polímata, núcleo científico, config) e quarentena informativa das frentes com donos.
- **Custódia durável**: clones em `/home/marceloclaro/polymath_clones` (REMAP + shas) e cadeias em `workbench/polymath/cadeias` com manifesto.

### Corrigido
- Catálogo 242→248/248 (`?` em YAML inline de 6 agentes); contrato de 5s do `doctor` (teto no enriquecimento de versões); docs sincronizados (248 agentes, 15 MCPs); capítulo do catálogo regenerado (`gen_mod10.py`); `nlm` pinado em `requirements-dev.txt`; biblioteca reindexada.

### Documentado
- `README.md`, `MANUAL.md`, `ARCHITECTURE.md` e installers com contagens operacionais de 2026-10-07 e seção de integridade operacional.

## [3.9.0] - 2026-08-23

### Adicionado
- **Investigação Clínica por Grafos Bayesianos, Teoria dos Jogos & Evidências Reais (SPEC-935-R446)**:
  - `integrations/medical/evidence_grounding.py`: Biblioteca de diretrizes com DOIs, PMIDs e classificações Oxford CEBM / GRADE (*European Heart Journal*, *The Lancet*, *Kidney International*, *Arthritis & Rheumatology*, *Critical Care Medicine*).
  - `integrations/medical/clinical_game_theory.py`: Modelagem por grafos de decisão bayesiana (probabilidades pré/pós-teste via nomograma de Fagan), redução de Entropia de Shannon para ganho de informação propedêutico, e matriz de payoff com Critério Minimax Regret de Savage (1951) blindando contra subdiagnóstico de emergências fatais.
  - `integrations/medical/clinical_verifier.py`: Verificador formal de contraindicações e interações via Z3 SMT Solver ($eGFR < 30$, gestação, alergias, risco hemorrágico) e gatilhos de interrupção imediata para SAMU 192 / UPA.
  - `integrations/medical/clinical_orchestrator_bridge.py`: Formatação canônica YAML no schema `resposta_medico_virtual_supremo` em 7 etapas (análise de emergência, frase clínica, grafo de decisão, matriz minimax, verificação de segurança, plano de ação e referências).
  - `marceloclaro/cli.py`: Subcomando CLI `python3 -m marceloclaro.cli clinical "<queixa>" [--mode professional_cds|patient_education]`.
  - `marceloclaro/doctor.py`: Check 19 `clinical_game_theory_engine` elevando o diagnóstico estrutural para **19/19 checks**.
- **AlphaGeometry & Método Algébrico de Wu (SPEC-935-R445)**: Demonstração geométrica neuro-simbólica combinando Base Dedutiva (*DD*) e anulação de polinômios de Wu com SymPy, gerando diagramas TikZ/SVG.
- **Auto-Formalizador Bidirecional Lean 4 (SPEC-935-R445)**: Tradução bidirecional (Linguagem Natural $\leftrightarrow$ Lean 4 / Mathlib) com validação cruzada tripla e explicação didática em português formal.
- **Ponte e Verificador Lean 4 & E-Graph (SPEC-935-R444)**: Compilação machine-checked de scripts Lean 4 e motor de saturação de termos *Egglog* com fechamento por congruência.
- **OpenCode AlphaProof, Deep Think & Solucionador Erdős-1051 (SPEC-935-R443)**: Busca em árvore de provas, alocação de Test-Time Compute com Grading Head DeepMind (0-7), e demonstração formal de irracionalidade de séries hiper-convergentes.
- **Padrão Canônico Microsoft APM (SPEC-935-R440)**: Manifesto `apm.yml`, lockfile SHA-256 de 222 primitivas e auditoria estrita contra ataques Trojan Source.
- **Amplificação Cognitiva para Modelos Free via DeepSeek Harness (SPEC-935-R441)**: CoT estruturado `<think>`, RAG Whoosh3 local a custo zero e Chain of Verification para `ox-alpha-free` e modelos on-device.

### Documentado
- `README.md`: Inserido Ato XX, diagrama Mermaid de atuação clínica, matriz Minimax Regret, exemplos de CLI, e métricas atualizadas para 264 ciclos evolutivos, 3.483 testes e 110 specs formais.

## [2.5.0] - 2026-08-03

### Adicionado
- **Motor de Validação Empírica Rigorosa (SPEC-935-R370)**: `mci/rigorous_validation.py` — computa estatística a partir de dados brutos (não só valida números já fornecidos): contraprova por permutação (seed fixo, determinística), duas lentes independentes (Welch-t + Mann-Whitney), validação cruzada k-fold genérica, validade convergente, e gate real no R103 (`OrchestratorReviewer.verify_statistical_claim()`).
- **Triangulação Multidisciplinar (SPEC-935-R371)**: `mci/multidisciplinary_triangulation.py` — uma alegação só é `triangulated=True` com ≥2 domínios independentes concordantes **e** nenhum domínio contestando (contestação de qualquer domínio bloqueia, nunca resolvida por maioria de votos); gate real no R103.
- **Protocolo de Pré-registro (SPEC-935-R372)**: `mci/preregistration_protocol.py` — `register_protocol()`/`verify_protocol()`; corrige um overclaim real em `mci/experiment_designer.py` (`pre_registered` defaultava para `True` sem qualquer verificação).
- **Enriquecimento do Catálogo MASWOS (SPEC-935-R380)**: 46 agent cards (00–53) com `description` placeholder e corpo apontando para caminho externo inexistente substituídos por conteúdo real (missão, entradas, saídas, workflow) portado de repositório-fonte confirmado, nunca fabricado.
- **Integração do Gate de Rigor ao Pipeline Principal (SPEC-935-R381)**: `scientific_discovery_pipeline()` agora chama de verdade `audit_scientific_manuscript()` (R369) sobre as seções reais compostas pelo R105 — antes uma função de biblioteca testada mas sem chamador. Novo estágio consultivo `stages["r381"]` (nunca bloqueia) e resumo `result["manuscript_rigor_gate"]`. R370–R372 permanecem deliberadamente opt-in (exigem dados brutos do chamador).

### Corrigido
- **Validação fim-a-fim com manuscrito real (SPEC-935-R373)**: os gates R369–R372 rodados sobre um manuscrito USP real revelaram e corrigiram 2 problemas genuínos — falso positivo de novidade em `production_scaffolds.py` ("primeiras diferenças" disparava `UNSUPPORTED_NOVELTY_CLAIM`) e gap de significância estatística para manuscritos que só reportam resumo (r, p, n), fechado com `pearson_naive_significance()` + `crosscheck_reported_correlation()` assimétrico.
- **Colisão de nomenclatura no R381**: a chave de estágio inicial (`r106_rigor`) colidia com `specs/SPEC-935-R106.md` (CI/CD Pipeline + Quality Gates, spec real não relacionado); renomeada para `r381`.

### Documentado
- README.md: novo Ato VII (rigor estatístico + unificação real do pipeline), nova Seção 15 (integração R381), diagrama de arquitetura completo com a aresta real `Composer → ProductionScaffolds` (antes ausente), números atualizados (198 ciclos, 2.695 testes, 222 specs, 129/205 agentes com episteme).

## [2.4.0] - 2026-08-02

### Adicionado
- **Camada Epistêmica de Roteamento (SPEC-935-R363)**: `transformer/episteme.py` com 6 regimes epistemológicos, léxico determinístico pt/en, matriz de afinidade e inferência que nunca chuta; `SkillHandbook.match()` aplica afinidade tarefa↔agente como peso brando (±10% máx., fail-open); frontmatter opcional `episteme:` nos agent cards.
- **Guardas de Tradução Cultural (SPEC-935-R364/R365/R366)** — os três agentes que eram só interface no R359:
  - `translation/terminology_graph.py`: grafo terminológico trilíngue versionado, idempotente, com aprovação humana obrigatória por termo, detecção de `TERM_CONFLICT`/`SYMBOL_DRIFT` e gate de release fail-closed;
  - `translation/author_voice.py`: perfil de voz autoral contratual (preserve/gloss/adapt, modernismos proibidos) com `VOICE_SHIFT`/`ANACHRONISM`/`REGISTER_SHIFT`;
  - `translation/back_translation.py`: 6 verificações determinísticas de retrotradução; nunca aprova equivalência.
- **Benchmark Cultural Medido (SPEC-935-R367)**: corpus interno rotulado de 18 casos (com limitações conhecidas deliberadas) + runner determinístico; resultado datado: precisão micro 1.00, recall micro 0.86; relatórios versionados com disclaimer de não-validação-externa.
- **Cobertura Epistêmica (SPEC-935-R368)**: léxico ampliado em 2 rodadas curadas (32%→65% do catálogo de 205 agentes), invariante de sinais disjuntos, `catalog_episteme_coverage()` e 12º check do doctor (`episteme_coverage`).
- **Andaimes de Raciocínio Produtivo (SPEC-935-R369)**: `reasoning/production_scaffolds.py` — 8 movimentos científicos auditáveis com `engine_hints` (SPEC-917/ARCHE), auditoria de novidade (`UNSUPPORTED_NOVELTY_CLAIM` sem citação/comparação na mesma frase), plano literário contratual (voz/conflito/símbolos/estranhamento), relatório medido de distintividade (22 clichês pt) e `select_scaffold()` via episteme.
- 122 testes novos (TDD estrito, RED verificado antes de cada implementação).

### Corrigido
- **Higiene SDD**: 6 specs (R264–R266, R277–R279) apontavam para "validações inline" ou arquivos de teste que nunca existiram no git; agora referenciam testes de regressão reais dos entregáveis (`test_sdd_tdd` de volta a 12/12).
- 15 diretórios `mci_test_state_*` órfãos removidos e ignorados no `.gitignore`.

### Documentado
- Falhas pré-existentes da frente literária (R272–R276) confirmadas também no HEAD e registradas como pendência nominal em `PROGRESS.md` (não corrigidas às cegas para não misturar frentes).

## [2.3.0] - 2026-07-08

### Adicionado
- **Inteligência Jurídica Integrada (SPEC-921 → SPEC-928)**:
  - Novo subsistema `legal/` com raciocínio jurídico brasileiro, integração Datajud, agentes AuxJuris, knowledge base com RAG por keywords, sumarização jurídica e especialização por 7 ramos do direito.
  - Novo `scanners/legal_impact_scanner.py` com avaliação de impacto jurídico e ganho metacognitivo jurídico.
  - Nova suíte de benchmarks jurídicos por ramo em `legal/benchmarks.py` com tiers conservadores (`base`, `specialist`, `specialist_advanced`, `phd_candidate`, `phd_validated`).
  - Nova aba `⚖️ Jurídico` na interface Streamlit para operação dedicada do scanner jurídico.
  - Novos Agent Cards jurídicos em `agents/catalog/` e roteamento por domínio em `legal/specializations.py`.
- **Knowledge Bases Segmentadas por Ramo Jurídico (SPEC-931)**:
  - Base de conhecimento segmentada nos 7 ramos do direito (penal, trabalhista, tributário, empresarial, administrativo, ambiental, digital/LGPD).
  - Roteamento automático por domínio e seleção manual/automática na webapp.
- **Integração Webapp com Knowledge Bases (SPEC-932)**:
  - Aba jurídica exibe base de conhecimento ativa, switch manual de ramo e preview de estatutos/principles/keywords.
- **Refinamento Jurídico via MetaBus (SPEC-933)**:
  - Ciclo de refinamento contínuo: busca → recuperação → síntese → atualização de confiança no MetaBus.
- **Orquestração Transversal no MetaBus (SPEC-934)**:
  - OQS, VSEE, EGS, RAG, Superhuman Suite, MiroFish, Game Theory, Publishing, Research e SDD publicam eventos de subsistema no MetaBus.
  - MetaBus com `publish_subsystem_event`, `search_memory`, `update_topic_confidence`, `upser_semantic_topic`.
  - Eventos de raciocínio, predição MiroFish, Nash equilibria, produção científica e ciclo SDD rastreáveis.
- **Universidade Sintética Transversal (SPEC-935)**:
  - Novo subsistema `synthetic_university/` com 10 faculdades (humanas, sociais, engenharia, letras, história, quântica, exatas, estatística, programação, interdisciplinar).
  - Motor combinatorial MiroFish-powered que testa 10.000+ combinações de conceitos entre faculdades.
  - Correlator Interdisciplinar que descobre e classifica correlações (causal, analógica, emergente, dialética, etc.).
  - Gerador de Teses PhD-level com 5 níveis acadêmicos (especulação → hipótese → teoria → paradigma → descoberta).
  - Grafo de Conhecimento da universidade com nós e arestas navegáveis.
  - 40+ professores especialistas distribuídos por todas as faculdades.
  - Currículo base com 20+ disciplinas gerado automaticamente.
  - Integração com MetaBus (eventos `synthetic_university.*`) e orquestrador (`orchestrator.synthetic_university()`).
  - 59 novos testes TDD (total: 422 passed).

### Modificado
- **README / ARCHITECTURE / diagram.mmd** sincronizados com a expansão jurídica, transversal e universitária completa.
- **Mapas do ecossistema** regenerados com a nova camada `synthetic_university` (10 faculdades, 40+ professores, motor combinatorial).
- **Orquestrador MarceloClaro** estendido com método `synthetic_university()`.
- **Evolução** registrada nos ciclos `R56` a `R68`.

### Validação
- Full test suite: `pytest tests -q` → 422 passed, 2 skipped.

## [2.2.0] - 2026-07-08

### Adicionado
- **Metacognitive Superhuman Refinement Suite (SPEC-920)**:
  - Novo `mci/metacognitive_evaluator.py` com `MetacognitiveTrace`, `MetacognitiveEvaluator`, `MetacognitiveBenchmarkSuite`, `classify_metacognitive_tier()` e `run_metacognitive_superhuman_suite()`.
  - Avaliação das dimensões `awareness`, `reflection`, `adaptation`, `memory_quality`, `error_causality` e `epistemic_humility`.
  - Política conservadora: `metacognitive_superhuman_verified` exige `external_validation=True`.
  - Nova suíte `tests/test_metacognitive_superhuman.py` com 8 testes RED→GREEN.

### Validação
- `pytest tests/test_metacognitive_superhuman.py -q` → 8 passed.
- `pytest tests -q` → 263 passed, 2 skipped, 1 warning.

## [2.1.0] - 2026-07-08

### Adicionado
- **Scientific RAG (SPEC-919)**:
  - Novo pacote `rag/` com `ScientificDocument`, `ScientificRAG`, `RetrievedEvidence` e `GroundingEvaluator`.
  - Recuperação híbrida lexical + semantic-lite, chunking citável, reranking científico e citações auditáveis (`Autor (Ano), doc_id#chunk`).
  - Política epistêmica conservadora: abstenção automática quando não há evidência suficiente.
- **Scientific Superhuman Benchmark Suite (SPEC-918)**:
  - Novo `benchmarks/scientific_reasoning/superhuman_suite.py` com `readiness_score` (0–100) e tiers `base`, `research_grade`, `superhuman_candidate`, `superhuman_verified`.
  - `superhuman_verified` exige `external_validation=True`, impedindo claim exagerado sem validação externa.
- **Testes TDD**:
  - Nova suíte `tests/test_scientific_rag_superhuman.py` cobrindo recuperação RAG, citações, abstenção, grounding e readiness superhuman.

### Modificado
- **Benchmarks científicos existentes** agora avaliam `pipeline_fn` quando fornecido; pipelines incorretos deixam de passar automaticamente.
- **Documentação** atualizada em `README.md`, `ARCHITECTURE.md` e `RELEASE_NOTES.md` para refletir RAG científico, readiness conservador e 255 testes operacionais.
- **EvolutionRegistry** atualizado com o ciclo `R55`.

### Validação
- `pytest tests/test_scientific_rag_superhuman.py -q` → 8 passed.
- `pytest tests -q` → 255 passed, 2 skipped, 1 warning.

## [1.0.2] - 2026-07-05

### Adicionado
- **Pipeline Científico com Governança (OQS + MCI + VSEE + EGS)**:
  - Adicionado suporte a schemas JSON formais em `/schemas` para validação de dados em todas as etapas: [optimal_question.schema.json](file:///home/marceloclaro/opencode-ecosystem-core/schemas/optimal_question.schema.json), [vector_execution_decision.schema.json](file:///home/marceloclaro/opencode-ecosystem-core/schemas/vector_execution_decision.schema.json), [ethical_assessment.schema.json](file:///home/marceloclaro/opencode-ecosystem-core/schemas/ethical_assessment.schema.json) e [scientific_claim.schema.json](file:///home/marceloclaro/opencode-ecosystem-core/schemas/scientific_claim.schema.json).
  - Implementado o módulo **OQS (Optimal Question Scanner)** (`mci/oqs/`) que avalia o poder de convergência de perguntas candidatas, mapeando lacunas conceituais e ambiguidades.
  - Implementado o **VSEE (Vector Shortcut Execution Engine)** (`mci/vsee/`) para desviar execuções custosas para caminhos vetoriais otimizados pré-validados com fallback automático.
  - Implementado o **EGS (Ethical Governance Scanner)** (`mci/egs/`) integrado ao TDD para triar a conformidade ética e aplicar hard-blocks em saídas sensíveis.
  - Integrado o fluxo científico na classe `MarceloClaroOrchestrator` (`marceloclaro/orchestrator.py`) com o método `run_scientific_governance()`, gerando relatórios em LaTeX e gravando as reflexões na memória global (`metabus`).
  - Adicionado o executável de lote em [run_research_batch.py](file:///home/marceloclaro/opencode-ecosystem-core/research/pipelines/run_research_batch.py) e o arquivo de cenários estruturados [scenario_matrix_v1.json](file:///home/marceloclaro/opencode-ecosystem-core/research/experiments/scenario_matrix_v1.json).
  - Adicionadas suítes completas de testes automatizados unitários e de integração em [test_run_research_batch.py](file:///home/marceloclaro/opencode-ecosystem-core/tests/test_run_research_batch.py) e [test_scientific_governance_pipeline.py](file:///home/marceloclaro/opencode-ecosystem-core/tests/test_scientific_governance_pipeline.py).
- **Utilitários do Ambiente WSL**:
  - Instalados pacotes `xclip` e `wl-clipboard` no ambiente WSL via gerenciador de pacotes `apt-get` para dar suporte à integração transparente da área de trabalho compartilhada com comandos da CLI do OpenCode.

## [1.0.1] - 2026-07-05

### Adicionado
- **Atalho automático na Área de Trabalho**: `publishing/production.py` agora mantém um symlink persistente `~/Desktop/Produção Científica - OpenCode` → `producao_cientifica/`. Detecta automaticamente `Desktop`, `Área de Trabalho` ou `Escritorio` (Linux/macOS/Windows). O atalho é garantido a cada inicialização de `ScientificProduction`, sem duplicação.

### Corrigido
- **MCP `metacognitive-interconnect`**: removido código morto (`_ = blackboard`, `_ = reflexion_engine`) e import não utilizado (`reflexion_engine`) do `mci/mcp_server.py` que não tinham efeito real — os singletons já são inicializados via import.
- **Tratamento de erros no MCP server**: o `except Exception: pass` no loop `run_stdio()` suprimia silenciosamente qualquer falha de parsing JSON ou erro de runtime. Substituído por `print(..., file=sys.stderr)` com mensagens descritivas, garantindo rastreabilidade.
- **Inconsistência `antigravity-bridge`**: `integrations/opencode_cli.py` (builder) gerava `enabled: False` enquanto o `opencode.json` no disco tinha `enabled: True`. Sincronizado para `True` em ambas as fontes e JSON regenerado.

## [1.0.0] - 2026-07-05

### Adicionado
- **Tabela Comparativa de Maturidade**: adicionado comparativo detalhado no `README.md` contra AutoGen, MetaGPT, Superhuman, LangGraph, CrewAI e OpenDevin, avaliando 7 critérios arquiteturais (Roteamento, Metacognição, QA, Economia, Ciência, Enxame, Diagnóstico) com avaliações em estrelas (⭐⭐⭐⭐⭐).
- **Notebooks de Demonstração End-to-End**: 3 notebooks interativos (executados com saídas reais) em `notebooks/` demonstrando o ciclo de vida do orquestrador, pipeline acadêmico Qualis A1 completo e algoritmos de enxame/teoria dos jogos.
- **Interface Web Streamlit**: painel de controle interativo (`webapp/app.py`) com 6 abas (Dashboard, Delegação, Pesquisa Acadêmica, Enxame & Jogos, Diagnóstico, Raciocínio & Quântico) para interação visual com o orquestrador `marceloclaro`.
- **Suporte a Modelos Locais via Ollama**: integração nativa (`research/llm_client.py`) para enriquecimento de resenhas críticas e fichamentos usando modelos locais (ex: llama3.2, qwen2.5), garantindo privacidade total e custo zero, com fallback para APIs OpenAI-compatíveis.

### Modificado
- **Pesquisa Acadêmica (`research/`)**: `hub.py` e `fichamento.py` refatorados para aceitar os parâmetros `use_llm`, `llm_provider` e `llm_model`, repassando o suporte Ollama de ponta a ponta.
- **Orquestrador (`marceloclaro/orchestrator.py`)**: método `research()` atualizado para expor as opções de provedor LLM.
- **Testes Unitários**: adicionados testes offline robustos para o `LLMClient` usando mock server (`test_llm_client.py`).

### Segurança
- **Privacidade Local**: o suporte ao Ollama garante que PDFs e dados de pesquisa não sejam enviados para APIs de terceiros durante o enriquecimento das resenhas críticas, operando em `localhost:11434`.
