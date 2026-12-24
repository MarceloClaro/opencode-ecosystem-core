# AGENTS.md — OpenCode Ecosystem Core (Orquestrador MarceloClaro)

Este repositório é operado no **OpenCode CLI** sob a arquitetura metacognitiva **OpenCode Ecosystem Core** com **MarceloClaro (`marceloclaro`)** como orquestrador primário.

## 1. Idioma e Rigor Operacional
- **Idioma padrão:** Português Brasileiro formal (`pt-BR`), objetivo e verificável.
- **Metodologia obrigatória:** SDD (Spec-Driven Development) + TDD (Test-Driven Development) + gates fail-closed.
- **Zero invenção:** Nunca inventar métricas, citações, resultados de testes, arquivos ou status de execução.
- **Alterações não destrutivas:** Ao atualizar `opencode.json`, agentes ou servidores MCP, preservar todos os MCPs e provedores já instalados pelo usuário e manter backup `.bak`.

## 2. Protocolo Metacognitivo (MetaBus + Blackboard A2A)
1. **Perceber:** Antes de iniciar tarefas complexas, consultar memória metacognitiva e eventos via MCP `metacognitive-interconnect` (`mci_perceive` / `mci_metabus_status`).
2. **Rotear por domínio:** Usar `mci_route_domain` (ou `python3 -m marceloclaro.mcp_domain_router --task "..."`) para identificar domínios, agentes especialistas, capacidades A2A e MCPs exatos.
3. **Delegar e executar:** Formalizar SPEC mínima, delegar a subagentes roteáveis (nunca a utilitários de documentação como `README`, `TEMPLATE_HANDOFF` ou `DISPATCHER_ATIVACAO`) e validar com testes reais (`pytest`).
4. **Refletir:** Ao concluir, registrar lições aprendidas com `mci_record_reflection`.

## 3. Perfis de Domínio Integrados (Agentes + MCPs)
| Perfil | Domínio | MCPs Principais |
|---|---|---|
| `core` | Núcleo Metacognitivo | `metacognitive-interconnect`, `antigravity-bridge`, `filesystem`, `fetch`, `opencode_console`, `sequential-thinking` |
| `quantum` | Pesquisa Quântica & Modelagem Molecular | `polymath-labs-mcp`, `scientific-data`, `arxiv-mcp`, `colab-mcp`, `oa-resolver`, `latexmk-mcp` |
| `video` | Edição de Vídeos & Audiovisual | `editor-local`, `dubbing-local`, `tiangong-hdr`, `remotion-audit`, `storage-operator` |
| `geoprocessing` | Geoprocessamento & Geociências | `gis-analysis`, `geoscience-data`, `ibge-br`, `duckdb-analytics`, `scientific-data` |
| `notebooklm_colab` | NotebookLM & Google Colab | `colab-mcp`, `gemini-mcp`, `markitdown`, `storage-operator`, `desktop-operator` |
| `science_maswos` | Pesquisa Científica & MASWOS | `artigo-academico-mcp`, `arxiv-mcp`, `biomcp`, `oa-resolver`, `latexmk-mcp`, `scientific-data`, `duckdb-analytics` |
| `education_br` | Educação BR, BNCC & SPAECE | `bncc`, `caed-spaece-data`, `educacao-legislacao`, `ibge-br` |
| `engineering_rea` | Engenharia de Software, REA & Deploy | `rea`, `scanners-mcp`, `serena-core`, `web-deploy-mcp`, `pypi-search`, `ecosystem-network`, `colibri-mcp`, `litert-lm` |

> **Higiene de contexto:** `burp` e `github-core` permanecem desativados por padrão (`enabled: false`) até solicitação explícita. Use `/mcp-profile <perfil>` para reduzir uso de contexto em sessões longas ou `/mcp-profile all_healthy` para reativar todos os servidores saudáveis.

