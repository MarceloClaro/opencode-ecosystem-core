# Próximas unidades

Não fazem parte desta entrega. U3, U4 e U6 mexem em arquivos (guias, `opencode.json`, `cli.py` e
`orchestrator.py`) que têm mudanças locais ainda não publicadas pelo autor; fazê-las agora criaria conflito.

| Unidade | Problema | Melhoria | Aceite | Confiança |
|---|---|---|---|---|
| U3 Contagens | O README traz 456 agentes e 48 comandos; os guias e o `opencode.json`, 341 e 40. `scripts/reconcile_operational_docs.py --check` termina com código 2: faltam os marcadores `core-state` no README | Uma única fonte para os totais e conferência no CI | O comando termina com 0 | 🟢 |
| U4 CLI | `tests/test_r120_cli_pesquisa_command.py` e `tests/test_r644_network_surface.py` chamam `_parse_pesquisa_flags` e `_cmd_network`, que não existem em `marceloclaro/cli.py` | Restaurar as funções ou aposentar os testes, registrando a decisão | Os dois arquivos passam | 🟢 |
| U5 Typer | 40 falhas `'TyperOption' object has no attribute 'type'` com typer 0.29.1 e click 8.4.2. `requirements.txt` fixa o click e não fixa o typer | Achar um par compatível e fixar os dois | As 40 falhas somem | 🟡 causa não investigada |
| U6 Orquestrador | `marceloclaro/orchestrator.py` tem 4.982 linhas, quase todas em uma classe | Extrair um grupo por vez (`runai_*`, `reversa_*`, `integration_*`), mantendo métodos de repasse | Os testes do grupo passam antes e depois | 🟢 |
| U7 Cópias antigas | Quatro cópias de `opencode.json` versionadas na raiz | Retirar do controle de versão; o histórico do git as preserva | `git ls-files 'opencode.json.b*'` vazio | 🟢 |
| U8 Nomes repetidos | `QUICKSTART.md` e `quickstart.md` convivem na raiz. No Windows, um sobrescreve o outro | Unir os dois em um | O clone no Windows fica sem mudanças pendentes | 🟢 |

As correções do Datajud e do gerador de artigos estão no ramo `claude/integridade-saidas-simuladas` (PR 14, fechado
sem merge em 01/01/2027). Elas não estão no `main`.
