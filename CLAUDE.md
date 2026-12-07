# System Instructions
Responda sempre em português brasileiro (pt-BR).

# OpenCode Ecosystem Core — Manual para o Claude Code

Este arquivo é lido automaticamente pelo Claude Code sempre que ele opera neste repositório. É o guia rápido do projeto: o que é, como rodar, onde procurar mais detalhe.

## O que é este projeto

Um ecossistema de orquestração multiagente (`marceloclaro/orchestrator.py::MarceloClaroOrchestrator`) que integra: MCI (MetaBus/Blackboard/Reflexion — memória metacognitiva compartilhada), Trust Engine, Token Economy, um pipeline científico agentivo (EvoSci → Deep Research → Peer Review → Revision → Paper Composer), SDD/TDD, Loop Engineering, LLM Reduction Layer, DataKnowledgeHub e o catálogo de agentes especializados.

<!-- core-state:start -->
**341 agentes** · **28 MCPs** · **40 comandos** · **22 checks**

Inventário derivado de [opencode.json](opencode.json) e do [diagnóstico estrutural](marceloclaro/doctor.py). Contagens de configuração e checks não comprovam disponibilidade, autenticação, inferência ou validação externa.

Para conferir estes blocos, execute na raiz `.venv/bin/python scripts/reconcile_operational_docs.py --check`; para sincronizá-los, execute o mesmo comando sem `--check`.
<!-- core-state:end -->

## Comandos essenciais

```bash
# CLI interativo do orquestrador (menu com ajuda e helpdesk)
python3 -m marceloclaro.cli

# Comandos diretos
python3 -m marceloclaro.cli status     # status geral do ecossistema
python3 -m marceloclaro.cli agents     # lista agentes registrados
python3 -m marceloclaro.cli doctor     # inventário estrutural; autenticação e inferência requerem prova própria
python3 -m marceloclaro.cli helpdesk   # doctor + sugestões de correção em linguagem simples
python3 -m marceloclaro.cli ajuda      # resumo de ajuda + caminho do manual

# Regenerar a configuração do OpenCode CLI (opencode.json) após mudar agents/catalog/*.md
python3 -m integrations.opencode_cli

# Rodar a suíte de testes
python3 -m pytest tests/ -q
```

## Antes de editar código

1. Rode `python3 -m marceloclaro.cli doctor` — confere carregamento de specs, registro de evolução, memória e instalação/configuração de dependências. Um resultado estrutural aprovado não confirma autenticação, inferência nem desempenho de executores externos; `doctor --live` solicita sondagens explícitas.
2. Este projeto segue disciplina SDD/TDD real: toda mudança de peso ganha uma especificação em `specs/SPEC-935-R*.md` **antes** da implementação, e testes em `tests/test_r*.py` **antes** de considerar a tarefa concluída.
3. Nunca declare algo "superhuman", "verificado" ou "Qualis A1" sem validação externa explícita — ver `mci/metacognitive_evaluator.py::classify_metacognitive_tier()` (política já codificada) e `CORRIGENDUM.md` (histórico de alegações da própria documentação já corrigidas).

## Agentes, fontes e documentação atuais

Antes de criar subagentes, valide e persista o perfil por
`MarceloClaroOrchestrator.agent_profile_action` / `ecosystem_agent_profile`,
registre/ative pelo mesmo primário e correlacione o identificador A2A ao trabalho
externo efetivo. Não delegue diretamente para contornar o lifecycle. Perfis
ocupados e definições históricas exigem preservar o contrato existente.

Use [o índice documental](docs/README.md), [o atlas R916](docs/architecture_map.html)
e [o estado corrente R1430](docs/ESTADO_ATUAL_CORE_R1430.md). O retrato R916
permanece histórico. Não restaurar R914 ou componentes removidos apenas porque
aparecem no último commit ou em recibos.
O atlas diferencia fontes locais modificadas da base Git. Para diagramas,
edite o catálogo/fontes e regenere; não editar manualmente blocos derivados.

NotebookLM está fixado em 0.15.6; não reinstalar o checkout histórico 0.11.6.
Leia [autenticações](docs/AUTENTICACAO_CHATGPT_NOTEBOOKLM.md),
[plugins](docs/PLUGINS_LOCAIS_CORE.md) e [modelos/tokens](docs/MODELOS_E_CUSTO_DE_TOKENS.md).
O executor Claude Code CLI do Core (instalação, login e limites) está em
[Claude Code CLI no Core](docs/CLAUDE_CODE_CLI_CORE.md).
Não alterar credenciais ou provedor padrão em uma revisão documental.

## Depois de mudanças relevantes

1. Registre um ciclo por `evolution_registry.record(...)` (ver `evolution/cycles.py`). Preserve antes uma cópia do registro; `save()` reescreve o JSON. Compare todos os ciclos anteriores e campos legados após a gravação. Se houver perda, restaure a cópia e registre o ciclo em estado isolado para uma mesclagem explícita que preserve os dados originais. Não substitua o histórico por um registro vazio nem trate uma anotação manual como auditoria externa.
2. Execute os testes e gates pertinentes à alteração. Só declare a suíte
   completa aprovada quando ela tiver sido efetivamente executada e concluída;
   testes selecionados e CI local/remota possuem escopos próprios.
3. Ao commitar, restrinja o `git commit` aos arquivos do ciclo atual (pathspec explícito) — este repositório costuma ter trabalho não relacionado pendente de outras frentes; não misture.

## Retomada de trabalho (checkpoints) — R129

Sessões do Claude Code podem terminar no meio (limite de sessão/tokens do plano). Para que o trabalho **nunca** se perca:

1. **Leia a seção Estado atual de `PROGRESS.md` na raiz primeiro.** Ela aponta para as fontes correntes e orienta a retomada. A seção Arquivo histórico preserva checkpoints antigos e pendências de outras frentes; não trate a R414 como último estado do Core. Consulte também `evolution/cycles.json` e as specs e evidências da tarefa em andamento.
2. **Quebre trabalho longo em passos pequenos**, cada um commitável e verificável (spec → testes → implementação → ciclo → commit escopado). A perda máxima passa a ser o passo em andamento, não o trabalho inteiro.
3. **Atualize a orientação corrente de `PROGRESS.md` ao concluir ou pausar um passo**, preservando o arquivo histórico e registrando a evidência correspondente. Em commits escopados, inclua somente os arquivos daquele passo.
4. **Tarefas demoradas (suíte completa, downloads) rodam em background**; o estado fica persistido em commits + `PROGRESS.md`.

## Onde encontrar o quê

| Preciso de... | Onde está |
|---|---|
| Manual de uso em linguagem simples | `MANUAL.md` |
| Arquitetura técnica completa | `ARCHITECTURE.md` |
| Instalação (Windows/Linux/macOS) | `installer/README.md` |
| Instruções para agentes do OpenCode CLI | `AGENTS.md` |
| Histórico de correção de overclaims | `CORRIGENDUM.md` |
| Especificações formais (SDD) | `specs/SPEC-935-R*.md` |
| Registro de ciclos de evolução | `evolution/cycles.json` + `evolution/evo-*.md` |
| Orquestrador principal | `marceloclaro/orchestrator.py` |
| Diagnóstico/helpdesk | `marceloclaro/doctor.py` / `marceloclaro/helpdesk.py` |
