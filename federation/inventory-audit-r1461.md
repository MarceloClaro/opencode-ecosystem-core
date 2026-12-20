# Auditoria do inventário federado — R1461 (revisão item a item)

- Fonte: `/tmp/opencode/inventario.txt`
- SHA-256: `b026e17fcec02cc9f6b9fa8b3f4e08d1e1725a90d6c608b3e1087222589c76ac` | Bytes: 155150 | Linhas: 7783 | Blocos repetidos: 2
- Itens únicos auditados: 1940 | Regra de revisão: `R1461-item-a-item-v1`

## Contagens por seção

| Grupo | Declarado | Enumerado | Situação |
|---|---:|---:|---|
| mcp_tools | 38 | 0 | não enumerado no dump |
| agents | 104 | 104 | auditável |
| skills | 903 | 903 | auditável |
| deferred_mcp | 933 | 933 | auditável |

## Classificação final

| Categoria | Itens |
|---|---:|
| out_of_scope | 964 |
| functional_overlap | 811 |
| candidate_gap | 103 |
| already_native | 62 |

## Shortlist final de lacunas candidatas (todos os itens revisitados)

### domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente — 51 itens

| Grupo | Provedor:item | Linha | Anotação |
|---|---|---:|---|
| agents | claude-for-financial-advisors:compliance-lookup | 50 | 179 |
| agents | claude-for-financial-advisors:source-extract | 54 | 169 |
| agents | claude-for-financial-advisors:research-read | 62 | 151 |
| agents | claude-for-financial-advisors:compliance-scan | 64 | 150 |
| agents | claude-for-financial-advisors:holdings-sanity | 70 | 131 |
| agents | claude-for-financial-advisors:titling-compare | 78 | 116 |
| agents | claude-for-financial-advisors:statement-extract | 82 | 109 |
| agents | gl-reconciler:gl-reconciler | 90 | 92 |
| agents | month-end-closer:month-end-closer | 94 | 89 |
| agents | statement-auditor:statement-auditor | 98 | 82 |
| agents | valuation-reviewer:valuation-reviewer | 100 | 82 |
| skills | claude-for-financial-advisors:portfolio-rebalance-review | 375 | 19 |
| skills | claude-for-financial-advisors:estate-and-tax-brief | 401 | 17 |
| skills | claude-for-financial-advisors:prospect-intake | 417 | 16 |
| skills | claude-for-financial-advisors:post-meeting | 451 | 15 |
| skills | claude-for-financial-advisors:alts-brief | 493 | 14 |
| skills | claude-for-financial-advisors:compliance | 495 | 14 |
| skills | claude-for-financial-advisors:onboarding | 497 | 14 |
| skills | claude-for-financial-advisors:pre-meeting | 499 | 14 |
| skills | agentic-council:finance-close-checklist | 507 | 14 |
| skills | agentic-council:finance-journal-entries | 509 | 14 |
| skills | agentic-council:finance-variance-analysis | 511 | 14 |
| skills | valuation-reviewer:portfolio-monitoring | 529 | 14 |
| skills | agentic-council:finance-controls-audit | 627 | 13 |
| skills | agentic-council:finance-reconciliation | 629 | 13 |
| skills | agentic-council:finance-tax-research | 631 | 13 |
| skills | month-end-closer:variance-commentary | 641 | 13 |
| skills | valuation-reviewer:returns-analysis | 819 | 12 |
| skills | month-end-closer:accrual-schedule | 821 | 12 |
| skills | agentic-council:finance-council | 909 | 11 |
| skills | valuation-reviewer:xlsx-author | 1003 | 11 |
| skills | statement-auditor:audit-xls | 1235 | 10 |
| skills | statement-auditor:nav-tieout | 1237 | 10 |
| skills | statement-auditor:xlsx-author | 1239 | 10 |
| skills | month-end-closer:roll-forward | 1257 | 10 |
| skills | month-end-closer:xlsx-author | 1259 | 10 |
| skills | finance:financial-statements | 1377 | 10 |
| skills | valuation-reviewer:ic-memo | 1521 | 9 |
| skills | gl-reconciler:break-trace | 1529 | 9 |
| skills | gl-reconciler:xlsx-author | 1531 | 9 |
| skills | month-end-closer:audit-xls | 1539 | 9 |
| skills | finance:close-management | 1633 | 9 |
| skills | finance:journal-entry-prep | 1635 | 9 |
| skills | finance:variance-analysis | 1637 | 9 |
| skills | gl-reconciler:audit-xls | 1753 | 8 |
| skills | gl-reconciler:gl-recon | 1755 | 8 |
| skills | finance:audit-support | 1831 | 8 |
| skills | finance:journal-entry | 1833 | 8 |
| skills | finance:reconciliation | 1835 | 8 |
| skills | finance:sox-testing | 1939 | 7 |
| deferred_mcp | plugin claude-for-financial-advisors vanguard-advisor-tools · get_model_portfolios | 2670 | 672 |

### papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis — 39 itens

| Grupo | Provedor:item | Linha | Anotação |
|---|---|---:|---|
| agents | agentic-council:Comptroller | 138 | 49 |
| agents | agentic-council:Quartermaster | 140 | 49 |
| agents | agentic-council:Chair | 142 | 47 |
| agents | agentic-council:Warden | 144 | 47 |
| agents | agentic-council:Controller | 146 | 46 |
| agents | agentic-council:AE | 148 | 45 |
| agents | agentic-council:PeopleOps | 152 | 45 |
| agents | agentic-council:Tax | 154 | 45 |
| agents | agentic-council:LearnDev | 156 | 44 |
| agents | agentic-council:Treasurer | 158 | 44 |
| agents | agentic-council:Cipher | 160 | 43 |
| agents | agentic-council:FP&A | 162 | 42 |
| agents | agentic-council:Capital | 164 | 41 |
| agents | agentic-council:DEI | 166 | 41 |
| agents | agentic-council:Prover | 168 | 41 |
| agents | agentic-council:PeoplePartner | 170 | 40 |
| agents | agentic-council:Talent | 172 | 40 |
| agents | agentic-council:TotalRewards | 174 | 40 |
| agents | agentic-council:RegRep | 176 | 38 |
| agents | agentic-council:Steward | 178 | 38 |
| agents | agentic-council:Alchemist | 180 | 37 |
| agents | agentic-council:Oracle | 184 | 37 |
| agents | agentic-council:Operator | 186 | 36 |
| agents | agentic-council:SDR | 188 | 36 |
| agents | agentic-council:Craftsman | 190 | 35 |
| agents | agentic-council:Tuner | 192 | 35 |
| agents | agentic-council:Sentinel | 194 | 34 |
| agents | agentic-council:Strategist | 196 | 34 |
| agents | agentic-council:Chronicler | 198 | 33 |
| agents | agentic-council:Advocate | 200 | 32 |
| agents | agentic-council:Herald | 202 | 32 |
| agents | agentic-council:Skeptic | 204 | 32 |
| agents | agentic-council:Pathfinder | 206 | 31 |
| agents | agentic-council:Artisan | 208 | 30 |
| agents | agentic-council:Scout | 210 | 29 |
| agents | agentic-council:Guardian | 212 | 28 |
| skills | agentic-council:people-council | 911 | 11 |
| skills | agentic-council:revenue-council | 913 | 11 |
| skills | agentic-council:council | 1657 | 8 |

### Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado — 13 itens

| Grupo | Provedor:item | Linha | Anotação |
|---|---|---:|---|
| skills | firecrawl:firecrawl-developer-index | 795 | 12 |
| skills | firecrawl:firecrawl-research-index | 797 | 12 |
| skills | firecrawl:firecrawl-download | 1223 | 10 |
| skills | firecrawl:firecrawl-interact | 1225 | 10 |
| skills | firecrawl:firecrawl-monitor | 1227 | 10 |
| skills | firecrawl:firecrawl-agent | 1507 | 9 |
| skills | firecrawl:firecrawl-crawl | 1509 | 9 |
| skills | firecrawl:firecrawl-parse | 1511 | 9 |
| skills | firecrawl:firecrawl-scrape | 1513 | 9 |
| skills | firecrawl:firecrawl-search | 1515 | 9 |
| skills | firecrawl:firecrawl-map | 1735 | 8 |
| skills | firecrawl:skill-gen | 1859 | 7 |
| skills | firecrawl:firecrawl | 1895 | 7 |

## Matriz item a item