## 4. Comandos Slash Disponíveis no OpenCode CLI
- `/doctor` — Auditoria completa de integração (AGENTS.md, opencode.json, prompts, MCPs, MetaBus).
- `/route-mcp <tarefa>` — Detecta domínios, agentes e MCPs recomendados para a tarefa.
- `/mcp-profile <perfil>` — Mostra ou aplica perfil de MCPs (`quantum`, `video`, `geoprocessing`, `notebooklm_colab`, `science_maswos`, `education_br`, `engineering_rea`, `all_healthy`).
- `/metabus` — Estado atual do MetaBus e da memória metacognitiva.
- `/cost-route <tarefa>` — Orquestra o modelo ideal por custo de tokens, profundidade (`shallow|medium|deep|frontier`) e qualidade, com cadeias separadas de fallback pago e gratuito (`--mode free_only|free_first|balanced|quality_first|paid_only`).
- `/fallback-status` — Exibe saúde dos provedores, cooldowns exponenciais ativos (429 / `usage limit reached`) e modos de orçamento.
- `/route <domínio>` — Roteia modelo/provedor ideal por perfil de domínio.
- `/diagnose <arquivo>` — Executa os 5 scanners diagnósticos.
- `/maswos <tópico>` — Executa o pipeline acadêmico MASWOS.
- `/reason <consulta>` — Raciocínio formal/simbólico.
- `/sdd` e `/tdd <caminho>` — Cobertura SDD e execução de testes `pytest`.

## 5. Orquestração de Custos de Tokens, Profundidade e Fallbacks (Free & Pago)
- **Profundidade vs. Tier:**
  - `shallow` (triagem, títulos, formatação, JSON): usa `free`/`fast` (`deepseek-v3`, `deepseek-v4-flash`, `gemini-2.5-flash-free`) + `small_model` em segundo plano.
  - `medium` (implementação padrão, scripts, edição): `fast`/`standard` (`kimi-k2.6`, `qwen3.7-plus`, `deepseek-v4-flash`).
  - `deep` (arquitetura, SIG, vídeo, engenharia reversa, Colab): `premium` (`kimi-k2.7-code`, `deepseek-v4-pro`, `claude-sonnet-4.6`).
  - `frontier` (provas formais, VQE/quântica, MASWOS Qualis A1, parecer jurídico): `frontier` (`claude-opus-4`, `gemini-2.5-pro`, `gpt-5.5`) com fallback cross-provider pago e rede de segurança `free` (`deepseek-r2`, `gemini-2.5-flash-free`, `openrouter/free`).
- **Guarda fail-closed (GitHub `anomalyco/opencode#63958`):** No modo `free_only` (ou `free_first --no-paid-fallback`), o roteador **nunca** escala silenciosamente para modelos pagos quando uma cota gratuita atinge HTTP 429.
- **Ambiente Python (WSL2 / Linux):** Priorizar sempre `./.venv/bin/python` quando presente no repositório; usar `python3` apenas como fallback.

## 6. Pesquisador Universal de Mitigação de Gaps, Provas Lean 4 e Estatística
- **Motor:** `academic/universal_gap_solver.py` (comandos `/gap-solve <proposta>` e `/lean-check <propriedade>`).
- **Fluxo obrigatório para temas e manuscritos de alto impacto (Nature, Science, Cell, PRL, NeurIPS, QST/IOP, Qualis A1):**
  1. **Mineração de gaps:** classificar e pontuar gaps (`methodological`, `theoretical`, `empirical_replication`, `scalability_cost`, `causal_confounding`, `formal_verification`, `cross_domain_transfer`).
  2. **Correlação cross-domain (convencional ↔ não convencional):** cruzar soluções ortogonais (transporte ótimo/Wasserstein, homologia persistente/TDA, redes de tensores, controle de Lyapunov, geometria da informação, teoria de tipos/Lean 4) sempre com **falsificador explícito**.
  3. **Prova & contra-prova:** gerar e verificar teoremas em **Lean 4** (fail-closed: `lean4_verified` apenas se o binário `lean` retornar exit code 0; caso contrário `lean4_generated_unverified` com SHA-256) e rodar busca adversarial de contraexemplos (`run_counterproof_search`).
  4. **Validação cruzada e estatística rigorosa:** exigir K-Fold OOF (`RMSE`, `MAE`, `R²`), IC Bootstrap 95%, teste de permutação + Hedges' `g`, meta-análise DerSimonian-Laird (`Q`, `I²`, `τ²`), correção Benjamini-Hochberg (FDR) e sensibilidade causal (`E-value`), mantendo `automatic_conclusion_allowed: false`.
