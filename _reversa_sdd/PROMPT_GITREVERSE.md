# Gitreverse: OpenCode Ecosystem Core

> Prompt obtido por engenharia reversa do `main` (commit `8b67ad21`, 01/01/2027).
> Descreve o que o código faz, não o que a documentação promete.
> Marcas: 🟢 conferido no código · 🟡 inferido · 🔴 lacuna.

## O prompt

Construa o **OpenCode Ecosystem Core**: um sistema local em Python 3.12, operado pelo OpenCode CLI,
que recebe uma tarefa em português, escolhe os agentes e as ferramentas adequados, executa, confere o
resultado com testes e guarda o que aprendeu. Um orquestrador central, `MarceloClaroOrchestrator`,
coordena tudo.

Ele precisa ter:

1. **Entrada.** 🟢 Uma CLI (`python3 -m marceloclaro.cli`) com comandos diretos e um `doctor` que
   confere a instalação, além de comandos slash definidos em `opencode.json`.
2. **Roteamento.** 🟢 Um roteador que pontua agentes por afinidade com a tarefa. Ele se inspira no
   mecanismo de atenção, mas é uma heurística de texto: não há rede neural nem treinamento. Diga isso
   na documentação.
3. **Catálogo de agentes.** 🟢 Um arquivo Markdown por agente em `agents/catalog/`, com nome,
   descrição, habilidades e ferramentas permitidas.
4. **Memória e coordenação.** 🟢 Um barramento de eventos (`mci/metabus.py`) e um quadro
   compartilhado (`mci/blackboard.py`) onde agentes publicam tarefas, resultados e reflexões.
5. **Especificação antes do código.** 🟢 Registro e verificação de specs em `sdd/` e `specs/`, com
   critérios de aceite ligados a testes em `tests/`.
6. **Ferramentas por MCP.** 🟢 Servidores declarados em `opencode.json`, agrupados em perfis de
   domínio, para carregar só o necessário em cada tarefa.
7. **Executores externos.** 🟢 Pontes para outras CLIs, entre elas o Antigravity
   (`integrations/antigravity_cli.py`). A saída delas nunca conta como verificada sem teste próprio.
8. **Domínios.** 🟢 Ciência e artigos, direito, educação e gestão escolar, geociências, vídeo,
   computação quântica, odontologia e literatura, cada um em seu pacote.

Regras que valem para todo o sistema:

- **Nada inventado.** Métrica, citação, arquivo ou execução só aparece se existir. Sem dado, o
  sistema diz que não tem.
- **Simulação é rotulada.** Resultado simulado traz `evidence_kind: "simulation"` e
  `evidence_eligible: False`, e não sustenta conclusão.
- **Sucesso só depois de conferir.** Uma mensagem de "gerado" exige que o arquivo exista.
- **Mesma entrada, mesmo resultado.** Onde houver sorteio legítimo, a semente é configurável.
- **Segredos e dados pessoais ficam fora do repositório.**

## Retrato medido

| Item | Valor no `main` | Como medir |
|---|---|---|
| Agentes em `opencode.json` | 341 | chave `agent` |
| Arquivos em `agents/catalog/` | 347 | `*.md` |
| Servidores MCP | 28 | chave `mcp` |
| Comandos slash | 40 | chave `command` |
| Arquivos de teste | 786 | `tests/**/test_*.py` |
| Arquivos Markdown em `specs/` | 1.096 | inclui `legacy/` |

`ARCHITECTURE.md`, `MANUAL.md` e `CLAUDE.md` concordam com os 341 agentes. O README anuncia 456 agentes
e 48 comandos, que não batem com o `opencode.json` do `main`. Ver a unidade U3 no [backlog](backlog.md).

## Melhorias para completar o ecossistema

| Unidade | O que resolve | Situação |
|---|---|---|
| [U1 notas-honestas](notas-honestas/requirements.md) | Notas de ideias científicas saem de sorteio | Nesta entrega |
| [U2 ficha-pip](ficha-pip/requirements.md) | Menu escolar anuncia PDFs que não cria | Nesta entrega |
| [U3 a U8](backlog.md) | Contagens, CLI, orquestrador, cópias antigas | Próximas etapas |