| Linha | Grupo | Item | Anotação | Categoria | Confiança | Evidência |
|---:|---|---|---|---|---|---|
| 6 | agents | hzblj-skills:animation-specialist | 893 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 8 | agents | hzblj-skills:deep-reasoner | 824 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 10 | agents | pr-review-toolkit:code-simplifier | 748 | functional_overlap | mapped | code-reviewer, ws-reviewer, security-auditor |
| 12 | agents | hzblj-skills:mobile-developer | 733 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 14 | agents | hzblj-skills:fast-worker | 729 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 16 | agents | hzblj-skills:web-developer | 704 | already_native | exact | agente web-developer |
| 18 | agents | hzblj-skills:monorepo-architect | 508 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 20 | agents | hzblj-skills:clean-code-reviewer | 502 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 22 | agents | pr-review-toolkit:silent-failure-hunter | 502 | functional_overlap | mapped | code-reviewer, ws-reviewer, security-auditor |
| 24 | agents | brand-voice:discover-brand | 499 | functional_overlap | mapped | copywriter e author-voice-guardian |
| 26 | agents | hzblj-skills:code-refactorer | 482 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 28 | agents | plugin-dev:plugin-validator | 443 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 30 | agents | plugin-dev:skill-reviewer | 430 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 32 | agents | plugin-dev:agent-creator | 427 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 34 | agents | brand-voice:content-generation | 404 | functional_overlap | mapped | copywriter e author-voice-guardian |
| 36 | agents | brand-voice:quality-assurance | 350 | functional_overlap | mapped | copywriter e author-voice-guardian |
| 38 | agents | brand-voice:conversation-analysis | 336 | functional_overlap | mapped | copywriter e author-voice-guardian |
| 40 | agents | brand-voice:document-analysis | 334 | functional_overlap | mapped | copywriter e author-voice-guardian |
| 42 | agents | pr-review-toolkit:code-reviewer | 298 | already_native | exact | agente code-reviewer |
| 44 | agents | employment-legal:leave-tracker | 217 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 46 | agents | code-modernization:version-delta-analyst | 210 | functional_overlap | mapped | reversa-* e architecture-* |
| 48 | agents | pr-review-toolkit:type-design-analyzer | 180 | functional_overlap | mapped | code-reviewer, ws-reviewer, security-auditor |
| 50 | agents | claude-for-financial-advisors:compliance-lookup | 179 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 52 | agents | commercial-legal:playbook-monitor | 173 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 54 | agents | claude-for-financial-advisors:source-extract | 169 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 56 | agents | pr-review-toolkit:pr-test-analyzer | 166 | functional_overlap | mapped | code-reviewer, ws-reviewer, security-auditor |
| 58 | agents | pr-review-toolkit:comment-analyzer | 165 | functional_overlap | mapped | code-reviewer, ws-reviewer, security-auditor |
| 60 | agents | pitch-agent:pitch-agent | 159 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 62 | agents | claude-for-financial-advisors:research-read | 151 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 64 | agents | claude-for-financial-advisors:compliance-scan | 150 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 66 | agents | ip-legal:ip-renewal-watcher | 147 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 68 | agents | code-modernization:uplift-migrator | 134 | functional_overlap | mapped | reversa-* e architecture-* |
| 70 | agents | claude-for-financial-advisors:holdings-sanity | 131 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 72 | agents | commercial-legal:renewal-watcher | 131 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 74 | agents | regulatory-legal:reg-change-monitor | 123 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 76 | agents | commercial-legal:deal-debrief | 118 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 78 | agents | claude-for-financial-advisors:titling-compare | 116 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 80 | agents | litigation-legal:docket-watcher | 115 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 82 | agents | claude-for-financial-advisors:statement-extract | 109 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 84 | agents | gc-ai:gc-ai-analyst | 97 | functional_overlap | mapped | plugin-legal e legislacao-brasileira-auditavel (jurisdição divergente) |
| 86 | agents | product-legal:launch-watcher | 96 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 88 | agents | code-modernization:legacy-analyst | 93 | functional_overlap | mapped | reversa-* e architecture-* |
| 90 | agents | gl-reconciler:gl-reconciler | 92 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 92 | agents | code-modernization:business-rules-extractor | 90 | functional_overlap | mapped | reversa-* e architecture-* |
| 94 | agents | month-end-closer:month-end-closer | 89 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 96 | agents | corporate-legal:dataroom-watcher | 84 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 98 | agents | statement-auditor:statement-auditor | 82 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 100 | agents | valuation-reviewer:valuation-reviewer | 82 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 102 | agents | agent-protocols:accessibility-specialist | 80 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 104 | agents | claude-context-optimizer:context-analyzer | 76 | functional_overlap | mapped | context-manager e context-retriever |
| 106 | agents | code-modernization:scaffolder | 76 | functional_overlap | mapped | reversa-* e architecture-* |
| 108 | agents | agent-protocols:documentation-specialist | 75 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 110 | agents | agent-protocols:performance-engineer | 74 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 112 | agents | agent-protocols:spec-analyst | 72 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 114 | agents | feature-dev:code-architect | 72 | functional_overlap | mapped | stage-orchestrator e coder |
| 116 | agents | agent-protocols:release-engineer | 71 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 118 | agents | feature-dev:code-reviewer | 70 | already_native | exact | agente code-reviewer |
| 120 | agents | code-modernization:security-auditor | 68 | already_native | exact | agente security-auditor |
| 122 | agents | agent-protocols:security-auditor | 66 | already_native | exact | agente security-auditor |
| 124 | agents | legal-builder-hub:registry-sync | 66 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 126 | agents | agent-protocols:code-reviewer | 64 | already_native | exact | agente code-reviewer |
| 128 | agents | code-modernization:architecture-critic | 63 | functional_overlap | mapped | reversa-* e architecture-* |
| 130 | agents | agent-protocols:test-engineer | 62 | already_native | exact | agente test-engineer |
| 132 | agents | feature-dev:code-explorer | 61 | functional_overlap | mapped | stage-orchestrator e coder |
| 134 | agents | code-simplifier:code-simplifier | 59 | functional_overlap | reviewed | coder e ws-coder (refatoração com testes) [R1461-item-a-item-v1] |
| 136 | agents | code-modernization:test-engineer | 55 | already_native | exact | agente test-engineer |
| 138 | agents | agentic-council:Comptroller | 49 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 140 | agents | agentic-council:Quartermaster | 49 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 142 | agents | agentic-council:Chair | 47 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 144 | agents | agentic-council:Warden | 47 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 146 | agents | agentic-council:Controller | 46 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 148 | agents | agentic-council:AE | 45 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 150 | agents | agentic-council:Auditor | 45 | already_native | exact | agente Auditor |
| 152 | agents | agentic-council:PeopleOps | 45 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 154 | agents | agentic-council:Tax | 45 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 156 | agents | agentic-council:LearnDev | 44 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 158 | agents | agentic-council:Treasurer | 44 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 160 | agents | agentic-council:Cipher | 43 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 162 | agents | agentic-council:FP&A | 42 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 164 | agents | agentic-council:Capital | 41 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 166 | agents | agentic-council:DEI | 41 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 168 | agents | agentic-council:Prover | 41 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 170 | agents | agentic-council:PeoplePartner | 40 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 172 | agents | agentic-council:Talent | 40 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 174 | agents | agentic-council:TotalRewards | 40 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 176 | agents | agentic-council:RegRep | 38 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 178 | agents | agentic-council:Steward | 38 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 180 | agents | agentic-council:Alchemist | 37 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 182 | agents | agentic-council:Architect | 37 | already_native | exact | agente Architect |
| 184 | agents | agentic-council:Oracle | 37 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 186 | agents | agentic-council:Operator | 36 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 188 | agents | agentic-council:SDR | 36 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 190 | agents | agentic-council:Craftsman | 35 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 192 | agents | agentic-council:Tuner | 35 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 194 | agents | agentic-council:Sentinel | 34 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 196 | agents | agentic-council:Strategist | 34 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 198 | agents | agentic-council:Chronicler | 33 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 200 | agents | agentic-council:Advocate | 32 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 202 | agents | agentic-council:Herald | 32 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 204 | agents | agentic-council:Skeptic | 32 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 206 | agents | agentic-council:Pathfinder | 31 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 208 | agents | agentic-council:Artisan | 30 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 210 | agents | agentic-council:Scout | 29 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 212 | agents | agentic-council:Guardian | 28 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 217 | skills | startup-hook-skill | 14 | out_of_scope | reviewed | skill específica do harness Claude Code, não do Core [R1461-item-a-item-v1] |
| 219 | skills | dataviz | 482 | functional_overlap | mapped | skills/data_storytelling/data-storytelling-auditavel |
| 221 | skills | claude-api | 395 | functional_overlap | reviewed | skill opencode e integrações de modelo [R1461-item-a-item-v1] |
| 223 | skills | code-review | 358 | functional_overlap | reviewed | code-reviewer, ws-reviewer e security-auditor [R1461-item-a-item-v1] |
| 225 | skills | artifact-capabilities | 245 | functional_overlap | reviewed | mira-deck-academico e mira-visuals [R1461-item-a-item-v1] |
| 227 | skills | update-config | 236 | functional_overlap | reviewed | integrations/opencode_cli.py [R1461-item-a-item-v1] |
| 229 | skills | run | 123 | functional_overlap | reviewed | superpowers-sdd-tdd e runner de testes do projeto [R1461-item-a-item-v1] |
| 231 | skills | loop | 115 | functional_overlap | reviewed | master-orchestrator (ciclo Perceber→Refletir) [R1461-item-a-item-v1] |
| 233 | skills | plugin-authoring | 92 | functional_overlap | reviewed | skill skill-creator (R1454: não duplicar) [R1461-item-a-item-v1] |
| 235 | skills | keybindings-help | 83 | functional_overlap | reviewed | skill opencode (configuração de atalhos) [R1461-item-a-item-v1] |
| 237 | skills | artifact-diagramming | 68 | functional_overlap | reviewed | mermaid-integral [R1461-item-a-item-v1] |
| 239 | skills | artifact-design | 66 | functional_overlap | reviewed | frontend-design e mira-visuals [R1461-item-a-item-v1] |
| 241 | skills | fewer-permission-prompts | 64 | functional_overlap | reviewed | core-hooks e permissões do opencode.json [R1461-item-a-item-v1] |
| 243 | skills | simplify | 63 | functional_overlap | reviewed | coder e refatoração guiada por superpowers-sdd-tdd [R1461-item-a-item-v1] |
| 245 | skills | agentic-council:design-system-architecture | 32 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 247 | skills | agentic-council:enterprise-search-strategy | 32 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 249 | skills | agentic-council:distributed-patterns | 29 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 251 | skills | agentic-council:observability-design | 29 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 253 | skills | agentic-council:embedded-architecture | 29 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 255 | skills | agentic-council:edge-case-enumeration | 29 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 257 | skills | agentic-council:failure-mode-analysis | 29 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 259 | skills | agentic-council:documentation-plan | 28 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 261 | skills | agentic-council:data-classification | 28 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 263 | skills | agentic-council:device-integration | 28 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 265 | skills | agentic-council:competitive-analysis | 28 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 267 | skills | agentic-council:interaction-design | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 269 | skills | agentic-council:schema-evaluation | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 271 | skills | agentic-council:changelog-design | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 273 | skills | agentic-council:audit-trail-design | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 275 | skills | agentic-council:compliance-review | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 277 | skills | agentic-council:growth-engineering | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 279 | skills | agentic-council:messaging-strategy | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 281 | skills | agentic-council:monetization-design | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 283 | skills | agentic-council:prompt-engineering | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 285 | skills | agentic-council:navigation-design | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 287 | skills | agentic-council:invariant-analysis | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 289 | skills | agentic-council:analytics-design | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 291 | skills | agentic-council:impact-estimation | 27 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 293 | skills | agentic-council:pipeline-design | 26 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 295 | skills | agentic-council:codebase-context | 26 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 297 | skills | agentic-council:protocol-analysis | 26 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 299 | skills | agentic-council:pattern-analysis | 26 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 301 | skills | agentic-council:testing-strategy | 26 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 303 | skills | agentic-council:library-evaluation | 26 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 305 | skills | agentic-council:fleet-management | 26 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 307 | skills | agentic-council:performance-audit | 26 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 309 | skills | agentic-council:journey-mapping | 25 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 311 | skills | agentic-council:deployment-plan | 25 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 313 | skills | agentic-council:finops-analysis | 25 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 315 | skills | agentic-council:rag-architecture | 25 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 317 | skills | agentic-council:platform-audit | 25 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 319 | skills | agentic-council:technology-radar | 25 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 321 | skills | agentic-council:protocol-design | 25 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 323 | skills | agentic-council:caching-strategy | 25 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 325 | skills | agentic-council:isolation-review | 25 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 327 | skills | agentic-council:kernel-hardening | 25 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 329 | skills | agentic-council:schema-design | 24 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 331 | skills | agentic-council:motion-design | 24 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 333 | skills | agentic-council:adr-template | 24 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 335 | skills | agentic-council:cost-analysis | 24 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 337 | skills | agentic-council:hw-sw-boundary | 24 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 339 | skills | agentic-council:i18n-review | 23 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 341 | skills | agentic-council:ml-workflow | 23 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 343 | skills | agentic-council:visual-audit | 23 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 345 | skills | agentic-council:crypto-review | 23 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 347 | skills | agentic-council:pqc-readiness | 23 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 349 | skills | agentic-council:e2e-testing | 23 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 351 | skills | agentic-council:ai-evaluation | 23 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 353 | skills | agentic-council:threat-model | 23 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 355 | skills | agentic-council:mvp-scoping | 23 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 357 | skills | agentic-council:load-modeling | 23 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 359 | skills | agentic-council:a11y-audit | 22 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 361 | skills | agentic-council:api-design | 22 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 363 | skills | agentic-council:formal-spec | 22 | functional_overlap | reviewed | catálogo de agentes do Core (architect, reviewer, security-auditor, 20/22/49_*, superpowers-sdd-tdd) [R1461-item-a-item-v1] |
| 365 | skills | claude-for-manufacturing:supplier-escape-to-alternate-source | 21 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 367 | skills | amplitude:analyze-experiments | 21 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 369 | skills | huggingface-skills:hf-cloud-sagemaker-production-defaults | 20 | functional_overlap | mapped | skill huggingface-co |
| 371 | skills | informatica-for-claude-platform:catalog-and-data-discovery | 20 | out_of_scope | reviewed | serviço externo Informatica; exige conta [R1461-item-a-item-v1] |
| 373 | skills | cp-lettering-com-hierarquia:cp-lettering-com-hierarquia | 19 | already_native | exact | R1438: .opencode/skills/cp-lettering-com-hierarquia/SKILL.md [R1461-item-a-item-v1] |
| 375 | skills | claude-for-financial-advisors:portfolio-rebalance-review | 19 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 377 | skills | huggingface-skills:hf-cloud-sagemaker-deployment-planner | 19 | functional_overlap | mapped | skill huggingface-co |
| 379 | skills | cp-extratora-de-referencia:cp-extratora-de-referencia | 18 | already_native | exact | R1438: .opencode/skills/cp-extratora-de-referencia/SKILL.md [R1461-item-a-item-v1] |
| 381 | skills | huggingface-skills:hf-cloud-sagemaker-iam-preflight | 18 | functional_overlap | mapped | skill huggingface-co |
| 383 | skills | huggingface-skills:hf-cloud-serving-image-selection | 18 | functional_overlap | mapped | skill huggingface-co |
| 385 | skills | agent-protocols:internationalization-and-localization | 18 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 387 | skills | cp-estilo-por-referencia:cp-estilo-por-referencia | 17 | already_native | exact | R1438: .opencode/skills/cp-estilo-por-referencia/SKILL.md [R1461-item-a-item-v1] |
| 389 | skills | cp-variacoes-controladas:cp-variacoes-controladas | 17 | already_native | exact | R1438: .opencode/skills/cp-variacoes-controladas/SKILL.md [R1461-item-a-item-v1] |
| 391 | skills | claude-for-manufacturing:breakdown-to-next-report | 17 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 393 | skills | claude-for-manufacturing:customer-inquiry-intake | 17 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 395 | skills | claude-for-manufacturing:daily-production-report | 17 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 397 | skills | docker-skills:docker-sandboxes-network-credentials | 17 | functional_overlap | mapped | devops-specialist e cloud-* |
| 399 | skills | github-portfolio-builder:github-portfolio-builder | 17 | functional_overlap | reviewed | web-developer e web-deploy-mcp [R1461-item-a-item-v1] |
| 401 | skills | claude-for-financial-advisors:estate-and-tax-brief | 17 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 403 | skills | huggingface-skills:hf-cloud-aws-context-discovery | 17 | functional_overlap | mapped | skill huggingface-co |
| 405 | skills | agent-protocols:incident-response-and-postmortems | 17 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 407 | skills | cowork-plugin-management:cowork-plugin-customizer | 17 | functional_overlap | mapped | plugin-cowork-plugin-management |
| 409 | skills | cp-apresentador-em-cena:cp-apresentador-em-cena | 16 | already_native | exact | R1438: .opencode/skills/cp-apresentador-em-cena/SKILL.md [R1461-item-a-item-v1] |
| 411 | skills | claude-for-manufacturing:design-space-explore | 16 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 413 | skills | claude-for-manufacturing:supplier-quote-request | 16 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 415 | skills | flutter:seeded-determinism-and-golden-vectors | 16 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 417 | skills | claude-for-financial-advisors:prospect-intake | 16 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 419 | skills | huggingface-skills:huggingface-vision-trainer | 16 | functional_overlap | mapped | skill huggingface-co |
| 421 | skills | huggingface-skills:train-sentence-transformers | 16 | functional_overlap | mapped | skill huggingface-co |
| 423 | skills | agent-protocols:browser-testing-with-devtools | 16 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 425 | skills | claude-code-setup:claude-automation-recommender | 16 | functional_overlap | reviewed | integrations/opencode_cli.py e hooks do Core [R1461-item-a-item-v1] |
| 427 | skills | cowork-plugin-management:create-cowork-plugin | 16 | functional_overlap | mapped | plugin-cowork-plugin-management |
| 429 | skills | code-modernization:modernize-extract-rules | 15 | functional_overlap | mapped | reversa-* e architecture-* |
| 431 | skills | cp-motion-explicativo:cp-motion-explicativo | 15 | already_native | exact | R1438: .opencode/skills/cp-motion-explicativo/SKILL.md [R1461-item-a-item-v1] |
| 433 | skills | claude-for-manufacturing:breakdown-diagnosis | 15 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 435 | skills | claude-for-manufacturing:inspection-to-capa | 15 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 437 | skills | claude-for-manufacturing:morning-plant-pulse | 15 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 439 | skills | claude-for-manufacturing:trade-study-report | 15 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 441 | skills | docker-skills:docker-destructive-guardrails | 15 | functional_overlap | mapped | devops-specialist e cloud-* |
| 443 | skills | opencode-subagent-mcp:delegate-to-opencode | 15 | functional_overlap | reviewed | MCP opencode e subagentes locais [R1461-item-a-item-v1] |
| 445 | skills | superpowers:finishing-a-development-branch | 15 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 447 | skills | superpowers:verification-before-completion | 15 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 449 | skills | mattpocock-skills:resolving-merge-conflicts | 15 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 451 | skills | claude-for-financial-advisors:post-meeting | 15 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 453 | skills | huggingface-skills:hf-cloud-python-env-setup | 15 | functional_overlap | mapped | skill huggingface-co |
| 455 | skills | agent-protocols:debugging-and-error-recovery | 15 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 457 | skills | agent-protocols:git-workflow-and-versioning | 15 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 459 | skills | agent-protocols:incremental-implementation | 15 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 461 | skills | agent-protocols:planning-and-task-breakdown | 15 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 463 | skills | corporate-legal:diligence-issue-extraction | 15 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 465 | skills | corporate-legal:material-contract-schedule | 15 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 467 | skills | amplitude:monitor-experiments-consolidated | 15 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 469 | skills | cp-direcao-de-edicao:cp-direcao-de-edicao | 14 | already_native | exact | R1438: .opencode/skills/cp-direcao-de-edicao/SKILL.md [R1461-item-a-item-v1] |
| 471 | skills | claude-for-manufacturing:custom-connector | 14 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 473 | skills | claude-for-manufacturing:data-consolidate | 14 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 475 | skills | claude-for-manufacturing:root-cause-capa | 14 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 477 | skills | reverse-engineering:reverse-engineering | 14 | already_native | exact | skill reverse-engineer-anything + MCP rea [R1461-item-a-item-v1] |
| 479 | skills | audit-suite:make-interfaces-feel-better | 14 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 481 | skills | audit-suite:vercel-react-best-practices | 14 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 483 | skills | flutter:dart3-idioms-and-coding-standards | 14 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 485 | skills | docker-skills:docker-project-foundations | 14 | functional_overlap | mapped | devops-specialist e cloud-* |
| 487 | skills | docker-skills:docker-sandboxes-lifecycle | 14 | functional_overlap | mapped | devops-specialist e cloud-* |
| 489 | skills | superpowers:dispatching-parallel-agents | 14 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 491 | skills | superpowers:subagent-driven-development | 14 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 493 | skills | claude-for-financial-advisors:alts-brief | 14 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 495 | skills | claude-for-financial-advisors:compliance | 14 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 497 | skills | claude-for-financial-advisors:onboarding | 14 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 499 | skills | claude-for-financial-advisors:pre-meeting | 14 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 501 | skills | hzblj-skills:reanimated-layout-animations | 14 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 503 | skills | hzblj-skills:reanimated-text-and-numbers | 14 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 505 | skills | huggingface-skills:huggingface-datasets | 14 | functional_overlap | mapped | skill huggingface-co |
| 507 | skills | agentic-council:finance-close-checklist | 14 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 509 | skills | agentic-council:finance-journal-entries | 14 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 511 | skills | agentic-council:finance-variance-analysis | 14 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 513 | skills | agent-protocols:api-and-interface-design | 14 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 515 | skills | agent-protocols:code-review-and-quality | 14 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 517 | skills | agent-protocols:deprecation-and-migration | 14 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 519 | skills | agent-protocols:frontend-ui-engineering | 14 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 521 | skills | agent-protocols:performance-optimization | 14 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 523 | skills | agent-protocols:source-driven-development | 14 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 525 | skills | agent-protocols:spec-driven-development | 14 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 527 | skills | agent-protocols:test-driven-development | 14 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 529 | skills | valuation-reviewer:portfolio-monitoring | 14 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 531 | skills | claude-md-management:claude-md-improver | 14 | functional_overlap | mapped | integrations/opencode_cli.py |
| 533 | skills | legal-builder-hub:related-skills-surfacer | 14 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 535 | skills | employment-legal:internal-investigation | 14 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 537 | skills | employment-legal:international-expansion | 14 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 539 | skills | commercial-legal:vendor-agreement-review | 14 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 541 | skills | ai-governance-legal:cold-start-interview | 14 | functional_overlap | mapped | 32_agente_etica_open_science |
| 543 | skills | amplitude:add-analytics-instrumentation | 14 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 545 | skills | amplitude:analyze-experiment-consolidated | 14 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 547 | skills | amplitude:build-charts-with-typed-params | 14 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 549 | skills | amplitude:copy-tracking-plan-to-projects | 14 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 551 | skills | bio-research:instrument-data-to-allotrope | 14 | functional_overlap | mapped | plugin-bio-research e biomcp |
| 553 | skills | bio-research:scientific-problem-selection | 14 | functional_overlap | mapped | plugin-bio-research e biomcp |
| 555 | skills | product-management:product-brainstorming | 14 | functional_overlap | mapped | prioritization-engine e story-mapper |
| 557 | skills | criador-de-artigo-v2:criador-de-artigo-v2 | 14 | functional_overlap | reviewed | skill artigo-academico-abnt [R1461-item-a-item-v1] |
| 559 | skills | android-widget-builder | 14 | out_of_scope | reviewed | stack Android sem demanda declarada no Core [R1461-item-a-item-v1] |
| 561 | skills | claude-md-management:revise-claude-md | 13 | functional_overlap | mapped | integrations/opencode_cli.py |
| 563 | skills | code-modernization:modernize-preflight | 13 | functional_overlap | mapped | reversa-* e architecture-* |
| 565 | skills | code-modernization:modernize-reimagine | 13 | functional_overlap | mapped | reversa-* e architecture-* |
| 567 | skills | code-modernization:modernize-transform | 13 | functional_overlap | mapped | reversa-* e architecture-* |
| 569 | skills | claude-for-manufacturing:ncr-writeup | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 571 | skills | claude-for-manufacturing:quote-build | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 573 | skills | claude-for-manufacturing:rfq-to-quote | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 575 | skills | animatedwebs:animatedwebs-backgrounds | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 577 | skills | animatedwebs:animatedwebs-components | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 579 | skills | audit-suite:audit-as-repo-maintainer | 13 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 581 | skills | geoai:network-accessibility-analysis | 13 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 583 | skills | claude-context-optimizer:cco-anatomy | 13 | functional_overlap | mapped | context-manager e context-retriever |
| 585 | skills | claude-context-optimizer:cco-claudemd | 13 | functional_overlap | mapped | context-manager e context-retriever |
| 587 | skills | claude-context-optimizer:cco-overhead | 13 | functional_overlap | mapped | context-manager e context-retriever |
| 589 | skills | claude-context-optimizer:cco-patterns | 13 | functional_overlap | mapped | context-manager e context-retriever |
| 591 | skills | claude-context-optimizer:cco-templates | 13 | functional_overlap | mapped | context-manager e context-retriever |
| 593 | skills | claude-context-optimizer:smart-loader | 13 | functional_overlap | mapped | context-manager e context-retriever |
| 595 | skills | flutter:error-handling-typed-results | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 597 | skills | flutter:local-notifications-scheduler | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 599 | skills | flutter:project-structure-and-packages | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 601 | skills | flutter:value-objects-money-and-units | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 603 | skills | flutter:widget-golden-and-a11y-testing | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 605 | skills | docker-skills:docker-build-strategies | 13 | functional_overlap | mapped | devops-specialist e cloud-* |
| 607 | skills | docker-skills:docker-compose-patterns | 13 | functional_overlap | mapped | devops-specialist e cloud-* |
| 609 | skills | litigation-legal:brief-section-drafter | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 611 | skills | litigation-legal:cold-start-interview | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 613 | skills | litigation-legal:privilege-log-review | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 615 | skills | mattpocock-skills:writing-for-agents | 13 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 617 | skills | huggingface-skills:huggingface-gradio | 13 | functional_overlap | mapped | skill huggingface-co |
| 619 | skills | huggingface-skills:huggingface-papers | 13 | functional_overlap | mapped | skill huggingface-co |
| 621 | skills | huggingface-skills:huggingface-spaces | 13 | functional_overlap | mapped | skill huggingface-co |
| 623 | skills | huggingface-skills:huggingface-trackio | 13 | functional_overlap | mapped | skill huggingface-co |
| 625 | skills | huggingface-skills:huggingface-zerogpu | 13 | functional_overlap | mapped | skill huggingface-co |
| 627 | skills | agentic-council:finance-controls-audit | 13 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 629 | skills | agentic-council:finance-reconciliation | 13 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 631 | skills | agentic-council:finance-tax-research | 13 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 633 | skills | agent-protocols:ci-cd-and-automation | 13 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 635 | skills | agent-protocols:documentation-and-adrs | 13 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 637 | skills | agent-protocols:research-spike-and-poc | 13 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 639 | skills | agent-protocols:security-and-hardening | 13 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 641 | skills | month-end-closer:variance-commentary | 13 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 643 | skills | regulatory-legal:cold-start-interview | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 645 | skills | product-legal:feature-risk-assessment | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 647 | skills | product-legal:marketing-claims-review | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 649 | skills | legal-clinic:supervisor-review-queue | 13 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 651 | skills | legal-builder-hub:cold-start-interview | 13 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 653 | skills | employment-legal:cold-start-interview | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 655 | skills | employment-legal:investigation-query | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 657 | skills | employment-legal:investigation-summary | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 659 | skills | employment-legal:worker-classification | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 661 | skills | corporate-legal:cold-start-interview | 13 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 663 | skills | corporate-legal:integration-management | 13 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 665 | skills | commercial-legal:cold-start-interview | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 667 | skills | commercial-legal:stakeholder-summary | 13 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 669 | skills | ai-governance-legal:matter-workspace | 13 | functional_overlap | mapped | 32_agente_etica_open_science |
| 671 | skills | ai-governance-legal:reg-gap-analysis | 13 | functional_overlap | mapped | 32_agente_etica_open_science |
| 673 | skills | ai-governance-legal:vendor-ai-review | 13 | functional_overlap | mapped | 32_agente_etica_open_science |
| 675 | skills | seo-geo-consultant:seo-geo-consultant | 13 | functional_overlap | reviewed | copywriter e web-deploy-mcp [R1461-item-a-item-v1] |
| 677 | skills | amplitude:discover-analytics-patterns | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 679 | skills | small-business:social-content-engine | 13 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 681 | skills | product-management:competitive-brief | 13 | functional_overlap | mapped | prioritization-engine e story-mapper |
| 683 | skills | product-management:stakeholder-update | 13 | functional_overlap | mapped | prioritization-engine e story-mapper |
| 685 | skills | product-management:synthesize-research | 13 | functional_overlap | mapped | prioritization-engine e story-mapper |
| 687 | skills | enterprise-search:knowledge-synthesis | 13 | functional_overlap | mapped | plugin-enterprise-search |
| 689 | skills | iphone-widget-builder | 13 | out_of_scope | reviewed | stack iOS sem demanda declarada no Core [R1461-item-a-item-v1] |
| 691 | skills | web-artifacts-builder | 13 | functional_overlap | reviewed | web-developer e frontend-design [R1461-item-a-item-v1] |
| 693 | skills | code-modernization:modernize-assess | 12 | functional_overlap | mapped | reversa-* e architecture-* |
| 695 | skills | code-modernization:modernize-brief | 12 | functional_overlap | mapped | reversa-* e architecture-* |
| 697 | skills | code-modernization:modernize-harden | 12 | functional_overlap | mapped | reversa-* e architecture-* |
| 699 | skills | code-modernization:modernize-review | 12 | functional_overlap | mapped | reversa-* e architecture-* |
| 701 | skills | code-modernization:modernize-status | 12 | functional_overlap | mapped | reversa-* e architecture-* |
| 703 | skills | code-modernization:modernize-uplift | 12 | functional_overlap | mapped | reversa-* e architecture-* |
| 705 | skills | code-modernization:modernize-verify | 12 | functional_overlap | mapped | reversa-* e architecture-* |
| 707 | skills | claude-for-manufacturing:onboarding | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 709 | skills | creparser-leases:lease-abstraction | 12 | functional_overlap | reviewed | plugin-legal e auxjuris_* (jurisdição divergente) [R1461-item-a-item-v1] |
| 711 | skills | animatedwebs:animatedwebs-gradients | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 713 | skills | agentic-sdlc:receiving-plan-review | 12 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 715 | skills | audit-suite:audit-as-frontend-eng | 12 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 717 | skills | audit-suite:audit-as-prod-readiness | 12 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 719 | skills | audit-suite:audit-as-structural-eng | 12 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 721 | skills | audit-suite:emil-design-engineering | 12 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 723 | skills | audit-suite:web-design-guidelines | 12 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 725 | skills | geoai:geostatistics-interpolation | 12 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 727 | skills | claude-context-optimizer:cco-budget | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 729 | skills | claude-context-optimizer:cco-clean | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 731 | skills | claude-context-optimizer:cco-coach | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 733 | skills | claude-context-optimizer:cco-config | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 735 | skills | claude-context-optimizer:cco-digest | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 737 | skills | claude-context-optimizer:cco-doctor | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 739 | skills | claude-context-optimizer:cco-export | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 741 | skills | claude-context-optimizer:cco-pack | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 743 | skills | claude-context-optimizer:cco-replay | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 745 | skills | claude-context-optimizer:cco-report | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 747 | skills | claude-context-optimizer:cco-shield | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 749 | skills | claude-context-optimizer:cco-task | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 751 | skills | claude-context-optimizer:cco-tools | 12 | functional_overlap | mapped | context-manager e context-retriever |
| 753 | skills | flutter:app-startup-and-bootstrap | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 755 | skills | flutter:custom-canvas-and-gestures | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 757 | skills | flutter:flutter-conventions-index | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 759 | skills | flutter:release-and-store-shipping | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 761 | skills | flutter:service-boundary-and-native | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 763 | skills | flutter:state-management-riverpod | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 765 | skills | docker-skills:docker-agent-config | 12 | functional_overlap | mapped | devops-specialist e cloud-* |
| 767 | skills | docker-skills:docker-agent-deploy | 12 | functional_overlap | mapped | devops-specialist e cloud-* |
| 769 | skills | docker-skills:docker-sandboxes-env | 12 | functional_overlap | mapped | devops-specialist e cloud-* |
| 771 | skills | docker-skills:docker-sandboxes-kits | 12 | functional_overlap | mapped | devops-specialist e cloud-* |
| 773 | skills | litigation-legal:matter-workspace | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 775 | skills | litigation-legal:portfolio-status | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 777 | skills | superpowers:diagnosing-superpowers | 12 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 779 | skills | superpowers:receiving-code-review | 12 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 781 | skills | superpowers:requesting-code-review | 12 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 783 | skills | superpowers:test-driven-development | 12 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 785 | skills | mattpocock-skills:diagnosing-bugs | 12 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 787 | skills | mattpocock-skills:domain-modeling | 12 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 789 | skills | mattpocock-skills:codebase-design | 12 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 791 | skills | hzblj-skills:component-architecture | 12 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 793 | skills | huggingface-skills:transformers-js | 12 | functional_overlap | mapped | skill huggingface-co |
| 795 | skills | firecrawl:firecrawl-developer-index | 12 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 797 | skills | firecrawl:firecrawl-research-index | 12 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 799 | skills | canva:canva-resize-for-social-media | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 801 | skills | canva:canva-social-media-campaign | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 803 | skills | canva:canva-template-autofill-setup | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 805 | skills | scientific-coding:scientific-coding | 12 | functional_overlap | reviewed | 42_agente_desenvolvedor_cientista_computacao [R1461-item-a-item-v1] |
| 807 | skills | agent-protocols:code-simplification | 12 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 809 | skills | agent-protocols:context-engineering | 12 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 811 | skills | agent-protocols:karpathy-guidelines | 12 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 813 | skills | agent-protocols:shipping-and-launch | 12 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 815 | skills | agent-protocols:using-agent-skills | 12 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 817 | skills | brand-voice:brand-voice-enforcement | 12 | functional_overlap | mapped | copywriter e author-voice-guardian |
| 819 | skills | valuation-reviewer:returns-analysis | 12 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 821 | skills | month-end-closer:accrual-schedule | 12 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 823 | skills | regulatory-legal:matter-workspace | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 825 | skills | regulatory-legal:reg-feed-watcher | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 827 | skills | product-legal:cold-start-interview | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 829 | skills | legal-clinic:cold-start-interview | 12 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 831 | skills | legal-clinic:plain-language-letters | 12 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 833 | skills | legal-builder-hub:registry-browser | 12 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 835 | skills | legal-builder-hub:skill-installer | 12 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 837 | skills | employment-legal:expansion-kickoff | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 839 | skills | employment-legal:expansion-update | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 841 | skills | employment-legal:handbook-updates | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 843 | skills | employment-legal:investigation-add | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 845 | skills | employment-legal:investigation-memo | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 847 | skills | employment-legal:investigation-open | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 849 | skills | employment-legal:matter-workspace | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 851 | skills | employment-legal:termination-review | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 853 | skills | corporate-legal:closing-checklist | 12 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 855 | skills | corporate-legal:deal-team-summary | 12 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 857 | skills | corporate-legal:entity-compliance | 12 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 859 | skills | commercial-legal:amendment-history | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 861 | skills | commercial-legal:escalation-flagger | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 863 | skills | commercial-legal:matter-workspace | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 865 | skills | commercial-legal:review-proposals | 12 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 867 | skills | ai-governance-legal:aia-generation | 12 | functional_overlap | mapped | 32_agente_etica_open_science |
| 869 | skills | ai-governance-legal:policy-monitor | 12 | functional_overlap | mapped | 32_agente_etica_open_science |
| 871 | skills | ai-governance-legal:policy-starter | 12 | functional_overlap | mapped | 32_agente_etica_open_science |
| 873 | skills | ai-governance-legal:use-case-triage | 12 | functional_overlap | mapped | 32_agente_etica_open_science |
| 875 | skills | amplitude:discover-event-surfaces | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 877 | skills | amplitude:scheduled-report-refresh | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 879 | skills | small-business:cash-flow-snapshot | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 881 | skills | small-business:tax-season-organizer | 12 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 883 | skills | human-resources:performance-review | 12 | functional_overlap | mapped | plugin-human-resources |
| 885 | skills | human-resources:recruiting-pipeline | 12 | functional_overlap | mapped | plugin-human-resources |
| 887 | skills | bio-research:nextflow-development | 12 | functional_overlap | mapped | plugin-bio-research e biomcp |
| 889 | skills | product-management:metrics-review | 12 | functional_overlap | mapped | prioritization-engine e story-mapper |
| 891 | skills | product-management:roadmap-update | 12 | functional_overlap | mapped | prioritization-engine e story-mapper |
| 893 | skills | product-management:sprint-planning | 12 | functional_overlap | mapped | prioritization-engine e story-mapper |
| 895 | skills | enterprise-search:search-strategy | 12 | functional_overlap | mapped | plugin-enterprise-search |
| 897 | skills | enterprise-search:source-management | 12 | functional_overlap | mapped | plugin-enterprise-search |
| 899 | skills | criador-de-artigo:criador-de-artigo | 12 | functional_overlap | reviewed | skill artigo-academico-abnt [R1461-item-a-item-v1] |
| 901 | skills | artifact-emulator | 12 | functional_overlap | reviewed | mira-builder e mira-animator [R1461-item-a-item-v1] |
| 903 | skills | built-in-browser | 12 | functional_overlap | reviewed | MCP playwright (ativado) [R1461-item-a-item-v1] |
| 905 | skills | google-workspace | 12 | out_of_scope | reviewed | integração SaaS externa (Google Workspace) sem credencial autorizada [R1461-item-a-item-v1] |
| 907 | skills | slack-gif-creator | 12 | out_of_scope | reviewed | integração SaaS externa (Slack) sem credencial autorizada [R1461-item-a-item-v1] |
| 909 | skills | agentic-council:finance-council | 11 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 911 | skills | agentic-council:people-council | 11 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 913 | skills | agentic-council:revenue-council | 11 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 915 | skills | brand-voice:generate-guidelines | 11 | functional_overlap | mapped | copywriter e author-voice-guardian |
| 917 | skills | code-modernization:modernize-map | 11 | functional_overlap | mapped | reversa-* e architecture-* |
| 919 | skills | commit-commands:commit-push-pr | 11 | functional_overlap | reviewed | git-manager [R1461-item-a-item-v1] |
| 921 | skills | ambition-lenses:ambition-lenses | 11 | out_of_scope | reviewed | persona lúdica sem capacidade auditável para o Core [R1461-item-a-item-v1] |
| 923 | skills | animatedwebs:animatedwebs-design | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 925 | skills | animatedwebs:animatedwebs-hero | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 927 | skills | animatedwebs:animatedwebs-site | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 929 | skills | animatedwebs:animatedwebs-style | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 931 | skills | agentic-sdlc:implementing-tasks | 11 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 933 | skills | agentic-sdlc:planning-from-spec | 11 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 935 | skills | audit-suite:audit-as-backend-eng | 11 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 937 | skills | audit-suite:audit-as-design-eng | 11 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 939 | skills | audit-suite:web-animation-design | 11 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 941 | skills | geoai:mcda-suitability-analysis | 11 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 943 | skills | claude-context-optimizer:cco-git | 11 | functional_overlap | mapped | context-manager e context-retriever |
| 945 | skills | claude-context-optimizer:cco-roi | 11 | functional_overlap | mapped | context-manager e context-retriever |
| 947 | skills | flutter:ads-and-iap-monetization | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 949 | skills | flutter:data-export-and-restore | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 951 | skills | flutter:design-review-workflow | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 953 | skills | flutter:design-system-structure | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 955 | skills | flutter:navigation-and-routing | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 957 | skills | flutter:scaffold-feature-module | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 959 | skills | flutter:ui-states-and-feedback | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 961 | skills | docker-skills:docker-agent-run | 11 | functional_overlap | mapped | devops-specialist e cloud-* |
| 963 | skills | litigation-legal:demand-intake | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 965 | skills | litigation-legal:demand-received | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 967 | skills | litigation-legal:deposition-prep | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 969 | skills | litigation-legal:matter-briefing | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 971 | skills | litigation-legal:matter-intake | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 973 | skills | litigation-legal:matter-update | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 975 | skills | litigation-legal:subpoena-triage | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 977 | skills | ui-consistency:finding-patterns | 11 | functional_overlap | mapped | frontend-design e frontend-specialist |
| 979 | skills | superpowers:systematic-debugging | 11 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 981 | skills | superpowers:using-git-worktrees | 11 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 983 | skills | remotion:remotion-best-practices | 11 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 985 | skills | remotion:remotion-interactivity | 11 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 987 | skills | hzblj-skills:compound-components | 11 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 989 | skills | hzblj-skills:reanimated-gestures | 11 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 991 | skills | hzblj-skills:reanimated-timing | 11 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 993 | skills | hzblj-skills:gsap-scroll-trigger | 11 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 995 | skills | huggingface-skills:trl-training | 11 | functional_overlap | mapped | skill huggingface-co |
| 997 | skills | hostinger:troubleshoot-website | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 999 | skills | canva:canva-implement-feedback | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1001 | skills | brand-voice:guideline-generation | 11 | functional_overlap | mapped | copywriter e author-voice-guardian |
| 1003 | skills | valuation-reviewer:xlsx-author | 11 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1005 | skills | frontend-design:frontend-design | 11 | already_native | exact | skill frontend-design |
| 1007 | skills | plugin-dev:command-development | 11 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 1009 | skills | mcp-server-dev:build-mcp-server | 11 | functional_overlap | reviewed | skill mcp-builder (R1454: não duplicar) [R1461-item-a-item-v1] |
| 1011 | skills | regulatory-legal:policy-redraft | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1013 | skills | product-legal:is-this-a-problem | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1015 | skills | product-legal:matter-workspace | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1017 | skills | legal-builder-hub:auto-updater | 11 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1019 | skills | legal-builder-hub:skill-manager | 11 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1021 | skills | law-student:bar-prep-questions | 11 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1023 | skills | law-student:cold-start-interview | 11 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1025 | skills | employment-legal:hiring-review | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1027 | skills | employment-legal:leave-tracker | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1029 | skills | employment-legal:policy-drafting | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1031 | skills | corporate-legal:ai-tool-handoff | 11 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1033 | skills | corporate-legal:matter-workspace | 11 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1035 | skills | corporate-legal:tabular-review | 11 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1037 | skills | corporate-legal:written-consent | 11 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1039 | skills | commercial-legal:renewal-tracker | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1041 | skills | commercial-legal:saas-msa-review | 11 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1043 | skills | ai-governance-legal:ai-inventory | 11 | functional_overlap | mapped | 32_agente_etica_open_science |
| 1045 | skills | amplitude:analyze-account-health | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1047 | skills | amplitude:compare-user-journeys | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1049 | skills | amplitude:discover-opportunities | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1051 | skills | amplitude:investigate-ai-session | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1053 | skills | amplitude:review-agent-insights | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1055 | skills | amplitude:user-cohort-forensics | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1057 | skills | small-business:build-connector | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1059 | skills | small-business:content-strategy | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1061 | skills | small-business:contract-review | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1063 | skills | small-business:grant-rfp-writer | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1065 | skills | small-business:hiring-screener | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1067 | skills | small-business:inventory-planner | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1069 | skills | small-business:job-post-builder | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1071 | skills | small-business:marketing-monday | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1073 | skills | small-business:outreach-composer | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1075 | skills | small-business:proposal-builder | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1077 | skills | small-business:review-reputation | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1079 | skills | small-business:seo-ai-visibility | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1081 | skills | small-business:ticket-deflector | 11 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1083 | skills | operations:compliance-tracking | 11 | functional_overlap | mapped | plugin-productivity |
| 1085 | skills | operations:process-optimization | 11 | functional_overlap | mapped | plugin-productivity |
| 1087 | skills | human-resources:interview-prep | 11 | functional_overlap | mapped | plugin-human-resources |
| 1089 | skills | bio-research:single-cell-rna-qc | 11 | functional_overlap | mapped | plugin-bio-research e biomcp |
| 1091 | skills | productivity:memory-management | 11 | functional_overlap | reviewed | MCP mcp-memory e MetaBus [R1461-item-a-item-v1] |
| 1093 | skills | algorithmic-art | 11 | functional_overlap | reviewed | imagegen e mira-visuals [R1461-item-a-item-v1] |
| 1095 | skills | canvas-design | 11 | functional_overlap | reviewed | mira-visuals e frontend-design [R1461-item-a-item-v1] |
| 1097 | skills | chrome-browser | 11 | functional_overlap | reviewed | MCP playwright (ativado) [R1461-item-a-item-v1] |
| 1099 | skills | deep-research | 11 | already_native | mapped | skills/deep-research/SKILL.md |
| 1101 | skills | doc-coauthoring | 11 | out_of_scope | reviewed | R1454: sem texto de licença próprio; não copiar por presunção [R1461-item-a-item-v1] |
| 1103 | skills | import-memory | 11 | functional_overlap | reviewed | metacognitive-interconnect e MetaBus [R1461-item-a-item-v1] |
| 1105 | skills | internal-comms | 11 | functional_overlap | reviewed | docs-writer, technical-writer e copywriter [R1461-item-a-item-v1] |
| 1107 | skills | anthropic-skills:skill-creator | 11 | already_native | exact | skill skill-creator |
| 1109 | skills | agent-protocols:code-simplify | 10 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 1111 | skills | code-modernization:modernize | 10 | functional_overlap | mapped | reversa-* e architecture-* |
| 1113 | skills | pr-review-toolkit:review-pr | 10 | functional_overlap | mapped | code-reviewer, ws-reviewer, security-auditor |
| 1115 | skills | product-management:brainstorm | 10 | functional_overlap | mapped | prioritization-engine e story-mapper |
| 1117 | skills | session-report:session-report | 10 | functional_overlap | reviewed | MetaBus e evolution_registry [R1461-item-a-item-v1] |
| 1119 | skills | ancestralfire:ancestralfire | 10 | out_of_scope | reviewed | persona lúdica sem capacidade auditável para o Core [R1461-item-a-item-v1] |
| 1121 | skills | agentic-sdlc:crafting-commits | 10 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 1123 | skills | agentic-sdlc:fetching-tickets | 10 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 1125 | skills | agentic-sdlc:generating-tasks | 10 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 1127 | skills | agentic-sdlc:picking-up-task | 10 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 1129 | skills | agentic-sdlc:reviewing-code | 10 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 1131 | skills | agentic-sdlc:reviewing-plan | 10 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 1133 | skills | agentic-sdlc:testing-pytest | 10 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 1135 | skills | agentic-sdlc:testing-vitest | 10 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 1137 | skills | audit-suite:audit-as-a11y-eng | 10 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 1139 | skills | audit-suite:audit-as-dx-eng | 10 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 1141 | skills | audit-suite:audit-as-perf-eng | 10 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 1143 | skills | audit-suite:audit-as-ux-eng | 10 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 1145 | skills | geoai:arcgis-pro-automation | 10 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1147 | skills | geoai:ml-experiment-standards | 10 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1149 | skills | geoai:remote-sensing-analysis | 10 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1151 | skills | claude-context-optimizer:cco | 10 | functional_overlap | mapped | context-manager e context-retriever |
| 1153 | skills | flutter:accessibility-as-code | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1155 | skills | flutter:ci-pipeline-and-gates | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1157 | skills | flutter:codegen-and-toolchain | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1159 | skills | flutter:dartdoc-conventions | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1161 | skills | flutter:flutter-architecture | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1163 | skills | flutter:flutter-performance | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1165 | skills | flutter:lint-and-style-config | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1167 | skills | litigation-legal:chronology | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1169 | skills | litigation-legal:claim-chart | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1171 | skills | litigation-legal:demand-draft | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1173 | skills | litigation-legal:legal-hold | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1175 | skills | litigation-legal:matter-close | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1177 | skills | ui-consistency:accessibility | 10 | functional_overlap | mapped | frontend-design e frontend-specialist |
| 1179 | skills | ui-consistency:implementing | 10 | functional_overlap | mapped | frontend-design e frontend-specialist |
| 1181 | skills | superpowers:executing-plans | 10 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1183 | skills | superpowers:using-superpowers | 10 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1185 | skills | remotion:remotion-multimedia | 10 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 1187 | skills | mattpocock-skills:prototype | 10 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1189 | skills | mattpocock-skills:code-review | 10 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1191 | skills | gitbook:document-code-change | 10 | functional_overlap | mapped | docs-writer e technical-writer |
| 1193 | skills | unity-perf:unity-performance | 10 | out_of_scope | reviewed | stack Unity sem demanda declarada no Core [R1461-item-a-item-v1] |
| 1195 | skills | hzblj-skills:meaningful-names | 10 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1197 | skills | hzblj-skills:objects-and-data | 10 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1199 | skills | hzblj-skills:error-handling | 10 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1201 | skills | hzblj-skills:ui-interactions | 10 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1203 | skills | hzblj-skills:reanimated-core | 10 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1205 | skills | hzblj-skills:react-navigation | 10 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1207 | skills | hzblj-skills:css-animations | 10 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1209 | skills | hzblj-skills:gsap-timelines | 10 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1211 | skills | hzblj-skills:gsap-performance | 10 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1213 | skills | hzblj-skills:nextjs-routing | 10 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1215 | skills | hostinger:deploy-to-hosting | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1217 | skills | hostinger:hostinger-headless | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1219 | skills | hostinger:maintain-wordpress | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1221 | skills | hostinger:migrate-to-hosting | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1223 | skills | firecrawl:firecrawl-download | 10 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1225 | skills | firecrawl:firecrawl-interact | 10 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1227 | skills | firecrawl:firecrawl-monitor | 10 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1229 | skills | canva:canva-design-feedback | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1231 | skills | canva:canva-thumbnail-maker | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1233 | skills | agent-protocols:idea-refine | 10 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 1235 | skills | statement-auditor:audit-xls | 10 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1237 | skills | statement-auditor:nav-tieout | 10 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1239 | skills | statement-auditor:xlsx-author | 10 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1241 | skills | plugin-dev:agent-development | 10 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 1243 | skills | plugin-dev:hook-development | 10 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 1245 | skills | plugin-dev:plugin-structure | 10 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 1247 | skills | plugin-dev:skill-development | 10 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 1249 | skills | mcp-server-dev:build-mcp-app | 10 | functional_overlap | reviewed | skill mcp-builder (R1454: não duplicar) [R1461-item-a-item-v1] |
| 1251 | skills | pitch-agent:3-statement-model | 10 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1253 | skills | pitch-agent:sector-overview | 10 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1255 | skills | skill-creator:skill-creator | 10 | already_native | exact | skill skill-creator |
| 1257 | skills | month-end-closer:roll-forward | 10 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1259 | skills | month-end-closer:xlsx-author | 10 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1261 | skills | regulatory-legal:gap-surfacer | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1263 | skills | regulatory-legal:policy-diff | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1265 | skills | product-legal:launch-review | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1267 | skills | legal-clinic:client-comms-log | 10 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1269 | skills | legal-clinic:form-generation | 10 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1271 | skills | legal-clinic:research-start | 10 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1273 | skills | legal-clinic:semester-handoff | 10 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1275 | skills | legal-builder-hub:customize | 10 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1277 | skills | legal-builder-hub:skills-qa | 10 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1279 | skills | legal-builder-hub:uninstall | 10 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1281 | skills | law-student:outline-builder | 10 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1283 | skills | ip-legal:cold-start-interview | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1285 | skills | ip-legal:infringement-triage | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1287 | skills | employment-legal:wage-hour-qa | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1289 | skills | corporate-legal:board-minutes | 10 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1291 | skills | commercial-legal:nda-review | 10 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1293 | skills | ai-governance-legal:customize | 10 | functional_overlap | mapped | 32_agente_etica_open_science |
| 1295 | skills | amplitude:analyze-ai-topics | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1297 | skills | amplitude:analyze-dashboard | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1299 | skills | amplitude:chart-link-analysis | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1301 | skills | amplitude:edit-guides-surveys | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1303 | skills | amplitude:instrument-events | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1305 | skills | amplitude:live-data-forensics | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1307 | skills | amplitude:manage-amp-context | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1309 | skills | amplitude:monitor-ai-quality | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1311 | skills | amplitude:monitor-experiments | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1313 | skills | amplitude:monitor-reliability | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1315 | skills | amplitude:tracking-plan-audit | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1317 | skills | amplitude:use-mcp-analytics | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1319 | skills | small-business:ap-processor | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1321 | skills | small-business:business-pulse | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1323 | skills | small-business:canva-creator | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1325 | skills | small-business:crm-autopilot | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1327 | skills | small-business:grow-pipeline | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1329 | skills | small-business:growth-pulse | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1331 | skills | small-business:inbox-manager | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1333 | skills | small-business:invoice-chase | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1335 | skills | small-business:monday-brief | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1337 | skills | small-business:month-end-prep | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1339 | skills | small-business:pay-the-bills | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1341 | skills | small-business:payroll-prep | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1343 | skills | small-business:plan-payroll | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1345 | skills | small-business:report-builder | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1347 | skills | small-business:speed-to-lead | 10 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1349 | skills | human-resources:comp-analysis | 10 | functional_overlap | mapped | plugin-human-resources |
| 1351 | skills | human-resources:draft-offer | 10 | functional_overlap | mapped | plugin-human-resources |
| 1353 | skills | human-resources:org-planning | 10 | functional_overlap | mapped | plugin-human-resources |
| 1355 | skills | human-resources:people-report | 10 | functional_overlap | mapped | plugin-human-resources |
| 1357 | skills | human-resources:policy-lookup | 10 | functional_overlap | mapped | plugin-human-resources |
| 1359 | skills | design:accessibility-review | 10 | functional_overlap | mapped | plugin-design e frontend-design |
| 1361 | skills | engineering:deploy-checklist | 10 | functional_overlap | mapped | coder e architect |
| 1363 | skills | engineering:incident-response | 10 | functional_overlap | mapped | coder e architect |
| 1365 | skills | engineering:testing-strategy | 10 | functional_overlap | mapped | coder e architect |
| 1367 | skills | legal:legal-risk-assessment | 10 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1369 | skills | product-management:write-spec | 10 | functional_overlap | mapped | prioritization-engine e story-mapper |
| 1371 | skills | productivity:task-management | 10 | functional_overlap | reviewed | task-manager e master-orchestrator [R1461-item-a-item-v1] |
| 1373 | skills | marketing:competitive-brief | 10 | functional_overlap | mapped | copywriter |
| 1375 | skills | marketing:performance-report | 10 | functional_overlap | mapped | copywriter |
| 1377 | skills | finance:financial-statements | 10 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1379 | skills | data:data-context-extractor | 10 | functional_overlap | mapped | plugin-data e duckdb-analytics |
| 1381 | skills | computer-use | 10 | functional_overlap | reviewed | MCP desktop-operator [R1461-item-a-item-v1] |
| 1383 | skills | mcp-builder | 10 | already_native | exact | skill mcp-builder |
| 1385 | skills | hzblj-skills:audit-imports | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1387 | skills | hzblj-skills:clean-review | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1389 | skills | hzblj-skills:make-composer | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1391 | skills | hzblj-skills:new-component | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1393 | skills | hzblj-skills:new-feature | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1395 | skills | hzblj-skills:orchestrate | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1397 | skills | agentic-council:brainstorm | 9 | functional_overlap | reviewed | reversa-agent-forum e scientist-problem [R1461-item-a-item-v1] |
| 1399 | skills | agentic-council:handover | 9 | functional_overlap | reviewed | TEMPLATE_HANDOFF e master-orchestrator [R1461-item-a-item-v1] |
| 1401 | skills | brand-voice:discover-brand | 9 | functional_overlap | mapped | copywriter e author-voice-guardian |
| 1403 | skills | brand-voice:enforce-voice | 9 | functional_overlap | mapped | copywriter e author-voice-guardian |
| 1405 | skills | commit-commands:clean_gone | 9 | functional_overlap | reviewed | git-manager [R1461-item-a-item-v1] |
| 1407 | skills | plugin-dev:create-plugin | 9 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 1409 | skills | freee-mcp:freee-api-skill | 9 | out_of_scope | reviewed | serviço externo freee (contabilidade japonesa); exige conta [R1461-item-a-item-v1] |
| 1411 | skills | geoai:cartography-geoviz | 9 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1413 | skills | geoai:geo-data-engineering | 9 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1415 | skills | geoai:geoai-orchestrator | 9 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1417 | skills | geoai:google-earth-engine | 9 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1419 | skills | geoai:movement-trajectory | 9 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1421 | skills | geoai:postgis-spatial-sql | 9 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1423 | skills | geoai:spatial-statistics | 9 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1425 | skills | geoai:swe-devops-standards | 9 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1427 | skills | flutter:dependency-hygiene | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1429 | skills | flutter:motion-and-haptics | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1431 | skills | flutter:naming-conventions | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1433 | skills | flutter:persistence-drift | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1435 | skills | flutter:testing-strategy | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1437 | skills | flutter:widget-composition | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1439 | skills | litigation-legal:customize | 9 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1441 | skills | litigation-legal:oc-status | 9 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1443 | skills | ui-consistency:adjusting | 9 | functional_overlap | mapped | frontend-design e frontend-specialist |
| 1445 | skills | ui-consistency:conventions | 9 | functional_overlap | mapped | frontend-design e frontend-specialist |
| 1447 | skills | ui-consistency:decisions | 9 | functional_overlap | mapped | frontend-design e frontend-specialist |
| 1449 | skills | ui-consistency:verifying | 9 | functional_overlap | mapped | frontend-design e frontend-specialist |
| 1451 | skills | superpowers:brainstorming | 9 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1453 | skills | superpowers:writing-plans | 9 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1455 | skills | superpowers:writing-skills | 9 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1457 | skills | remotion:remotion-captions | 9 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 1459 | skills | remotion:remotion-create | 9 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 1461 | skills | remotion:remotion-markup | 9 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 1463 | skills | remotion:remotion-render | 9 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 1465 | skills | remotion:remotion-studio | 9 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 1467 | skills | remotion:remotion-upgrade | 9 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 1469 | skills | mattpocock-skills:research | 9 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1471 | skills | mattpocock-skills:wizard | 9 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1473 | skills | mattpocock-skills:grilling | 9 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1475 | skills | gitbook:build-integration | 9 | functional_overlap | mapped | docs-writer e technical-writer |
| 1477 | skills | unity-perf:code-standards | 9 | out_of_scope | reviewed | regras específicas de C#/Unity sem demanda declarada [R1461-item-a-item-v1] |
| 1479 | skills | unity-perf:csharp-zero-gc | 9 | out_of_scope | reviewed | regras específicas de C#/Unity sem demanda declarada [R1461-item-a-item-v1] |
| 1481 | skills | mcp-apps:add-app-to-server | 9 | functional_overlap | reviewed | skill mcp-builder [R1461-item-a-item-v1] |
| 1483 | skills | mcp-apps:convert-web-app | 9 | functional_overlap | reviewed | skill mcp-builder e web-developer [R1461-item-a-item-v1] |
| 1485 | skills | mcp-apps:migrate-oai-app | 9 | functional_overlap | reviewed | skill mcp-builder [R1461-item-a-item-v1] |
| 1487 | skills | hzblj-skills:atomic-design | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1489 | skills | hzblj-skills:performance | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1491 | skills | hzblj-skills:ui-typography | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1493 | skills | hzblj-skills:ui-surfaces | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1495 | skills | hzblj-skills:type-safety | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1497 | skills | hzblj-skills:orchestration | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1499 | skills | hzblj-skills:native-feel | 9 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1501 | skills | huggingface-skills:hf-cli | 9 | functional_overlap | mapped | skill huggingface-co |
| 1503 | skills | huggingface-skills:hf-mem | 9 | functional_overlap | mapped | skill huggingface-co |
| 1505 | skills | hostinger:connect-domain | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1507 | skills | firecrawl:firecrawl-agent | 9 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1509 | skills | firecrawl:firecrawl-crawl | 9 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1511 | skills | firecrawl:firecrawl-parse | 9 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1513 | skills | firecrawl:firecrawl-scrape | 9 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1515 | skills | firecrawl:firecrawl-search | 9 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1517 | skills | canva:canva-create-flyer | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1519 | skills | canva:canva-instagram-post | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1521 | skills | valuation-reviewer:ic-memo | 9 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1523 | skills | plugin-dev:mcp-integration | 9 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 1525 | skills | plugin-dev:plugin-settings | 9 | functional_overlap | mapped | R1454: mcp-builder e skill-creator já presentes |
| 1527 | skills | mcp-server-dev:build-mcpb | 9 | functional_overlap | reviewed | skill mcp-builder (R1454: não duplicar) [R1461-item-a-item-v1] |
| 1529 | skills | gl-reconciler:break-trace | 9 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1531 | skills | gl-reconciler:xlsx-author | 9 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1533 | skills | pitch-agent:comps-analysis | 9 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1535 | skills | pitch-agent:deck-refresh | 9 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1537 | skills | pitch-agent:ib-check-deck | 9 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1539 | skills | month-end-closer:audit-xls | 9 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1541 | skills | regulatory-legal:comments | 9 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1543 | skills | regulatory-legal:customize | 9 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1545 | skills | legal-clinic:build-guide | 9 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1547 | skills | legal-clinic:client-intake | 9 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1549 | skills | legal-clinic:client-letter | 9 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1551 | skills | legal-builder-hub:disable | 9 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1553 | skills | law-student:cold-call-prep | 9 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1555 | skills | law-student:exam-forecast | 9 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1557 | skills | law-student:irac-practice | 9 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1559 | skills | law-student:legal-writing | 9 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1561 | skills | law-student:socratic-drill | 9 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1563 | skills | ip-legal:invention-intake | 9 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1565 | skills | ip-legal:ip-clause-review | 9 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1567 | skills | ip-legal:matter-workspace | 9 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1569 | skills | employment-legal:customize | 9 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1571 | skills | employment-legal:log-leave | 9 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1573 | skills | corporate-legal:customize | 9 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1575 | skills | commercial-legal:customize | 9 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1577 | skills | amplitude:analyze-feedback | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1579 | skills | amplitude:create-dashboard | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1581 | skills | amplitude:diagnose-errors | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1583 | skills | amplitude:replay-ux-audit | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1585 | skills | skill-doctor:skill-doctor | 9 | functional_overlap | mapped | skill-creator |
| 1587 | skills | small-business:ad-manager | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1589 | skills | small-business:brand-style | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1591 | skills | small-business:build-agent | 9 | already_native | exact | agente build-agent |
| 1593 | skills | small-business:call-list | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1595 | skills | small-business:close-month | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1597 | skills | small-business:lead-finder | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1599 | skills | small-business:lead-triage | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1601 | skills | small-business:reactivate | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1603 | skills | small-business:report-pack | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1605 | skills | small-business:smb-onboard | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1607 | skills | small-business:smb-router | 9 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1609 | skills | operations:capacity-plan | 9 | functional_overlap | mapped | plugin-productivity |
| 1611 | skills | operations:change-request | 9 | functional_overlap | mapped | plugin-productivity |
| 1613 | skills | operations:risk-assessment | 9 | functional_overlap | mapped | plugin-productivity |
| 1615 | skills | operations:status-report | 9 | functional_overlap | mapped | plugin-productivity |
| 1617 | skills | operations:vendor-review | 9 | functional_overlap | mapped | plugin-productivity |
| 1619 | skills | human-resources:onboarding | 9 | functional_overlap | mapped | plugin-human-resources |
| 1621 | skills | design:research-synthesis | 9 | functional_overlap | mapped | plugin-design e frontend-design |
| 1623 | skills | engineering:architecture | 9 | functional_overlap | mapped | coder e architect |
| 1625 | skills | engineering:documentation | 9 | already_native | exact | agente documentation |
| 1627 | skills | engineering:system-design | 9 | functional_overlap | mapped | coder e architect |
| 1629 | skills | marketing:content-creation | 9 | functional_overlap | mapped | copywriter |
| 1631 | skills | marketing:email-sequence | 9 | functional_overlap | mapped | copywriter |
| 1633 | skills | finance:close-management | 9 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1635 | skills | finance:journal-entry-prep | 9 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1637 | skills | finance:variance-analysis | 9 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1639 | skills | enterprise-search:digest | 9 | functional_overlap | mapped | plugin-enterprise-search |
| 1641 | skills | enterprise-search:search | 9 | functional_overlap | mapped | plugin-enterprise-search |
| 1643 | skills | data:statistical-analysis | 9 | functional_overlap | mapped | plugin-data e duckdb-analytics |
| 1645 | skills | morning | 9 | functional_overlap | reviewed | master-orchestrator e task-manager [R1461-item-a-item-v1] |
| 1647 | skills | animatedwebs:background | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1649 | skills | animatedwebs:component | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1651 | skills | animatedwebs:gradient | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1653 | skills | agentic-sdlc:sdlc-start | 8 | functional_overlap | mapped | superpowers-sdd-tdd e stage-orchestrator |
| 1655 | skills | hzblj-skills:refactor | 8 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1657 | skills | agentic-council:council | 8 | candidate_gap | reviewed | papéis de council estruturado: Core tem A2A e reversa-agent-forum, mas não votação por papéis [R1461-item-a-item-v1] |
| 1659 | skills | agentic-council:deepen | 8 | functional_overlap | reviewed | scientist-feynman e researcher [R1461-item-a-item-v1] |
| 1661 | skills | agent-protocols:build | 8 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 1663 | skills | agent-protocols:review | 8 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 1665 | skills | code-review:code-review | 8 | functional_overlap | reviewed | code-reviewer, ws-reviewer e security-auditor [R1461-item-a-item-v1] |
| 1667 | skills | commit-commands:commit | 8 | functional_overlap | reviewed | git-manager [R1461-item-a-item-v1] |
| 1669 | skills | feature-dev:feature-dev | 8 | functional_overlap | mapped | stage-orchestrator e coder |
| 1671 | skills | audit-suite:full-audit | 8 | functional_overlap | mapped | 13_qa_qualis_a1 e scientific-review |
| 1673 | skills | geoai:change-detection | 8 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1675 | skills | geoai:geo-deep-learning | 8 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1677 | skills | geoai:point-cloud-lidar | 8 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1679 | skills | geoai:terrain-hydrology | 8 | functional_overlap | mapped | 41_agente_gis_geoprocessamento_cartografia e gis-analysis |
| 1681 | skills | flutter:adaptive-layout | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1683 | skills | flutter:forms-and-input | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1685 | skills | flutter:i18n-rtl-l10n | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1687 | skills | ui-consistency:design | 8 | functional_overlap | mapped | frontend-design e frontend-specialist |
| 1689 | skills | ui-consistency:planning | 8 | functional_overlap | mapped | frontend-design e frontend-specialist |
| 1691 | skills | ui-consistency:values | 8 | functional_overlap | mapped | frontend-design e frontend-specialist |
| 1693 | skills | remotion:remotion-docs | 8 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 1695 | skills | remotion:remotion-maps | 8 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 1697 | skills | remotion:remotion-saas | 8 | already_native | mapped | remotion-audit e remotion-dublagem-lendario |
| 1699 | skills | mattpocock-skills:tdd | 8 | functional_overlap | mapped | R1452: superpowers-sdd-tdd |
| 1701 | skills | gitbook:configure-site | 8 | functional_overlap | mapped | docs-writer e technical-writer |
| 1703 | skills | gitbook:write-openapi | 8 | functional_overlap | mapped | docs-writer e technical-writer |
| 1705 | skills | gc-ai:organize-matter | 8 | functional_overlap | mapped | plugin-legal e legislacao-brasileira-auditavel (jurisdição divergente) |
| 1707 | skills | gc-ai:review-document | 8 | functional_overlap | mapped | plugin-legal e legislacao-brasileira-auditavel (jurisdição divergente) |
| 1709 | skills | mcp-apps:create-mcp-app | 8 | functional_overlap | reviewed | skill mcp-builder [R1461-item-a-item-v1] |
| 1711 | skills | dataverse:dv-metadata | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1713 | skills | dataverse:dv-overview | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1715 | skills | dataverse:dv-security | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1717 | skills | dataverse:dv-solution | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1719 | skills | hzblj-skills:functions | 8 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1721 | skills | hzblj-skills:comments | 8 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1723 | skills | hzblj-skills:formatting | 8 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1725 | skills | hzblj-skills:ui-motion | 8 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1727 | skills | hzblj-skills:gsap-text | 8 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1729 | skills | hzblj-skills:gsap-react | 8 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1731 | skills | hzblj-skills:tailwind | 8 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1733 | skills | hostinger:audit-hosting | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1735 | skills | firecrawl:firecrawl-map | 8 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1737 | skills | deep-review:deep-review | 8 | functional_overlap | reviewed | 13_qa_qualis_a1 e blind-peer-review-emulado [R1461-item-a-item-v1] |
| 1739 | skills | canva:canva-agent-guide | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1741 | skills | canva:canva-brand-check | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1743 | skills | canva:canva-bulk-create | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1745 | skills | canva:canva-edit-design | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1747 | skills | canva:canva-product-ad | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1749 | skills | letmewatch:letmewatch | 8 | out_of_scope | reviewed | serviço externo de mídia; exige conta [R1461-item-a-item-v1] |
| 1751 | skills | playground:playground | 8 | functional_overlap | reviewed | mira-builder e web-developer [R1461-item-a-item-v1] |
| 1753 | skills | gl-reconciler:audit-xls | 8 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1755 | skills | gl-reconciler:gl-recon | 8 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1757 | skills | pitch-agent:audit-xls | 8 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1759 | skills | pitch-agent:dcf-model | 8 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1761 | skills | pitch-agent:lbo-model | 8 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1763 | skills | pitch-agent:pitch-deck | 8 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1765 | skills | pitch-agent:pptx-author | 8 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1767 | skills | pitch-agent:xlsx-author | 8 | functional_overlap | mapped | copywriter e literary-style-voice-phd |
| 1769 | skills | regulatory-legal:gaps | 8 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1771 | skills | product-legal:customize | 8 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1773 | skills | legal-clinic:customize | 8 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1775 | skills | legal-clinic:deadlines | 8 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1777 | skills | law-student:case-brief | 8 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1779 | skills | law-student:customize | 8 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1781 | skills | law-student:flashcards | 8 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1783 | skills | law-student:study-plan | 8 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1785 | skills | ip-legal:cease-desist | 8 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1787 | skills | commercial-legal:review | 8 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1789 | skills | amplitude:analyze-chart | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1791 | skills | amplitude:create-chart | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1793 | skills | amplitude:daily-brief | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1795 | skills | amplitude:debug-replay | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1797 | skills | amplitude:diff-intake | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1799 | skills | amplitude:weekly-brief | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1801 | skills | small-business:restock | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1803 | skills | small-business:tax-prep | 8 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1805 | skills | operations:process-doc | 8 | functional_overlap | mapped | plugin-productivity |
| 1807 | skills | design:design-critique | 8 | functional_overlap | mapped | plugin-design e frontend-design |
| 1809 | skills | design:design-handoff | 8 | functional_overlap | mapped | plugin-design e frontend-design |
| 1811 | skills | engineering:code-review | 8 | functional_overlap | mapped | coder e architect |
| 1813 | skills | engineering:tech-debt | 8 | functional_overlap | mapped | coder e architect |
| 1815 | skills | bio-research:scvi-tools | 8 | functional_overlap | mapped | plugin-bio-research e biomcp |
| 1817 | skills | legal:compliance-check | 8 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1819 | skills | legal:meeting-briefing | 8 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1821 | skills | legal:review-contract | 8 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1823 | skills | legal:signature-request | 8 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1825 | skills | marketing:brand-review | 8 | functional_overlap | mapped | copywriter |
| 1827 | skills | marketing:campaign-plan | 8 | functional_overlap | mapped | copywriter |
| 1829 | skills | marketing:draft-content | 8 | functional_overlap | mapped | copywriter |
| 1831 | skills | finance:audit-support | 8 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1833 | skills | finance:journal-entry | 8 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1835 | skills | finance:reconciliation | 8 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1837 | skills | data:data-visualization | 8 | functional_overlap | mapped | plugin-data e duckdb-analytics |
| 1839 | skills | docs | 8 | functional_overlap | reviewed | docs-writer e technical-writer [R1461-item-a-item-v1] |
| 1841 | skills | docx | 8 | functional_overlap | reviewed | docx-abnt-converter [R1461-item-a-item-v1] |
| 1843 | skills | anthropic-skills:learn | 8 | functional_overlap | reviewed | pesquisador-polimata-labs e scientist-feynman [R1461-item-a-item-v1] |
| 1845 | skills | pptx | 8 | functional_overlap | reviewed | mira-builder e mira-visuals [R1461-item-a-item-v1] |
| 1847 | skills | xlsx | 8 | functional_overlap | reviewed | duckdb-analytics e scientific-data [R1461-item-a-item-v1] |
| 1849 | skills | animatedwebs:browse | 7 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1851 | skills | animatedwebs:design | 7 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1853 | skills | animatedwebs:request | 7 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1855 | skills | animatedwebs:style | 7 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1857 | skills | hzblj-skills:polish | 7 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1859 | skills | firecrawl:skill-gen | 7 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1861 | skills | agentic-council:ship | 7 | functional_overlap | reviewed | git-manager e release do Core [R1461-item-a-item-v1] |
| 1863 | skills | agent-protocols:plan | 7 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 1865 | skills | agent-protocols:ship | 7 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 1867 | skills | agent-protocols:spec | 7 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 1869 | skills | agent-protocols:test | 7 | functional_overlap | mapped | protocolo A2A e MetaBus do Core |
| 1871 | skills | pdf-viewer:annotate | 7 | functional_overlap | mapped | markitdown e pdf2latex-agent |
| 1873 | skills | pdf-viewer:fill-form | 7 | functional_overlap | mapped | markitdown e pdf2latex-agent |
| 1875 | skills | flutter:async-safety | 7 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1877 | skills | gitbook:write-docs | 7 | functional_overlap | mapped | docs-writer e technical-writer |
| 1879 | skills | instagram:configure | 7 | out_of_scope | reviewed | integração SaaS externa ( Discord/Instagram ) sem credencial autorizada [R1461-item-a-item-v1] |
| 1881 | skills | dataverse:dv-admin | 7 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1883 | skills | dataverse:dv-connect | 7 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1885 | skills | dataverse:dv-query | 7 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1887 | skills | hzblj-skills:hooks | 7 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1889 | skills | hzblj-skills:project | 7 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1891 | skills | hzblj-skills:unslop | 7 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1893 | skills | hzblj-skills:lists | 7 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1895 | skills | firecrawl:firecrawl | 7 | candidate_gap | reviewed | Core tem fetch/websearch; crawler dedicado com map/download/search não mapeado [R1461-item-a-item-v1] |
| 1897 | skills | canva:canva-autofill | 7 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1899 | skills | pdf-viewer:view-pdf | 7 | functional_overlap | mapped | markitdown e pdf2latex-agent |
| 1901 | skills | legal-clinic:draft | 7 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1903 | skills | legal-clinic:status | 7 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1905 | skills | law-student:session | 7 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1907 | skills | ip-legal:clearance | 7 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1909 | skills | ip-legal:customize | 7 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1911 | skills | ip-legal:fto-triage | 7 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1913 | skills | ip-legal:oss-review | 7 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1915 | skills | ip-legal:portfolio | 7 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1917 | skills | amplitude:taxonomy | 7 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1919 | skills | operations:runbook | 7 | functional_overlap | mapped | plugin-productivity |
| 1921 | skills | design:design-system | 7 | functional_overlap | mapped | plugin-design e frontend-design |
| 1923 | skills | design:user-research | 7 | functional_overlap | mapped | plugin-design e frontend-design |
| 1925 | skills | engineering:standup | 7 | functional_overlap | mapped | coder e architect |
| 1927 | skills | bio-research:start | 7 | functional_overlap | mapped | plugin-bio-research e biomcp |
| 1929 | skills | legal:legal-response | 7 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1931 | skills | legal:vendor-check | 7 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1933 | skills | productivity:start | 7 | functional_overlap | reviewed | master-orchestrator [R1461-item-a-item-v1] |
| 1935 | skills | productivity:update | 7 | functional_overlap | reviewed | master-orchestrator e task-manager [R1461-item-a-item-v1] |
| 1937 | skills | marketing:seo-audit | 7 | functional_overlap | mapped | copywriter |
| 1939 | skills | finance:sox-testing | 7 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 1941 | skills | data:build-dashboard | 7 | functional_overlap | mapped | plugin-data e duckdb-analytics |
| 1943 | skills | data:validate-data | 7 | functional_overlap | mapped | plugin-data e duckdb-analytics |
| 1945 | skills | pdf | 7 | functional_overlap | reviewed | markitdown e pdf2latex-agent [R1461-item-a-item-v1] |
| 1947 | skills | animatedwebs:hero | 6 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1949 | skills | animatedwebs:save | 6 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1951 | skills | animatedwebs:site | 6 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1953 | skills | pdf-viewer:open | 6 | functional_overlap | mapped | markitdown e pdf2latex-agent |
| 1955 | skills | pdf-viewer:sign | 6 | functional_overlap | mapped | markitdown e pdf2latex-agent |
| 1957 | skills | page2ai:page2ai | 6 | out_of_scope | reviewed | serviço externo page2ai-hosted; exige conta [R1461-item-a-item-v1] |
| 1959 | skills | receipts:receipts | 6 | out_of_scope | reviewed | serviço externo de recibos; exige conta [R1461-item-a-item-v1] |
| 1961 | skills | gitbook:cr-create | 6 | functional_overlap | mapped | docs-writer e technical-writer |
| 1963 | skills | gitbook:cr-review | 6 | functional_overlap | mapped | docs-writer e technical-writer |
| 1965 | skills | diagrams:diagram | 6 | functional_overlap | reviewed | mermaid-integral e mermaid-review [R1461-item-a-item-v1] |
| 1967 | skills | instagram:inbox | 6 | out_of_scope | reviewed | integração SaaS externa (Instagram) sem credencial autorizada [R1461-item-a-item-v1] |
| 1969 | skills | dataverse:dv-data | 6 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1971 | skills | dataverse:erp-xpp | 6 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1973 | skills | codex-review:code | 6 | functional_overlap | reviewed | coder e code-reviewer [R1461-item-a-item-v1] |
| 1975 | skills | codex-review:plan | 6 | functional_overlap | reviewed | stage-orchestrator e master-orchestrator [R1461-item-a-item-v1] |
| 1977 | skills | hzblj-skills:how | 6 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1979 | skills | hzblj-skills:why | 6 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1981 | skills | hzblj-skills:skia | 6 | functional_overlap | mapped | coder, reviewer, architect e web-developer |
| 1983 | skills | ai-mentor:mentor | 6 | functional_overlap | reviewed | scientist-feynman e 46_agente_pesquisador_polimata [R1461-item-a-item-v1] |
| 1985 | skills | canva:canva-cli | 6 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 1987 | skills | discord:configure | 6 | out_of_scope | reviewed | integração SaaS externa ( Discord/Instagram ) sem credencial autorizada [R1461-item-a-item-v1] |
| 1989 | skills | legal-clinic:memo | 6 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1991 | skills | legal-clinic:ramp | 6 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1993 | skills | ip-legal:takedown | 6 | functional_overlap | mapped | plugin-legal, auxjuris_* e legislacao-brasileira-auditavel |
| 1995 | skills | engineering:debug | 6 | functional_overlap | mapped | coder e architect |
| 1997 | skills | legal:triage-nda | 6 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 1999 | skills | data:create-viz | 6 | functional_overlap | mapped | plugin-data e duckdb-analytics |
| 2001 | skills | data:explore-data | 6 | functional_overlap | mapped | plugin-data e duckdb-analytics |
| 2003 | skills | data:sql-queries | 6 | functional_overlap | mapped | plugin-data e duckdb-analytics |
| 2005 | skills | data:write-query | 6 | functional_overlap | mapped | plugin-data e duckdb-analytics |
| 2007 | skills | security-review | 6 | functional_overlap | mapped | R1452: security-best-practices e security-threat-model |
| 2009 | skills | discord:access | 5 | out_of_scope | reviewed | integração SaaS externa (Discord) sem credencial autorizada [R1461-item-a-item-v1] |
| 2011 | skills | design:ux-copy | 5 | functional_overlap | mapped | plugin-design e frontend-design |
| 2013 | skills | data:analyze | 5 | functional_overlap | mapped | plugin-data e duckdb-analytics |
| 2015 | skills | gc-ai:ask | 4 | functional_overlap | mapped | plugin-legal e legislacao-brasileira-auditavel (jurisdição divergente) |
| 2017 | skills | learn:learn | 4 | functional_overlap | reviewed | pesquisador-polimata-labs e scientist-feynman [R1461-item-a-item-v1] |
| 2019 | skills | legal:brief | 4 | functional_overlap | mapped | plugin-legal e auxjuris_* (jurisdição divergente) |
| 2021 | skills | init | 2 | functional_overlap | reviewed | integrations/opencode_cli.py e MANUAL.md [R1461-item-a-item-v1] |
| 2026 | deferred_mcp | alphaXiv · answer_pdf_queries | 619 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2028 | deferred_mcp | alphaXiv · create_folder | 230 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2030 | deferred_mcp | alphaXiv · delete_folder | 199 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2032 | deferred_mcp | alphaXiv · discover_papers | 1,6 mil | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2034 | deferred_mcp | alphaXiv · edit_private_paper_metadata | 690 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2036 | deferred_mcp | alphaXiv · find_researchers | 3,3 mil | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2038 | deferred_mcp | alphaXiv · follow_researcher | 210 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2040 | deferred_mcp | alphaXiv · get_for_you_feed | 194 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2042 | deferred_mcp | alphaXiv · get_hot_feed | 190 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2044 | deferred_mcp | alphaXiv · get_paper_code | 259 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2046 | deferred_mcp | alphaXiv · get_paper_content | 354 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2048 | deferred_mcp | alphaXiv · get_paper_notes | 339 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2050 | deferred_mcp | alphaXiv · get_researcher | 720 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2052 | deferred_mcp | alphaXiv · get_researcher_papers | 643 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2054 | deferred_mcp | alphaXiv · get_upload_instructions | 121 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2056 | deferred_mcp | alphaXiv · list_annotated_papers | 268 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2058 | deferred_mcp | alphaXiv · list_followed_researchers | 265 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2060 | deferred_mcp | alphaXiv · list_library | 387 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2062 | deferred_mcp | alphaXiv · lookup_paper | 312 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2064 | deferred_mcp | alphaXiv · move_papers_between_folders | 357 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2066 | deferred_mcp | alphaXiv · publish_paper | 1,2 mil | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2068 | deferred_mcp | alphaXiv · read_files_from_github_repository | 571 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2070 | deferred_mcp | alphaXiv · remove_papers_from_folder | 241 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2072 | deferred_mcp | alphaXiv · rename_folder | 212 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2074 | deferred_mcp | alphaXiv · resolve_researchers | 538 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2076 | deferred_mcp | alphaXiv · save_papers_to_folder | 320 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2078 | deferred_mcp | alphaXiv · save_private_paper | 310 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2080 | deferred_mcp | alphaXiv · unfollow_researcher | 183 | functional_overlap | mapped | arxiv-mcp, oa-resolver e researcher |
| 2082 | deferred_mcp | Anthropic Economic Index · Econ index compare regions | 682 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2084 | deferred_mcp | Anthropic Economic Index · Econ index get dataset overview | 408 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2086 | deferred_mcp | Anthropic Economic Index · Econ index get global usage | 685 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2088 | deferred_mcp | Anthropic Economic Index · Econ index get occupation usage | 928 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2090 | deferred_mcp | Anthropic Economic Index · Econ index get usage by country | 898 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2092 | deferred_mcp | Anthropic Economic Index · Econ index get usage by subregion | 959 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2094 | deferred_mcp | Anthropic Economic Index · Econ index list countries | 701 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2096 | deferred_mcp | Anthropic Economic Index · Econ index list subregions | 840 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2098 | deferred_mcp | Anthropic Economic Index · Econ index list top work tasks | 536 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2100 | deferred_mcp | AWS Marketplace · get_aws_marketplace_related_solutions | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2102 | deferred_mcp | AWS Marketplace · get_aws_marketplace_report_guidelines | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2104 | deferred_mcp | AWS Marketplace · get_aws_marketplace_solution | 1,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2106 | deferred_mcp | AWS Marketplace · research_aws_marketplace_solution | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2108 | deferred_mcp | AWS Marketplace · search_aws_marketplace_solutions | 1,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2110 | deferred_mcp | AWS Marketplace · submit_aws_marketplace_feedback | 831 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2112 | deferred_mcp | bioRxiv · Get Subject Categories | 343 | functional_overlap | mapped | biomcp e researcher |
| 2114 | deferred_mcp | bioRxiv · Get Content Statistics | 281 | functional_overlap | mapped | biomcp e researcher |
| 2116 | deferred_mcp | bioRxiv · Get Preprint Details | 467 | functional_overlap | mapped | biomcp e researcher |
| 2118 | deferred_mcp | bioRxiv · Get Usage Statistics | 293 | functional_overlap | mapped | biomcp e researcher |
| 2120 | deferred_mcp | bioRxiv · Search by Funder | 947 | functional_overlap | mapped | biomcp e researcher |
| 2122 | deferred_mcp | bioRxiv · Search Preprints | 1,3 mil | functional_overlap | mapped | biomcp e researcher |
| 2124 | deferred_mcp | bioRxiv · Search Published Preprints | 919 | functional_overlap | mapped | biomcp e researcher |
| 2126 | deferred_mcp | Canva · Autofill Design | 2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2128 | deferred_mcp | Canva · Add Comment To Design | 705 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2130 | deferred_mcp | Canva · Copy Design | 738 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2132 | deferred_mcp | Canva · Create Brand Template Draft | 820 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2134 | deferred_mcp | Canva · Create Design with AI | 1,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2136 | deferred_mcp | Canva · Create Design from Brand Template | 756 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2138 | deferred_mcp | Canva · Create Folder | 632 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2140 | deferred_mcp | Canva · Create upload URL | 806 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2142 | deferred_mcp | Canva · Edit Design | 2,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2144 | deferred_mcp | Canva · Export Design | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2146 | deferred_mcp | Canva · Generate Image | 3,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2148 | deferred_mcp | Canva · Get Assets Metadata | 721 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2150 | deferred_mcp | Canva · Get Brand Template Dataset | 688 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2152 | deferred_mcp | Canva · Get Create Design Job | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2154 | deferred_mcp | Canva · Get Design Dataset | 674 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2156 | deferred_mcp | Canva · Get Export Formats | 663 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2158 | deferred_mcp | Canva · Get Generate Image Job | 953 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2160 | deferred_mcp | Canva · Get Motion Import Job Status | 641 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2162 | deferred_mcp | Canva · Get Separate Image Layers Job | 765 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2164 | deferred_mcp | Canva · Generate Help Answer | 898 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2166 | deferred_mcp | Canva · Import Claude Motion Video Into Canva | 900 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2168 | deferred_mcp | Canva · Import Design From Public HTTPS URL | 1,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2170 | deferred_mcp | Canva · List Brand Kits | 809 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2172 | deferred_mcp | Canva · List Design Comments | 738 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2174 | deferred_mcp | Canva · List Folder Items | 857 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2176 | deferred_mcp | Canva · List Comment Replies | 796 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2178 | deferred_mcp | Canva · Merge Designs | 1,7 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2180 | deferred_mcp | Canva · Move Item To Folder | 640 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2182 | deferred_mcp | Canva · Publish Brand Template | 691 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2184 | deferred_mcp | Canva · Read Design | 1,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2186 | deferred_mcp | Canva · Remove Background | 991 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2188 | deferred_mcp | Canva · Reply To Comment | 748 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2190 | deferred_mcp | Canva · Resize Design | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2192 | deferred_mcp | Canva · Resolve Shortlink | 649 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2194 | deferred_mcp | Canva · Search Brand Templates | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2196 | deferred_mcp | Canva · Search Designs | 1,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2198 | deferred_mcp | Canva · Search Folders | 873 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2200 | deferred_mcp | Canva · Separate Image Layers | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2202 | deferred_mcp | Canva · Upload Asset From URL | 749 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2204 | deferred_mcp | ccd session · Retirar sugestão | 505 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2206 | deferred_mcp | ccd session · Sugerir tarefa | 991 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2208 | deferred_mcp | ChEMBL · Search Compounds | 1,4 mil | functional_overlap | mapped | biomcp e researcher |
| 2210 | deferred_mcp | ChEMBL · Search Drugs | 1,3 mil | functional_overlap | mapped | biomcp e researcher |
| 2212 | deferred_mcp | ChEMBL · Get ADMET Properties | 1 mil | functional_overlap | mapped | biomcp e researcher |
| 2214 | deferred_mcp | ChEMBL · Get Bioactivity Data | 1,6 mil | functional_overlap | mapped | biomcp e researcher |
| 2216 | deferred_mcp | ChEMBL · Get Mechanism of Action | 1,3 mil | functional_overlap | mapped | biomcp e researcher |
| 2218 | deferred_mcp | ChEMBL · Search Targets | 1,5 mil | functional_overlap | mapped | biomcp e researcher |
| 2220 | deferred_mcp | Claude Academy · Get a Claude Academy item | 334 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2222 | deferred_mcp | Claude Academy · List Claude Academy content | 393 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2224 | deferred_mcp | Claude Academy · Search Claude Academy | 517 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2226 | deferred_mcp | Claude Academy · Show a Claude Academy item | 434 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2228 | deferred_mcp | Claude Docs · Create doc, tab, or comment | 292 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2230 | deferred_mcp | Claude Docs · Delete all or part of a document | 342 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2232 | deferred_mcp | Claude Docs · Export | 635 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2234 | deferred_mcp | Claude Docs · Read comments and history | 165 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2236 | deferred_mcp | Claude Docs · Read content | 298 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2238 | deferred_mcp | Clinical Trials · Analyze Trial Endpoints | 1,1 mil | functional_overlap | mapped | biomcp e researcher |
| 2240 | deferred_mcp | Clinical Trials · Get Trial Details | 520 | functional_overlap | mapped | biomcp e researcher |
| 2242 | deferred_mcp | Clinical Trials · Search by Eligibility Criteria | 1,7 mil | functional_overlap | mapped | biomcp e researcher |
| 2244 | deferred_mcp | Clinical Trials · Search Trials by Sponsor | 1,3 mil | functional_overlap | mapped | biomcp e researcher |
| 2246 | deferred_mcp | Clinical Trials · Search Investigators | 1,3 mil | functional_overlap | mapped | biomcp e researcher |
| 2248 | deferred_mcp | Clinical Trials · Search Clinical Trials | 2,2 mil | functional_overlap | mapped | biomcp e researcher |
| 2250 | deferred_mcp | Elicit · Add Project Context File | 420 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2252 | deferred_mcp | Elicit · Add Session to Project | 426 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2254 | deferred_mcp | Elicit · Attach Review Full Text | 668 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2256 | deferred_mcp | Elicit · Start Research Agent Session | 2,2 mil | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2258 | deferred_mcp | Elicit · Create Research Project | 339 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2260 | deferred_mcp | Elicit · Share Research Project | 600 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2262 | deferred_mcp | Elicit · Create Report | 886 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2264 | deferred_mcp | Elicit · Create Research Agent Skill | 773 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2266 | deferred_mcp | Elicit · Create Systematic Review | 3,6 mil | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2268 | deferred_mcp | Elicit · Delete Project Context File | 353 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2270 | deferred_mcp | Elicit · Revoke Research Project Share | 365 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2272 | deferred_mcp | Elicit · Download Research Agent Artifact | 614 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2274 | deferred_mcp | Elicit · Get Agent Context | 310 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2276 | deferred_mcp | Elicit · Get Research Agent Session | 397 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2278 | deferred_mcp | Elicit · Read Research Agent Artifact | 462 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2280 | deferred_mcp | Elicit · List Research Agent Artifacts | 370 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2282 | deferred_mcp | Elicit · Read Research Agent Progress | 610 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2284 | deferred_mcp | Elicit · List Research Agent Search Results | 660 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2286 | deferred_mcp | Elicit · List Research Agent Cited Sources | 466 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2288 | deferred_mcp | Elicit · Get Library Import | 252 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2290 | deferred_mcp | Elicit · Get Library Source | 803 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2292 | deferred_mcp | Elicit · Get Research Project Summary | 492 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2294 | deferred_mcp | Elicit · Get Report | 453 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2296 | deferred_mcp | Elicit · Get Systematic Review | 718 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2298 | deferred_mcp | Elicit · Get Usage | 321 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2300 | deferred_mcp | Elicit · Import Library PDFs | 477 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2302 | deferred_mcp | Elicit · Read Library Collections | 574 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2304 | deferred_mcp | Elicit · Write Library Collections | 798 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2306 | deferred_mcp | Elicit · List Research Project Shares | 243 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2308 | deferred_mcp | Elicit · List Research Projects | 663 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2310 | deferred_mcp | Elicit · List Research Session Shares | 216 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2312 | deferred_mcp | Elicit · List Sessions | 475 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2314 | deferred_mcp | Elicit · List Research Agent Skills | 198 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2316 | deferred_mcp | Elicit · Read Project Context Files | 1 mil | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2318 | deferred_mcp | Elicit · Recheck Full-Text Rights | 447 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2320 | deferred_mcp | Elicit · Rename Research Session | 299 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2322 | deferred_mcp | Elicit · Resume Session | 301 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2324 | deferred_mcp | Elicit · Save Library Sources | 2,2 mil | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2326 | deferred_mcp | Elicit · Search Library | 793 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2328 | deferred_mcp | Elicit · Search Papers | 1,4 mil | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2330 | deferred_mcp | Elicit · Search Clinical Trials | 876 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2332 | deferred_mcp | Elicit · Send Research Agent Follow-up | 2,2 mil | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2334 | deferred_mcp | Elicit · Change Research Session Sharing | 2,3 mil | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2336 | deferred_mcp | Elicit · Set Research Project Link Sharing | 533 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2338 | deferred_mcp | Elicit · Share Research Project With Organization | 411 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2340 | deferred_mcp | Elicit · Stage Research File Upload | 716 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2342 | deferred_mcp | Elicit · Stop Research Agent Session | 237 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2344 | deferred_mcp | Elicit · Update Agent Context | 1,2 mil | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 2346 | deferred_mcp | Gmail · Apply sensitive label (Trash or Spam) to message | 406 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2348 | deferred_mcp | Gmail · Apply sensitive label (Trash or Spam) to thread | 335 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2350 | deferred_mcp | Gmail · Create draft email | 2,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2352 | deferred_mcp | Gmail · Create label | 2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2354 | deferred_mcp | Gmail · Delete draft email | 141 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2356 | deferred_mcp | Gmail · Delete label | 125 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2358 | deferred_mcp | Gmail · download_gmail_attachment | 594 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2360 | deferred_mcp | Gmail · Forward email | 2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2362 | deferred_mcp | Gmail · Get draft email | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2364 | deferred_mcp | Gmail · Get email message | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2366 | deferred_mcp | Gmail · Get email thread | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2368 | deferred_mcp | Gmail · Add labels to message | 477 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2370 | deferred_mcp | Gmail · Add labels to thread | 491 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2372 | deferred_mcp | Gmail · List draft emails | 2,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2374 | deferred_mcp | Gmail · List labels | 393 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2376 | deferred_mcp | Gmail · Mark message as Spam | 161 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2378 | deferred_mcp | Gmail · Mark thread as Spam | 240 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2380 | deferred_mcp | Gmail · Reply to email | 2,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2382 | deferred_mcp | Gmail · Search email threads | 3,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2384 | deferred_mcp | Gmail · Send email message | 2,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2386 | deferred_mcp | Gmail · Move message to Trash | 321 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2388 | deferred_mcp | Gmail · Move thread to Trash | 315 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2390 | deferred_mcp | Gmail · Remove labels from message | 381 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2392 | deferred_mcp | Gmail · Remove labels from thread | 466 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2394 | deferred_mcp | Gmail · Unmark message as Spam | 207 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2396 | deferred_mcp | Gmail · Unmark thread as Spam | 182 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2398 | deferred_mcp | Gmail · Remove message from Trash | 208 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2400 | deferred_mcp | Gmail · Remove thread from Trash | 183 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2402 | deferred_mcp | Gmail · Update draft email | 2,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2404 | deferred_mcp | Gmail · Update label | 1,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2406 | deferred_mcp | Gmail · Modify message labels | 553 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2408 | deferred_mcp | Google Calendar · Creates a calendar event. | 3,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2410 | deferred_mcp | Google Calendar · Deletes a calendar event. | 422 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2412 | deferred_mcp | Google Calendar · Returns a single event on the specified calendar. | 205 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2414 | deferred_mcp | Google Calendar · Returns the calendars this user owns or has subscribed to (their calendar list). | 343 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2416 | deferred_mcp | Google Calendar · Lists calendar events in a given calendar. | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2418 | deferred_mcp | Google Calendar · Responds to an event. | 599 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2420 | deferred_mcp | Google Calendar · Searches for events on the user's primary calendar. | 414 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2422 | deferred_mcp | Google Calendar · Suggests time periods across one or more calendars. | 823 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2424 | deferred_mcp | Google Calendar · Updates a calendar event. | 3,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2426 | deferred_mcp | Google Docs · Reads a document. | 290 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2428 | deferred_mcp | Google Docs · Update document content | 2,7 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2430 | deferred_mcp | Google Drive · Copy file | 580 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2432 | deferred_mcp | Google Drive · Create file | 1,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2434 | deferred_mcp | Google Drive · Download file content | 492 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2436 | deferred_mcp | Google Drive · Get file metadata | 694 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2438 | deferred_mcp | Google Drive · Get file permissions | 149 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2440 | deferred_mcp | Google Drive · Get shared drive metadata | 210 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2442 | deferred_mcp | Google Drive · List file revisions | 194 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2444 | deferred_mcp | Google Drive · List recent files | 787 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2446 | deferred_mcp | Google Drive · List shared drives | 384 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2448 | deferred_mcp | Google Drive · Read file content | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2450 | deferred_mcp | Google Drive · Request access | 277 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2452 | deferred_mcp | Google Drive · Search files | 2,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2454 | deferred_mcp | Google Drive · Share file | 953 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2456 | deferred_mcp | Google Drive · Trash file | 171 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2458 | deferred_mcp | Google Drive · Update file | 2,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2460 | deferred_mcp | Google Sheets · Append values to a spreadsheet. | 486 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2462 | deferred_mcp | Google Sheets · Clear values in one or more ranges. | 392 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2464 | deferred_mcp | Google Sheets · Copy sheet to another spreadsheet. | 401 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2466 | deferred_mcp | Google Sheets · Retrieves spreadsheet metadata and structure. | 944 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2468 | deferred_mcp | Google Sheets · Returns a range of values from a spreadsheet. | 342 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2470 | deferred_mcp | Google Sheets · Insert rows or columns. | 790 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2472 | deferred_mcp | Google Sheets · Update formulas in a range. | 530 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2474 | deferred_mcp | Google Sheets · Update spreadsheet content | 2,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2476 | deferred_mcp | Google Sheets · Update values in a range. | 544 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2478 | deferred_mcp | Google Slides · Google Slides: Read Presentation | 511 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2480 | deferred_mcp | Google Slides · Google Slides: Read Slide Page | 558 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2482 | deferred_mcp | Google Slides · Google Slides: Read Slide Page Thumbnail | 784 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2484 | deferred_mcp | Google Slides · Google Slides: Update Presentation | 2,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2486 | deferred_mcp | Hugging Face · Create Hugging Face Repository | 785 | functional_overlap | mapped | skill huggingface-co |
| 2488 | deferred_mcp | Hugging Face · Dynamically use Hugging Face Spaces | 382 | functional_overlap | mapped | skill huggingface-co |
| 2490 | deferred_mcp | Hugging Face · Hugging Face Hub: Find, use and view models, datasets, spaces, buckets, papers, documentation and collections. Get daily papers reports, and browse trending content. | 1,8 mil | functional_overlap | mapped | skill huggingface-co |
| 2492 | deferred_mcp | Hugging Face · Hugging Face File Writes | 605 | functional_overlap | mapped | skill huggingface-co |
| 2494 | deferred_mcp | Hugging Face · Hugging Face Jobs | 738 | functional_overlap | mapped | skill huggingface-co |
| 2496 | deferred_mcp | Hugging Face · Hugging Face Sandbox | 552 | functional_overlap | mapped | skill huggingface-co |
| 2498 | deferred_mcp | Hugging Face · Hugging Face Sandbox Exec | 426 | functional_overlap | mapped | skill huggingface-co |
| 2500 | deferred_mcp | Hugging Face · Hugging Face Sandbox Files | 425 | functional_overlap | mapped | skill huggingface-co |
| 2502 | deferred_mcp | Hugging Face · Hugging Face User Info | 138 | functional_overlap | mapped | skill huggingface-co |
| 2504 | deferred_mcp | Hugging Face · hfnlweb - hf_ask | 379 | functional_overlap | mapped | skill huggingface-co |
| 2506 | deferred_mcp | Hugging Face · Hub Repository Details | 767 | functional_overlap | mapped | skill huggingface-co |
| 2508 | deferred_mcp | Microsoft 365 · Get granted scopes | 364 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2510 | deferred_mcp | Microsoft 365 · Get me | 340 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2512 | deferred_mcp | Microsoft 365 · Outlook batch delete messages | 470 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2514 | deferred_mcp | Microsoft 365 · Outlook batch modify labels | 748 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2516 | deferred_mcp | Microsoft 365 · Outlook calendar search | 1,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2518 | deferred_mcp | Microsoft 365 · Outlook create draft | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2520 | deferred_mcp | Microsoft 365 · Outlook create event | 2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2522 | deferred_mcp | Microsoft 365 · Outlook create label | 533 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2524 | deferred_mcp | Microsoft 365 · Outlook create reply all draft | 917 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2526 | deferred_mcp | Microsoft 365 · Outlook create reply draft | 959 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2528 | deferred_mcp | Microsoft 365 · Outlook delete draft | 284 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2530 | deferred_mcp | Microsoft 365 · Outlook delete event | 511 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2532 | deferred_mcp | Microsoft 365 · Outlook delete label | 420 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2534 | deferred_mcp | Microsoft 365 · Outlook email search | 3,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2536 | deferred_mcp | Microsoft 365 · Outlook forward mail | 483 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2538 | deferred_mcp | Microsoft 365 · Outlook modify labels | 740 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2540 | deferred_mcp | Microsoft 365 · Outlook modify thread labels | 901 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2542 | deferred_mcp | Microsoft 365 · Outlook respond to event | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2544 | deferred_mcp | Microsoft 365 · Outlook send draft | 425 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2546 | deferred_mcp | Microsoft 365 · Outlook send mail | 685 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2548 | deferred_mcp | Microsoft 365 · Outlook trash thread | 580 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2550 | deferred_mcp | Microsoft 365 · Outlook untrash thread | 915 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2552 | deferred_mcp | Microsoft 365 · Outlook update draft | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2554 | deferred_mcp | Microsoft 365 · Outlook update event | 1,7 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2556 | deferred_mcp | Microsoft 365 · Outlook update label | 746 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2558 | deferred_mcp | Microsoft 365 · Read resource | 2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2560 | deferred_mcp | Microsoft 365 · Search people | 520 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2562 | deferred_mcp | Microsoft 365 · Sharepoint copy item | 762 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2564 | deferred_mcp | Microsoft 365 · Sharepoint create folder | 611 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2566 | deferred_mcp | Microsoft 365 · Sharepoint delete item | 409 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2568 | deferred_mcp | Microsoft 365 · Sharepoint folder search | 566 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2570 | deferred_mcp | Microsoft 365 · Sharepoint move item | 588 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2572 | deferred_mcp | Microsoft 365 · Sharepoint rename item | 461 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2574 | deferred_mcp | Microsoft 365 · Sharepoint search | 923 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2576 | deferred_mcp | Microsoft 365 · Sharepoint update file | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2578 | deferred_mcp | Microsoft 365 · Sharepoint upload file | 1,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2580 | deferred_mcp | Microsoft Learn · Microsoft Code Sample Search | 613 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2582 | deferred_mcp | Microsoft Learn · Microsoft Docs Fetch | 513 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2584 | deferred_mcp | Microsoft Learn · Microsoft Docs Search | 393 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2586 | deferred_mcp | Military and Veteran Family Assistant · Program details | 132 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2588 | deferred_mcp | Military and Veteran Family Assistant · Find local help | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2590 | deferred_mcp | Military and Veteran Family Assistant · Start here | 437 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2592 | deferred_mcp | NPI Registry · Lookup by NPI | 903 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2594 | deferred_mcp | NPI Registry · Search Providers | 2,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2596 | deferred_mcp | NPI Registry · Validate NPI | 746 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2598 | deferred_mcp | Parallel Search · Enrich companies | 328 | functional_overlap | mapped | web-search-researcher e websearch |
| 2600 | deferred_mcp | Parallel Search · Find verticals | 382 | functional_overlap | mapped | web-search-researcher e websearch |
| 2602 | deferred_mcp | Parallel Search · Image search | 730 | functional_overlap | mapped | web-search-researcher e websearch |
| 2604 | deferred_mcp | Parallel Search · Search vertical | 299 | functional_overlap | mapped | web-search-researcher e websearch |
| 2606 | deferred_mcp | Parallel Search · Web decisions | 1,9 mil | functional_overlap | mapped | web-search-researcher e websearch |
| 2608 | deferred_mcp | Parallel Search · Web fetch | 1,2 mil | functional_overlap | mapped | web-search-researcher e websearch |
| 2610 | deferred_mcp | Parallel Search · Cancel monitor | 155 | functional_overlap | mapped | web-search-researcher e websearch |
| 2612 | deferred_mcp | Parallel Search · Create monitor | 958 | functional_overlap | mapped | web-search-researcher e websearch |
| 2614 | deferred_mcp | Parallel Search · List monitor events | 304 | functional_overlap | mapped | web-search-researcher e websearch |
| 2616 | deferred_mcp | Parallel Search · List monitors | 268 | functional_overlap | mapped | web-search-researcher e websearch |
| 2618 | deferred_mcp | Parallel Search · Web research | 450 | functional_overlap | mapped | web-search-researcher e websearch |
| 2620 | deferred_mcp | Parallel Search · Web search | 875 | functional_overlap | mapped | web-search-researcher e websearch |
| 2622 | deferred_mcp | PDF Viewer · display_pdf | 273 | functional_overlap | mapped | markitdown e pdf2latex-agent |
| 2624 | deferred_mcp | PDF Viewer · list_pdfs | 78 | functional_overlap | mapped | markitdown e pdf2latex-agent |
| 2626 | deferred_mcp | Play Sheet Music · play-sheet-music | 332 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2628 | deferred_mcp | plugin animatedwebs animatedwebs · generate_component | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2630 | deferred_mcp | plugin animatedwebs animatedwebs · get_account | 757 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2632 | deferred_mcp | plugin animatedwebs animatedwebs · get_background | 425 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2634 | deferred_mcp | plugin animatedwebs animatedwebs · get_component | 668 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2636 | deferred_mcp | plugin animatedwebs animatedwebs · get_creator | 321 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2638 | deferred_mcp | plugin animatedwebs animatedwebs · get_pricing | 307 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2640 | deferred_mcp | plugin animatedwebs animatedwebs · get_style_reference | 331 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2642 | deferred_mcp | plugin animatedwebs animatedwebs · get_template | 815 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2644 | deferred_mcp | plugin animatedwebs animatedwebs · list_categories | 466 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2646 | deferred_mcp | plugin animatedwebs animatedwebs · manage_request | 614 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2648 | deferred_mcp | plugin animatedwebs animatedwebs · open_builder | 458 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2650 | deferred_mcp | plugin animatedwebs animatedwebs · refine_component | 715 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2652 | deferred_mcp | plugin animatedwebs animatedwebs · request_template | 419 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2654 | deferred_mcp | plugin animatedwebs animatedwebs · save_item | 630 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2656 | deferred_mcp | plugin animatedwebs animatedwebs · search_catalog | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2658 | deferred_mcp | plugin animatedwebs animatedwebs · send_feedback | 488 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2660 | deferred_mcp | plugin bio-research ot · batch_query_open_targets_graphql | 1,4 mil | functional_overlap | mapped | biomcp e plugin-bio-research |
| 2662 | deferred_mcp | plugin bio-research ot · get_open_targets_graphql_schema | 1,8 mil | functional_overlap | mapped | biomcp e plugin-bio-research |
| 2664 | deferred_mcp | plugin bio-research ot · get_type_dependencies | 329 | functional_overlap | mapped | biomcp e plugin-bio-research |
| 2666 | deferred_mcp | plugin bio-research ot · query_open_targets_graphql | 1,2 mil | functional_overlap | mapped | biomcp e plugin-bio-research |
| 2668 | deferred_mcp | plugin bio-research ot · search_entities | 365 | functional_overlap | mapped | biomcp e plugin-bio-research |
| 2670 | deferred_mcp | plugin claude-for-financial-advisors vanguard-advisor-tools · get_model_portfolios | 672 | candidate_gap | reviewed | domínio financeiro/contábil: Core não tem especialista dedicado; avaliar separadamente [R1461-item-a-item-v1] |
| 2672 | deferred_mcp | plugin consensus Consensus · get_usage | 207 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2674 | deferred_mcp | plugin consensus Consensus · search | 4,7 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2676 | deferred_mcp | plugin legal-clinic Descrybe · analyze_legal_question | 259 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2678 | deferred_mcp | plugin legal-clinic Descrybe · check_case_status | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2680 | deferred_mcp | plugin legal-clinic Descrybe · extract_case_references | 574 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2682 | deferred_mcp | plugin legal-clinic Descrybe · find_case_from_reference | 944 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2684 | deferred_mcp | plugin legal-clinic Descrybe · find_cases_that_cite | 1,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2686 | deferred_mcp | plugin legal-clinic Descrybe · get_case_details | 472 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2688 | deferred_mcp | plugin legal-clinic Descrybe · get_case_passages | 850 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2690 | deferred_mcp | plugin legal-clinic Descrybe · get_case_pdf | 304 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2692 | deferred_mcp | plugin legal-clinic Descrybe · get_case_summary | 403 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2694 | deferred_mcp | plugin legal-clinic Descrybe · search_case_text | 613 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2696 | deferred_mcp | plugin legal-clinic Descrybe · search_cases_by_concept | 829 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2698 | deferred_mcp | plugin legal-clinic Descrybe · search_laws_and_rules | 2,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2700 | deferred_mcp | plugin legal-clinic Descrybe · verify_quote | 970 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2702 | deferred_mcp | plugin opencode-subagent-mcp opencode · agent | 857 | functional_overlap | mapped | MCP opencode e agentes locais |
| 2704 | deferred_mcp | plugin opencode-subagent-mcp opencode · list | 172 | functional_overlap | mapped | MCP opencode e agentes locais |
| 2706 | deferred_mcp | plugin opencode-subagent-mcp opencode · send_message | 282 | functional_overlap | mapped | MCP opencode e agentes locais |
| 2708 | deferred_mcp | plugin opencode-subagent-mcp opencode · stop | 141 | functional_overlap | mapped | MCP opencode e agentes locais |
| 2710 | deferred_mcp | plugin opencode-subagent-mcp opencode · wait | 179 | functional_overlap | mapped | MCP opencode e agentes locais |
| 2712 | deferred_mcp | plugin page2ai page2ai-hosted · page_to_markdown | 815 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2714 | deferred_mcp | plugin pdf-viewer pdf · display_pdf | 575 | functional_overlap | mapped | markitdown e pdf2latex-agent |
| 2716 | deferred_mcp | plugin pdf-viewer pdf · interact | 3,2 mil | functional_overlap | mapped | markitdown e pdf2latex-agent |
| 2718 | deferred_mcp | plugin pdf-viewer pdf · list_pdfs | 83 | functional_overlap | mapped | markitdown e pdf2latex-agent |
| 2720 | deferred_mcp | plugin playwright playwright · browser_click | 348 | already_native | mapped | playwright (MCP ativado) |
| 2722 | deferred_mcp | plugin playwright playwright · browser_close | 97 | already_native | mapped | playwright (MCP ativado) |
| 2724 | deferred_mcp | plugin playwright playwright · browser_console_messages | 348 | already_native | mapped | playwright (MCP ativado) |
| 2726 | deferred_mcp | plugin playwright playwright · browser_drag | 334 | already_native | mapped | playwright (MCP ativado) |
| 2728 | deferred_mcp | plugin playwright playwright · browser_drop | 390 | already_native | mapped | playwright (MCP ativado) |
| 2730 | deferred_mcp | plugin playwright playwright · browser_emulate_media | 439 | already_native | mapped | playwright (MCP ativado) |
| 2732 | deferred_mcp | plugin playwright playwright · browser_evaluate | 462 | already_native | mapped | playwright (MCP ativado) |
| 2734 | deferred_mcp | plugin playwright playwright · browser_file_upload | 169 | already_native | mapped | playwright (MCP ativado) |
| 2736 | deferred_mcp | plugin playwright playwright · browser_fill_form | 426 | already_native | mapped | playwright (MCP ativado) |
| 2738 | deferred_mcp | plugin playwright playwright · browser_find | 497 | already_native | mapped | playwright (MCP ativado) |
| 2740 | deferred_mcp | plugin playwright playwright · browser_handle_dialog | 168 | already_native | mapped | playwright (MCP ativado) |
| 2742 | deferred_mcp | plugin playwright playwright · browser_hover | 204 | already_native | mapped | playwright (MCP ativado) |
| 2744 | deferred_mcp | plugin playwright playwright · browser_navigate | 122 | already_native | mapped | playwright (MCP ativado) |
| 2746 | deferred_mcp | plugin playwright playwright · browser_navigate_back | 103 | already_native | mapped | playwright (MCP ativado) |
| 2748 | deferred_mcp | plugin playwright playwright · browser_network_request | 357 | already_native | mapped | playwright (MCP ativado) |
| 2750 | deferred_mcp | plugin playwright playwright · browser_network_requests | 419 | already_native | mapped | playwright (MCP ativado) |
| 2752 | deferred_mcp | plugin playwright playwright · browser_press_key | 149 | already_native | mapped | playwright (MCP ativado) |
| 2754 | deferred_mcp | plugin playwright playwright · browser_resize | 160 | already_native | mapped | playwright (MCP ativado) |
| 2756 | deferred_mcp | plugin playwright playwright · browser_run_code_unsafe | 339 | already_native | mapped | playwright (MCP ativado) |
| 2758 | deferred_mcp | plugin playwright playwright · browser_select_option | 274 | already_native | mapped | playwright (MCP ativado) |
| 2760 | deferred_mcp | plugin playwright playwright · browser_snapshot | 343 | already_native | mapped | playwright (MCP ativado) |
| 2762 | deferred_mcp | plugin playwright playwright · browser_tabs | 351 | already_native | mapped | playwright (MCP ativado) |
| 2764 | deferred_mcp | plugin playwright playwright · browser_take_screenshot | 748 | already_native | mapped | playwright (MCP ativado) |
| 2766 | deferred_mcp | plugin playwright playwright · browser_type | 343 | already_native | mapped | playwright (MCP ativado) |
| 2768 | deferred_mcp | plugin playwright playwright · browser_wait_for | 266 | already_native | mapped | playwright (MCP ativado) |
| 2770 | deferred_mcp | plugin small-business intuit-quickbooks · benchmarking_against_industry | 3,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2772 | deferred_mcp | plugin small-business intuit-quickbooks · benchmarking_against_industry_text | 3,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2774 | deferred_mcp | plugin small-business intuit-quickbooks · benchmarking_quickbooks_account | 1,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2776 | deferred_mcp | plugin small-business intuit-quickbooks · benchmarking_quickbooks_account_text | 1,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2778 | deferred_mcp | plugin small-business intuit-quickbooks · business_health_check_widget | 2,7 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2780 | deferred_mcp | plugin small-business intuit-quickbooks · cash_flow_generator | 2,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2782 | deferred_mcp | plugin small-business intuit-quickbooks · cash_flow_quickbooks_account | 848 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2784 | deferred_mcp | plugin small-business intuit-quickbooks · cash_flow_quickbooks_account_text | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2786 | deferred_mcp | plugin small-business intuit-quickbooks · company_info | 248 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2788 | deferred_mcp | plugin small-business intuit-quickbooks · industry_benchmark_widget | 2,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2790 | deferred_mcp | plugin small-business intuit-quickbooks · industry_recommendation | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2792 | deferred_mcp | plugin small-business intuit-quickbooks · money_onboarding_application_metadata | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2794 | deferred_mcp | plugin small-business intuit-quickbooks · money_onboarding_application_submit | 713 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2796 | deferred_mcp | plugin small-business intuit-quickbooks · profit_loss_generator | 2,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2798 | deferred_mcp | plugin small-business intuit-quickbooks · profit_loss_quickbooks_account | 876 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2800 | deferred_mcp | plugin small-business intuit-quickbooks · profit_loss_quickbooks_account_text | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2802 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_ap_aging_detail | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2804 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_ap_aging_summary | 1,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2806 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_ar_aging_detail | 864 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2808 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_ar_aging_summary | 1,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2810 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_ar_aging_summary_text | 1,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2812 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_balance_sheet | 1,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2814 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_balance_sheet_text | 1,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2816 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_product_service_list | 1,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2818 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_sales_by_customer_summary | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2820 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_sales_by_customer_summary_text | 1,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2822 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_sales_by_product_summary | 2,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2824 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_accounting_get_sales_by_product_summary_text | 2,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2826 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_address_autocomplete | 381 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2828 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_address_validate | 508 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2830 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_billpay_create_bill | 1,7 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2832 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_billpay_get_bill_payments | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2834 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_billpay_get_bills | 1,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2836 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_billpay_get_bills_for_review | 414 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2838 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_billpay_post_bill_for_review | 422 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2840 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_billpay_prepare_bill_payment | 765 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2842 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_billpay_update_bill | 1,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2844 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_billpay_update_bill_for_review | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2846 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_catalog_create_product | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2848 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_catalog_search_products | 853 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2850 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_contact_create_customer | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2852 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_contact_create_lead | 1,7 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2854 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_contact_search_customer | 351 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2856 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_contact_search_lead | 906 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2858 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_contact_update_lead | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2860 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_crm_add_note | 340 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2862 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_crm_add_task | 848 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2864 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_crm_create_opportunity | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2866 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_crm_search_note | 854 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2868 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_crm_search_opportunity | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2870 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_crm_search_task | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2872 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_crm_update_note | 720 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2874 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_crm_update_opportunity | 779 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2876 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_crm_update_task | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2878 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_lending_estimate_loan_payments | 843 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2880 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_lending_get_approval_factors | 309 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2882 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_lending_get_loans | 295 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2884 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_lending_get_offers | 274 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2886 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_lending_get_peer_offers | 273 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2888 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_lending_help | 395 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2890 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_lending_shop_loans | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2892 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_onboarding | 4,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2894 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_onboarding_check_status | 285 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2896 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_onboarding_submit | 3,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2898 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_assign_employee_work_location | 593 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2900 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_create_employee | 2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2902 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_company_deductions_contributions | 492 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2904 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_company_info | 216 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2906 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_company_last_payroll_run | 295 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2908 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_company_pay_types | 187 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2910 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_company_payroll_readiness | 150 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2912 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_company_timeoff_details | 171 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2914 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_employee_compensations | 710 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2916 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_employee_contract_details | 613 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2918 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_employee_deductions | 389 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2920 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_employee_details | 500 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2922 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_employee_manager_details | 395 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2924 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_employee_payroll_readiness | 630 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2926 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_employee_timeoff_assignments | 378 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2928 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_employees | 431 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2930 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_employees_by_work_location | 630 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2932 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_employer_tax_setup | 256 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2934 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_pay_schedules | 303 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2936 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_payslip_details | 367 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2938 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_payslips | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2940 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_submitted_payroll | 773 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2942 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_get_tax_filings_summary | 842 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2944 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_preview_payroll | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2946 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_save_employee_contract_details | 1,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2948 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_search_employee | 346 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2950 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_payroll_update_employee | 2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2952 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_batch_create_invoice | 7,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2954 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_create_estimate | 6,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2956 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_create_invoice | 7,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2958 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_create_payment_link | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2960 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_create_recurring_invoice | 3,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2962 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_delete_estimate | 497 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2964 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_delete_invoice | 676 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2966 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_delete_recurring_invoice | 473 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2968 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_duplicate_estimate | 638 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2970 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_duplicate_invoice | 12,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2972 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_get_estimates | 875 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2974 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_get_invoices | 942 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2976 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_get_payment_links | 723 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2978 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_get_recurring_invoices | 649 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2980 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_get_settings | 1,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2982 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_get_transaction_document | 516 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2984 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_operate_recurring_invoice | 591 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2986 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_preview_invoice | 1,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2988 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_send_estimate | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2990 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_send_invoice | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2992 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_send_invoice_reminder | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2994 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_send_payment_link | 716 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2996 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_update_estimate | 8,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 2998 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_update_invoice | 8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3000 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_update_payment_link | 1,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3002 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_update_recurring_invoice | 3,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3004 | deferred_mcp | plugin small-business intuit-quickbooks · qbo_sales_update_settings | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3006 | deferred_mcp | plugin small-business intuit-quickbooks · quickbooks_profile_info_update | 583 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3008 | deferred_mcp | plugin small-business intuit-quickbooks · quickbooks_transaction_import | 3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3010 | deferred_mcp | plugin small-business shopify · create_store | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3012 | deferred_mcp | plugin small-business shopify · create-digital-product | 611 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3014 | deferred_mcp | plugin small-business shopify · find_mock_shop_catalogs | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3016 | deferred_mcp | plugin small-business shopify · find-sample-product | 972 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3018 | deferred_mcp | plugin small-business shopify · get-digital-product | 555 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3020 | deferred_mcp | plugin small-business shopify · graphql_mutation | 999 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3022 | deferred_mcp | plugin small-business shopify · graphql_query | 828 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3024 | deferred_mcp | plugin small-business shopify · graphql_schema | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3026 | deferred_mcp | plugin small-business shopify · import_mock_shop | 1,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3028 | deferred_mcp | plugin small-business shopify · open-digital-products-install | 257 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3030 | deferred_mcp | plugin small-business shopify · publish-digital-product | 260 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3032 | deferred_mcp | plugin small-business shopify · search_docs_chunks | 387 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3034 | deferred_mcp | plugin small-business shopify · search-collective-product-candidates | 1,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3036 | deferred_mcp | plugin small-business shopify · show-collective-products | 848 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3038 | deferred_mcp | plugin small-business shopify · store_info | 641 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3040 | deferred_mcp | plugin small-business shopify · switch-shop | 288 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3042 | deferred_mcp | plugin small-business shopify · theme_bash | 2,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3044 | deferred_mcp | plugin small-business shopify · theme_commit | 585 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3046 | deferred_mcp | plugin small-business shopify · theme_publish | 679 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3048 | deferred_mcp | plugin small-business shopify · theme_screenshot | 564 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3050 | deferred_mcp | plugin small-business shopify · upload_file | 669 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3052 | deferred_mcp | plugin small-business shopify · upload-digital-product-file | 481 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3054 | deferred_mcp | plugin small-business shopify · use_skill | 373 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3056 | deferred_mcp | PubMed · Convert article IDs | 799 | functional_overlap | mapped | biomcp e researcher |
| 3058 | deferred_mcp | PubMed · Find related articles | 955 | functional_overlap | mapped | biomcp e researcher |
| 3060 | deferred_mcp | PubMed · Get article metadata | 651 | functional_overlap | mapped | biomcp e researcher |
| 3062 | deferred_mcp | PubMed · Get copyright status | 759 | functional_overlap | mapped | biomcp e researcher |
| 3064 | deferred_mcp | PubMed · Get full-text articles | 781 | functional_overlap | mapped | biomcp e researcher |
| 3066 | deferred_mcp | PubMed · Lookup articles by citation | 959 | functional_overlap | mapped | biomcp e researcher |
| 3068 | deferred_mcp | PubMed · Search articles | 1,2 mil | functional_overlap | mapped | biomcp e researcher |
| 3070 | deferred_mcp | Roboflow · Chat with Roboflow Agent | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3072 | deferred_mcp | Roboflow · Get Agent Chat Result | 431 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3074 | deferred_mcp | Roboflow · Get Agent Conversation | 295 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3076 | deferred_mcp | Roboflow · List Agent Conversations | 315 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3078 | deferred_mcp | Roboflow · Publish Agent Workflow Draft | 368 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3080 | deferred_mcp | Roboflow · Get Annotation Administration Batch | 150 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3082 | deferred_mcp | Roboflow · List Annotation Administration Batch Images | 243 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3084 | deferred_mcp | Roboflow · List Annotation Administration Batches | 254 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3086 | deferred_mcp | Roboflow · Create Annotation Batch | 262 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3088 | deferred_mcp | Roboflow · Delete Annotation Batch | 218 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3090 | deferred_mcp | Roboflow · Get Annotation Batch | 144 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3092 | deferred_mcp | Roboflow · List Annotation Batches | 118 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3094 | deferred_mcp | Roboflow · Merge Annotation Batches | 232 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3096 | deferred_mcp | Roboflow · Move Sources Into Annotation Batch | 528 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3098 | deferred_mcp | Roboflow · Get Annotation Board Status | 511 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3100 | deferred_mcp | Roboflow · Open annotation editor | 801 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3102 | deferred_mcp | Roboflow · Accept Annotation Job Images into Dataset | 470 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3104 | deferred_mcp | Roboflow · Create Annotation Job | 372 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3106 | deferred_mcp | Roboflow · Delete Annotation Job Annotations | 165 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3108 | deferred_mcp | Roboflow · Get Annotation Job | 146 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3110 | deferred_mcp | Roboflow · Add Images to Annotation Job | 219 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3112 | deferred_mcp | Roboflow · List Annotation Job Images or Videos | 310 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3114 | deferred_mcp | Roboflow · Reassign Images to New Annotation Job | 372 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3116 | deferred_mcp | Roboflow · List Annotation Jobs | 254 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3118 | deferred_mcp | Roboflow · Move Annotation Job to Unassigned | 171 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3120 | deferred_mcp | Roboflow · Return Annotation Job for Edits | 212 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3122 | deferred_mcp | Roboflow · Review Annotation Job Image or Video | 281 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3124 | deferred_mcp | Roboflow · Review Annotation Job Images or Videos | 279 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3126 | deferred_mcp | Roboflow · Submit Annotation Job for Review | 150 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3128 | deferred_mcp | Roboflow · Update Annotation Job | 292 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3130 | deferred_mcp | Roboflow · Get Image Annotations | 767 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3132 | deferred_mcp | Roboflow · Save Annotations | 2,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3134 | deferred_mcp | Roboflow · Save Native Oriented Annotations | 599 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3136 | deferred_mcp | Roboflow · Create API Key | 2,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3138 | deferred_mcp | Roboflow · Disable API Key | 350 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3140 | deferred_mcp | Roboflow · Get API Key | 158 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3142 | deferred_mcp | Roboflow · Get Publishable Key | 252 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3144 | deferred_mcp | Roboflow · List API Keys | 259 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3146 | deferred_mcp | Roboflow · List API Key Owner Candidates | 552 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3148 | deferred_mcp | Roboflow · Protect API Key | 230 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3150 | deferred_mcp | Roboflow · Revoke API Key | 301 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3152 | deferred_mcp | Roboflow · Roll API Key | 908 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3154 | deferred_mcp | Roboflow · Update API Key | 1,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3156 | deferred_mcp | Roboflow · Create Custom App Draft | 237 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3158 | deferred_mcp | Roboflow · List Custom Apps | 97 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3160 | deferred_mcp | Roboflow · Prepare Custom App Preview | 240 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3162 | deferred_mcp | Roboflow · Read Custom App | 124 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3164 | deferred_mcp | Roboflow · Read Custom App Contract | 140 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3166 | deferred_mcp | Roboflow · Read Custom App Source | 157 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3168 | deferred_mcp | Roboflow · Write Custom App Draft Files | 541 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3170 | deferred_mcp | Roboflow · Get Async Task Status | 331 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3172 | deferred_mcp | Roboflow · Get Auto-Label Job | 807 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3174 | deferred_mcp | Roboflow · List Auto-Label Models | 872 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3176 | deferred_mcp | Roboflow · Preview Auto-Label Model | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3178 | deferred_mcp | Roboflow · Start Auto-Label Job | 4,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3180 | deferred_mcp | Roboflow · Create Asset Library Batch Processing Job | 663 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3182 | deferred_mcp | Roboflow · Get Asset Library Batch Processing Task | 136 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3184 | deferred_mcp | Roboflow · Batch Processing Guide | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3186 | deferred_mcp | Roboflow · Abort Batch Processing Job | 199 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3188 | deferred_mcp | Roboflow · Get Batch Processing Job | 237 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3190 | deferred_mcp | Roboflow · Get Batch Processing Job Logs | 312 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3192 | deferred_mcp | Roboflow · Get Batch Processing Job Recovery | 249 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3194 | deferred_mcp | Roboflow · Restart Batch Processing Job | 865 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3196 | deferred_mcp | Roboflow · List Batch Processing Jobs | 343 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3198 | deferred_mcp | Roboflow · Run Batch Processing End To End | 2,7 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3200 | deferred_mcp | Roboflow · Start Batch Processing Job | 2,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3202 | deferred_mcp | Roboflow · List Staging Batch Files | 643 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3204 | deferred_mcp | Roboflow · Get Staging Batch | 238 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3206 | deferred_mcp | Roboflow · List Staging Batches | 266 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3208 | deferred_mcp | Roboflow · Cancel Cloud Stream Source Recording | 208 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3210 | deferred_mcp | Roboflow · Get Cloud Stream Source Recording | 292 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3212 | deferred_mcp | Roboflow · Start Cloud Stream Source Recording | 320 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3214 | deferred_mcp | Roboflow · List Cloud Stream Source Recordings | 240 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3216 | deferred_mcp | Roboflow · Subscribe to Cloud Streaming Job Results | 480 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3218 | deferred_mcp | Roboflow · Cancel Cloud Stream Job | 133 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3220 | deferred_mcp | Roboflow · Start Workspace Cloud Stream Job | 1,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3222 | deferred_mcp | Roboflow · Get Cloud Stream Job | 150 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3224 | deferred_mcp | Roboflow · Set Cloud Stream Job Schedule | 561 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3226 | deferred_mcp | Roboflow · List Cloud Stream Jobs | 127 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3228 | deferred_mcp | Roboflow · Start Shared Cloud Stream Workflow Job | 437 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3230 | deferred_mcp | Roboflow · Preview Shared Cloud Stream | 213 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3232 | deferred_mcp | Roboflow · List Shared Cloud Streams | 127 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3234 | deferred_mcp | Roboflow · List Workspace Cloud Stream Sources | 89 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3236 | deferred_mcp | Roboflow · Connect Cloud Storage | 3,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3238 | deferred_mcp | Roboflow · Delete Credential | 125 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3240 | deferred_mcp | Roboflow · List Credentials | 125 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3242 | deferred_mcp | Roboflow · Rebalance Dataset Splits | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3244 | deferred_mcp | Roboflow · Create Datasource | 2,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3246 | deferred_mcp | Roboflow · Delete Datasource | 125 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3248 | deferred_mcp | Roboflow · Get Datasource | 135 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3250 | deferred_mcp | Roboflow · Get Datasource Job | 640 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3252 | deferred_mcp | Roboflow · Trigger Datasource Run | 379 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3254 | deferred_mcp | Roboflow · Update Datasource | 1,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3256 | deferred_mcp | Roboflow · Validate Datasource | 215 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3258 | deferred_mcp | Roboflow · List Datasources | 155 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3260 | deferred_mcp | Roboflow · Add Devices To Group | 174 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3262 | deferred_mcp | Roboflow · Create Device Group | 259 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3264 | deferred_mcp | Roboflow · Delete Device Group | 116 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3266 | deferred_mcp | Roboflow · Get Device Group | 105 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3268 | deferred_mcp | Roboflow · Get Device Group Config | 113 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3270 | deferred_mcp | Roboflow · List Device Groups | 82 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3272 | deferred_mcp | Roboflow · Remove Devices From Group | 177 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3274 | deferred_mcp | Roboflow · Update Device Group | 351 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3276 | deferred_mcp | Roboflow · Update Device Group Config | 176 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3278 | deferred_mcp | Roboflow · Apply Pending Config | 226 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3280 | deferred_mcp | Roboflow · Create Device | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3282 | deferred_mcp | Roboflow · Delete Device | 152 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3284 | deferred_mcp | Roboflow · Discover Device Cameras | 262 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3286 | deferred_mcp | Roboflow · Get Device | 351 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3288 | deferred_mcp | Roboflow · Get Device Config | 788 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3290 | deferred_mcp | Roboflow · Get Device Config History | 273 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3292 | deferred_mcp | Roboflow · Get Default Device Config | 310 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3294 | deferred_mcp | Roboflow · Get Device Deployments | 774 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3296 | deferred_mcp | Roboflow · Get Event Store Stats | 803 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3298 | deferred_mcp | Roboflow · Get Device Events | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3300 | deferred_mcp | Roboflow · Get Exception Occurrences | 549 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3302 | deferred_mcp | Roboflow · Get Device Inference Versions | 180 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3304 | deferred_mcp | Roboflow · Get Device Logs | 470 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3306 | deferred_mcp | Roboflow · Get PLC Relay Status | 715 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3308 | deferred_mcp | Roboflow · Get Device Secure Gateway Status | 292 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3310 | deferred_mcp | Roboflow · Get Service Metric Series | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3312 | deferred_mcp | Roboflow · Get Device Services | 1,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3314 | deferred_mcp | Roboflow · Get Device Snapshot | 611 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3316 | deferred_mcp | Roboflow · Get Device Stream Options | 108 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3318 | deferred_mcp | Roboflow · Get Device Telemetry | 814 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3320 | deferred_mcp | Roboflow · List Devices | 223 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3322 | deferred_mcp | Roboflow · List Workspace Device Events | 541 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3324 | deferred_mcp | Roboflow · Set Device Migration Opt-Out | 489 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3326 | deferred_mcp | Roboflow · Build OS Image | 582 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3328 | deferred_mcp | Roboflow · Get OS Image Job | 655 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3330 | deferred_mcp | Roboflow · Get Provisioning QR | 188 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3332 | deferred_mcp | Roboflow · Redeploy Device | 183 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3334 | deferred_mcp | Roboflow · Restart Device Inference | 273 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3336 | deferred_mcp | Roboflow · Restart Device Camera PoE Port | 610 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3338 | deferred_mcp | Roboflow · Send Device Command | 1,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3340 | deferred_mcp | Roboflow · Set Device Service Version | 795 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3342 | deferred_mcp | Roboflow · Snooze Device Alerts | 140 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3344 | deferred_mcp | Roboflow · Capture Stream Frame | 448 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3346 | deferred_mcp | Roboflow · Create Device Stream | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3348 | deferred_mcp | Roboflow · Delete Device Stream | 238 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3350 | deferred_mcp | Roboflow · Get Device Stream | 312 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3352 | deferred_mcp | Roboflow · List Device Streams | 489 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3354 | deferred_mcp | Roboflow · Pause Device Stream | 437 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3356 | deferred_mcp | Roboflow · Resume Device Stream | 456 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3358 | deferred_mcp | Roboflow · Sample Stream Frame | 480 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3360 | deferred_mcp | Roboflow · Terminate Device Stream | 613 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3362 | deferred_mcp | Roboflow · Trigger Device Stream | 538 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3364 | deferred_mcp | Roboflow · Update Device Stream | 329 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3366 | deferred_mcp | Roboflow · Update Device | 668 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3368 | deferred_mcp | Roboflow · Update Device Config | 2,3 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3370 | deferred_mcp | Roboflow · Update Default Device Config | 323 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3372 | deferred_mcp | Roboflow · List Folders | 409 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3374 | deferred_mcp | Roboflow · Get AWS Storage Credential Setup Link | 481 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3376 | deferred_mcp | Roboflow · Prepare Image or Video ZIP Upload | 2,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3378 | deferred_mcp | Roboflow · Upload Attached Images or Videos | 2,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3380 | deferred_mcp | Roboflow · Get Image or Video ZIP Upload Status | 1,7 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3382 | deferred_mcp | Roboflow · Add Images to Project | 1,8 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3384 | deferred_mcp | Roboflow · Batch Update Source Metadata | 364 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3386 | deferred_mcp | Roboflow · Get Image Upload Screening Status | 419 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3388 | deferred_mcp | Roboflow · Search Project Images | 1,4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3390 | deferred_mcp | Roboflow · Update Source Metadata | 619 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3392 | deferred_mcp | Roboflow · Search Workspace Images | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3394 | deferred_mcp | Roboflow · List Roboflow Skills | 232 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3396 | deferred_mcp | Roboflow · Analyze Image or Video | 593 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3398 | deferred_mcp | Roboflow · Trim Video for Analysis | 621 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3400 | deferred_mcp | Roboflow · Upload Media for Analysis | 743 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3402 | deferred_mcp | Roboflow · Finalize Media Upload | 881 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3404 | deferred_mcp | Roboflow · Send Product Feedback | 329 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3406 | deferred_mcp | Roboflow · Check Model Evaluation Compatibility | 619 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3408 | deferred_mcp | Roboflow · Compare Model Evaluations | 1,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3410 | deferred_mcp | Roboflow · Start Model Evaluation | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3412 | deferred_mcp | Roboflow · Get Model Evaluation | 553 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3414 | deferred_mcp | Roboflow · Get Evaluation Confidence Sweep | 182 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3416 | deferred_mcp | Roboflow · Get Evaluation Confusion Matrix | 361 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3418 | deferred_mcp | Roboflow · Get Evaluation Image Predictions | 842 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3420 | deferred_mcp | Roboflow · Get Evaluation mAP Results | 179 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3422 | deferred_mcp | Roboflow · Get Evaluation Performance by Class | 237 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3424 | deferred_mcp | Roboflow · Get Evaluation Recommendations | 483 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3426 | deferred_mcp | Roboflow · Get Evaluation Vector Analysis | 354 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3428 | deferred_mcp | Roboflow · List Model Evaluations | 812 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3430 | deferred_mcp | Roboflow · Custom Weights Upload Guide | 665 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3432 | deferred_mcp | Roboflow · Get Model | 187 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3434 | deferred_mcp | Roboflow · Run Model Inference | 508 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3436 | deferred_mcp | Roboflow · List Models | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3438 | deferred_mcp | Roboflow · Star NAS Model | 290 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3440 | deferred_mcp | Roboflow · Get Trained Model Weights Download URL | 662 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3442 | deferred_mcp | Roboflow · Get Playground Model | 324 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3444 | deferred_mcp | Roboflow · List Playground Models | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3446 | deferred_mcp | Roboflow · Run Playground Models | 810 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3448 | deferred_mcp | Roboflow · See Preview Frames | 622 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3450 | deferred_mcp | Roboflow · Configure Project Deployment Active Learning | 342 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3452 | deferred_mcp | Roboflow · Disable Project Deployment Active Learning | 144 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3454 | deferred_mcp | Roboflow · Enable Project Deployment Active Learning | 140 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3456 | deferred_mcp | Roboflow · Get Project Deployment | 776 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3458 | deferred_mcp | Roboflow · Launch Project Deployment | 1,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3460 | deferred_mcp | Roboflow · List Project Deployment Review Queues | 525 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3462 | deferred_mcp | Roboflow · Preview Project Deployment | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3464 | deferred_mcp | Roboflow · Run Project Deployment | 276 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3466 | deferred_mcp | Roboflow · Set Project Deployment Model | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3468 | deferred_mcp | Roboflow · Create Project | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3470 | deferred_mcp | Roboflow · Delete Project | 262 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3472 | deferred_mcp | Roboflow · Fork Universe Project | 508 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3474 | deferred_mcp | Roboflow · Get Project | 259 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3476 | deferred_mcp | Roboflow · Get Project Health | 384 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3478 | deferred_mcp | Roboflow · List Projects | 251 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3480 | deferred_mcp | Roboflow · Read Roboflow Skill | 257 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3482 | deferred_mcp | Roboflow · Connect Camera Stream | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3484 | deferred_mcp | Roboflow · Preview Workflow on Camera | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3486 | deferred_mcp | Roboflow · Read Camera Preview | 436 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3488 | deferred_mcp | Roboflow · Stop Camera Preview | 610 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3490 | deferred_mcp | Roboflow · Cancel Training | 442 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3492 | deferred_mcp | Roboflow · Create Training | 4 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3494 | deferred_mcp | Roboflow · Delete Training | 340 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3496 | deferred_mcp | Roboflow · Describe Train Recipe | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3498 | deferred_mcp | Roboflow · Get Training | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3500 | deferred_mcp | Roboflow · List Trainings | 426 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3502 | deferred_mcp | Roboflow · Stop Training | 362 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3504 | deferred_mcp | Roboflow · List Trash | 160 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3506 | deferred_mcp | Roboflow · Restore Project From Trash | 171 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3508 | deferred_mcp | Roboflow · Restore Training From Trash | 174 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3510 | deferred_mcp | Roboflow · Restore Version From Trash | 241 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3512 | deferred_mcp | Roboflow · Restore Workflow From Trash | 172 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3514 | deferred_mcp | Roboflow · Get TensorRT Model Settings | 202 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3516 | deferred_mcp | Roboflow · Quote TensorRT Compilation | 375 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3518 | deferred_mcp | Roboflow · Request TensorRT Compilation | 401 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3520 | deferred_mcp | Roboflow · Get TensorRT Fleet Settings | 219 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3522 | deferred_mcp | Roboflow · Get TensorRT Compilation Status | 216 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3524 | deferred_mcp | Roboflow · Search Universe Dataset Images | 306 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3526 | deferred_mcp | Roboflow · Search Roboflow Universe | 458 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3528 | deferred_mcp | Roboflow · Delete Dataset Version | 292 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3530 | deferred_mcp | Roboflow · Export Dataset Version | 701 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3532 | deferred_mcp | Roboflow · Generate Dataset Version | 6,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3534 | deferred_mcp | Roboflow · Get Dataset Version | 668 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3536 | deferred_mcp | Roboflow · Get Video Pull Source Capabilities | 88 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3538 | deferred_mcp | Roboflow · Create Video Pull Source | 604 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3540 | deferred_mcp | Roboflow · Get Video Pull Source | 116 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3542 | deferred_mcp | Roboflow · Update Video Pull Source | 555 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3544 | deferred_mcp | Roboflow · Annotate Video Segments | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3546 | deferred_mcp | Roboflow · Prepare Video Upload | 1,5 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3548 | deferred_mcp | Roboflow · Get Video Upload Status | 767 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3550 | deferred_mcp | Roboflow · Comment on Vision Event | 698 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3552 | deferred_mcp | Roboflow · Delete Vision Event Comment | 622 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3554 | deferred_mcp | Roboflow · Edit Vision Event Comment | 680 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3556 | deferred_mcp | Roboflow · List Vision Event Comments | 781 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3558 | deferred_mcp | Roboflow · Get Vision Event Custom Metadata Schema | 318 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3560 | deferred_mcp | Roboflow · Delete Vision Events | 489 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3562 | deferred_mcp | Roboflow · Get Vision Event Image Metadata Schema | 442 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3564 | deferred_mcp | Roboflow · Query Vision Events | 2,9 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3566 | deferred_mcp | Roboflow · Create Vision Event Saved Filter | 995 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3568 | deferred_mcp | Roboflow · Delete Vision Event Saved Filter | 259 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3570 | deferred_mcp | Roboflow · Get Vision Event Saved Filter | 161 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3572 | deferred_mcp | Roboflow · Update Vision Event Saved Filter | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3574 | deferred_mcp | Roboflow · List Vision Event Saved Filters | 281 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3576 | deferred_mcp | Roboflow · Archive Vision Event Use Case | 237 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3578 | deferred_mcp | Roboflow · Replace Vision Event Use Case Checklists | 621 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3580 | deferred_mcp | Roboflow · Create Vision Event Use Case | 359 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3582 | deferred_mcp | Roboflow · Set Vision Event Use Case Folders | 453 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3584 | deferred_mcp | Roboflow · Rename Vision Event Use Case | 185 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3586 | deferred_mcp | Roboflow · Unarchive Vision Event Use Case | 172 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3588 | deferred_mcp | Roboflow · List Vision Event Use Cases | 423 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3590 | deferred_mcp | Roboflow · Get Workflow Block Schema | 245 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3592 | deferred_mcp | Roboflow · List Workflow Blocks | 309 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3594 | deferred_mcp | Roboflow · Get Workflow Branch | 246 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3596 | deferred_mcp | Roboflow · Merge Workflow Branch | 701 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3598 | deferred_mcp | Roboflow · Preview Workflow Branch Merge | 307 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3600 | deferred_mcp | Roboflow · List Workflow Branches | 223 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3602 | deferred_mcp | Roboflow · List Workflow Deploy Gates | 121 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3604 | deferred_mcp | Roboflow · Get Workflow Deploy Gates API Schema | 78 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3606 | deferred_mcp | Roboflow · List Workspace Workflow Deploy Gates | 136 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3608 | deferred_mcp | Roboflow · List Workflow Eval Deploy Checks | 177 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3610 | deferred_mcp | Roboflow · Get Workflow Eval Deploy Gate | 125 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3612 | deferred_mcp | Roboflow · Set New Eval Check Thresholds | 199 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3614 | deferred_mcp | Roboflow · Update Workflow Eval Gate Thresholds | 271 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3616 | deferred_mcp | Roboflow · Remove Workflow Eval Deploy Gate | 125 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3618 | deferred_mcp | Roboflow · Set Workflow Eval Deploy Gate | 415 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3620 | deferred_mcp | Roboflow · Get Evals Agent Manifest | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3622 | deferred_mcp | Roboflow · Get Evals Agent Resource | 312 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3624 | deferred_mcp | Roboflow · List Evals Agent Resources | 135 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3626 | deferred_mcp | Roboflow · Suggest Workflow Eval Bindings | 401 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3628 | deferred_mcp | Roboflow · Validate Workflow Eval Bindings | 520 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3630 | deferred_mcp | Roboflow · Describe Evals Capabilities | 207 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3632 | deferred_mcp | Roboflow · Prepare Eval Case Image Upload | 649 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3634 | deferred_mcp | Roboflow · Complete Eval Case Image Upload | 566 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3636 | deferred_mcp | Roboflow · Get Eval Case Import | 230 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3638 | deferred_mcp | Roboflow · List Eval Case Preparation Outputs | 627 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3640 | deferred_mcp | Roboflow · Get Eval Case Preparation | 205 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3642 | deferred_mcp | Roboflow · Resume Eval Case Preparation | 157 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3644 | deferred_mcp | Roboflow · Start Eval Case Preparation | 666 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3646 | deferred_mcp | Roboflow · Create Eval Dataset Case | 759 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3648 | deferred_mcp | Roboflow · Delete Eval Dataset Case | 326 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3650 | deferred_mcp | Roboflow · Get Eval Dataset Case | 154 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3652 | deferred_mcp | Roboflow · Import Eval Dataset Cases | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3654 | deferred_mcp | Roboflow · List Eval Dataset Cases | 389 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3656 | deferred_mcp | Roboflow · Replace Eval Dataset Case | 730 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3658 | deferred_mcp | Roboflow · Create Workflow Eval | 1,2 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3660 | deferred_mcp | Roboflow · List Specs Compatible with Eval Dataset | 229 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3662 | deferred_mcp | Roboflow · Create Eval Dataset | 506 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3664 | deferred_mcp | Roboflow · Get Eval Dataset | 129 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3666 | deferred_mcp | Roboflow · List Eval Datasets | 187 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3668 | deferred_mcp | Roboflow · Search Eval Dataset Cases | 614 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3670 | deferred_mcp | Roboflow · Update Eval Dataset | 256 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3672 | deferred_mcp | Roboflow · Change Eval Dataset Contract | 400 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3674 | deferred_mcp | Roboflow · Delete Workflow Eval | 481 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3676 | deferred_mcp | Roboflow · Cancel Workflow Eval Embedding Analysis | 202 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3678 | deferred_mcp | Roboflow · Get Workflow Eval Embedding Analysis | 456 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3680 | deferred_mcp | Roboflow · Start Workflow Eval Embedding Analysis | 528 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3682 | deferred_mcp | Roboflow · Get Eval Evaluator | 136 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3684 | deferred_mcp | Roboflow · List Eval Evaluators | 237 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3686 | deferred_mcp | Roboflow · Get Workflow Eval Execution Configuration | 174 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3688 | deferred_mcp | Roboflow · Get Workflow Eval Execution | 362 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3690 | deferred_mcp | Roboflow · List Workflow Eval Input Cases | 390 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3692 | deferred_mcp | Roboflow · List Workflow Eval Executions | 136 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3694 | deferred_mcp | Roboflow · Submit Workflow Eval Capture | 635 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3696 | deferred_mcp | Roboflow · Renew Workflow Eval Export Download URL | 182 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3698 | deferred_mcp | Roboflow · Get Workflow Eval Export Job | 199 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3700 | deferred_mcp | Roboflow · Export Workflow Eval Results | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3702 | deferred_mcp | Roboflow · Get Workflow Eval | 270 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3704 | deferred_mcp | Roboflow · List Evals | 321 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3706 | deferred_mcp | Roboflow · Estimate Eval Model Comparison | 638 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3708 | deferred_mcp | Roboflow · Get Eval Model Comparison | 270 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3710 | deferred_mcp | Roboflow · Rank Eval Model Comparison | 451 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3712 | deferred_mcp | Roboflow · Start Eval Model Comparison | 770 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3714 | deferred_mcp | Roboflow · Get Evals OpenAPI | 138 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3716 | deferred_mcp | Roboflow · Get Evals Operation | 166 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3718 | deferred_mcp | Roboflow · Get Workflow Eval Case Result | 370 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3720 | deferred_mcp | Roboflow · List Workflow Eval Case Results | 724 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3722 | deferred_mcp | Roboflow · Compare Workflow Eval Executions | 368 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3724 | deferred_mcp | Roboflow · Get Workflow Eval Results Overview | 282 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3726 | deferred_mcp | Roboflow · Cancel Workflow Eval Run | 135 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3728 | deferred_mcp | Roboflow · Get Workflow Eval Run Configuration | 146 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3730 | deferred_mcp | Roboflow · Delete Workflow Eval Run | 298 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3732 | deferred_mcp | Roboflow · Get Workflow Eval Run | 892 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3734 | deferred_mcp | Roboflow · List Eval Runs | 262 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3736 | deferred_mcp | Roboflow · Replay Workflow Eval Run | 611 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3738 | deferred_mcp | Roboflow · Rescore Workflow Eval Run | 448 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3740 | deferred_mcp | Roboflow · Retry Failed Workflow Eval Cases | 362 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3742 | deferred_mcp | Roboflow · Start Workflow Eval Run | 886 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3744 | deferred_mcp | Roboflow · Get Evals Authoring Schema | 240 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3746 | deferred_mcp | Roboflow · List Eval Datasets Compatible with Spec | 215 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3748 | deferred_mcp | Roboflow · Create Workflow Eval Spec | 491 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3750 | deferred_mcp | Roboflow · Get Workflow Eval Spec | 105 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3752 | deferred_mcp | Roboflow · List Workflow Eval Specs | 180 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3754 | deferred_mcp | Roboflow · Update Workflow Eval Spec | 329 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3756 | deferred_mcp | Roboflow · Validate Workflow Eval Spec | 147 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3758 | deferred_mcp | Roboflow · Test Workflow Eval on Examples | 988 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3760 | deferred_mcp | Roboflow · Update Workflow Eval | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3762 | deferred_mcp | Roboflow · Get Manual Approval Deploy Gate | 121 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3764 | deferred_mcp | Roboflow · Remove Manual Approval Deploy Gate | 129 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3766 | deferred_mcp | Roboflow · Set Manual Approval Deploy Gate | 398 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3768 | deferred_mcp | Roboflow · Run Workflow Specification | 586 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3770 | deferred_mcp | Roboflow · Validate Workflow Specification | 1,6 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3772 | deferred_mcp | Roboflow · Get Workflow Version Approval | 154 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3774 | deferred_mcp | Roboflow · List Workflow Version Approvals | 127 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3776 | deferred_mcp | Roboflow · Deploy Workflow Version | 329 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3778 | deferred_mcp | Roboflow · Get Workflow Version Deploy Gates | 163 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3780 | deferred_mcp | Roboflow · Run Workflow Version Deploy Gates | 332 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3782 | deferred_mcp | Roboflow · Save Workflow Version | 757 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3784 | deferred_mcp | Roboflow · Create Workflow | 528 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3786 | deferred_mcp | Roboflow · Delete Workflow | 224 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3788 | deferred_mcp | Roboflow · Get Workflow | 288 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3790 | deferred_mcp | Roboflow · List Workflows | 202 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3792 | deferred_mcp | Roboflow · Preview Workflow | 1,1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3794 | deferred_mcp | Roboflow · Run Workflow | 456 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3796 | deferred_mcp | Roboflow · Update Workflow | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3798 | deferred_mcp | Roboflow · Create Workspace Announcement | 594 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3800 | deferred_mcp | Roboflow · Delete Workspace Announcement | 198 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3802 | deferred_mcp | Roboflow · List Workspace Announcements | 354 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3804 | deferred_mcp | Roboflow · Update Workspace Announcement | 608 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3806 | deferred_mcp | Scholar Gateway · Scholar Gateway Search | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3808 | deferred_mcp | SciSpace · Add Column to Papers Table | 395 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 3810 | deferred_mcp | SciSpace · Extract data from papers | 939 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 3812 | deferred_mcp | SciSpace · Get paper details | 351 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 3814 | deferred_mcp | SciSpace · Search papers | 843 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 3816 | deferred_mcp | SciSpace · Search Academic Papers | 301 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 3818 | deferred_mcp | SciSpace · Show paper table | 778 | functional_overlap | mapped | researcher, oa-resolver e web-search-researcher |
| 3820 | deferred_mcp | Supabase · Apply migration | 361 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3822 | deferred_mcp | Supabase · Create branch | 411 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3824 | deferred_mcp | Supabase · create_edge_function_secret | 271 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3826 | deferred_mcp | Supabase · Create notebook | 1,7 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3828 | deferred_mcp | Supabase · Create project | 593 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3830 | deferred_mcp | Supabase · Delete branch | 105 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3832 | deferred_mcp | Supabase · Delete feedback | 237 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3834 | deferred_mcp | Supabase · Delete notebook | 204 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3836 | deferred_mcp | Supabase · Deploy Edge Function | 701 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3838 | deferred_mcp | Supabase · Execute SQL | 345 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3840 | deferred_mcp | Supabase · Generate TypeScript types | 198 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3842 | deferred_mcp | Supabase · Get project advisors | 270 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3844 | deferred_mcp | Supabase · Get Edge Function | 143 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3846 | deferred_mcp | Supabase · Get project issues | 375 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3848 | deferred_mcp | Supabase · Get notebook | 229 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3850 | deferred_mcp | Supabase · Get organization details | 129 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3852 | deferred_mcp | Supabase · Get project details | 188 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3854 | deferred_mcp | Supabase · Get project URL | 108 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3856 | deferred_mcp | Supabase · Get publishable keys | 270 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3858 | deferred_mcp | Supabase · List branches | 165 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3860 | deferred_mcp | Supabase · List Edge Functions | 116 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3862 | deferred_mcp | Supabase · List extensions | 110 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3864 | deferred_mcp | Supabase · List migrations | 110 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3866 | deferred_mcp | Supabase · List notebooks | 141 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3868 | deferred_mcp | Supabase · List organizations | 96 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3870 | deferred_mcp | Supabase · List projects | 122 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3872 | deferred_mcp | Supabase · List tables | 321 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3874 | deferred_mcp | Supabase · Merge branch | 124 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3876 | deferred_mcp | Supabase · Pause project | 105 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3878 | deferred_mcp | Supabase · Query project logs | 1 mil | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3880 | deferred_mcp | Supabase · Rebase branch | 155 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3882 | deferred_mcp | Supabase · Reset branch | 176 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3884 | deferred_mcp | Supabase · Restore project | 107 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3886 | deferred_mcp | Supabase · Run notebook | 947 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3888 | deferred_mcp | Supabase · Search docs | 900 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
| 3890 | deferred_mcp | Supabase · Submit feedback | 301 | out_of_scope | mapped | serviço SaaS externo; exige conta/chave e consentimento |
