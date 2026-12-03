# SPEC-935-R1390 — runtime científico seguro e caminho de desbloqueio planetário

## Objetivo
Mitigar a ausência de GeoPandas, Rasterio e Astropy no Python do sistema sem danificar o Python gerenciado pela distribuição, e pesquisar uma rota lícita e reproduzível para testes de ciência planetária/SBN.

## Escopo autorizado
- Criar um ambiente Python combinado e isolado em `/tmp/opencode/domain-runtimes/science-unified` com GeoPandas, Rasterio, Astropy e pytest em versões fixadas.
- Reexecutar os smoke tests sintéticos existentes de Earth observation e astronomia nesse ambiente.
- Consultar somente fontes públicas oficiais para licenças, termos, proveniência e disponibilidade dos dados SBN.
- Manter os clones SBN e dados reais fora de execução/download até documentação suficiente de licença/termos e autorização de uso estar registrada.

## Proteções e não objetivos
- Não instalar via `sudo`, apt, `--break-system-packages`, `uv pip --system` ou no `site-packages` de `/usr/bin/python3`.
- Não alterar arquivos de configuração global do Python, shell ou OpenCode.
- Não contatar mantenedores/terceiros, baixar dados/dumps, executar código dos clones, acessar banco/serviços, usar AWS ou publicar endpoints.
- Ambiente combinado é uma alternativa de uso ao Python do sistema, não uma alegação de que o Python-base passou a conter esses pacotes.

## Critérios de aceitação
- AC1: registrar estado do Python-base e o motivo técnico de não alterar o ambiente externamente gerenciado.
- AC2: antes da instalação, os smoke tests no novo venv falham por ausência das bibliotecas-alvo (RED observado).
- AC3: instalar somente wheels binários, com versões principais `geopandas==1.2.0`, `rasterio==1.5.2`, `astropy==8.0.3` e `pytest==9.2.0`.
- AC4: os smoke tests Earth observation e astronomia passam no ambiente combinado e `uv pip check` aprova a consistência.
- AC5: gerar lock reproduzível e registrar SHA-256.
- AC6: concluir pesquisa documental SBN com URLs primárias e distinguir disponibilidade pública, proveniência/citação e licença/autorização.
- AC7: nenhum clone SBN, dado real, dump, serviço externo de execução ou recurso AWS é executado/baixado; bloqueio legal/dados permanece explícito se não houver evidência suficiente.
- AC8: demonstrar que o executável `/usr/bin/python3` pode usar os pacotes por `PYTHONPATH` explícito apontando ao venv gerenciado, sem gravar no Python-base; repetir os smoke tests por esse caminho.

## Evidência de pesquisa já obtida
- A API do GitHub continua informando `license: null` para `Small-Bodies-Node/catch-apis` e `Small-Bodies-Node/sbn-survey-image-service-aws`; `/contents/LICENSE` retornou 404 para ambos na branch padrão consultada.
- O PDS SBN lista coleções de surveys com status arquivado e citações/DOIs; isso documenta origem e descoberta, mas não substitui a confirmação dos termos específicos de uso nem autoriza automaticamente o dump PostgreSQL indicado pelo CATCH.
- O bundle ATLAS “Supplemental” acessível no PDS contém documentação, não o corpus completo de imagens/metadados necessário para reproduzir o banco CATCH.
- O CFP A2A de pesquisa de termos/proveniência ficou `blocked`, sem voluntário elegível; a pesquisa primária prosseguiu sob o orquestrador, sem promoção de confiança.

## Verificação
Executar os testes existentes primeiro no venv vazio, registrar RED, instalar wheels binários, repetir os mesmos testes (GREEN), rodar `uv pip check`, gerar lock/hash e registrar observação/reflexão. A pesquisa documental não equivale a parecer jurídico nem a autorização de uso.

## Resultado observado — 2026-11-30
- Python-base: `/usr/bin/python3` 3.12.3, marcador `EXTERNALLY-MANAGED` presente, `pip` ausente; GeoPandas/Rasterio/Astropy continuam ausentes do Python-base. Não foi aplicado bypass nem feita alteração global.
- Mitigação instalada em `/tmp/opencode/domain-runtimes/science-unified/.venv` via `uv` e `--only-binary=:all:`: GeoPandas 1.2.0, Rasterio 1.5.2, Astropy 8.0.3, pytest 9.2.0 e dependências fixadas no lock. `uv pip check`: 23 pacotes compatíveis. Hash do lock: `3de7a8a80f75e4ad49ba70bf18f7378e86c50b323e2aeeda287cdeb6724f4e5c`.
- RED: ambos os smoke tests falharam no venv novo antes da instalação por `ModuleNotFoundError: numpy`. GREEN: Earth observation 2/2 e astronomia 2/2 passaram no ambiente combinado.
- Interoperabilidade com o Python-base: exportando `PYTHONPATH=/tmp/opencode/domain-runtimes/science-unified/.venv/lib/python3.12/site-packages`, `/usr/bin/python3` importou GeoPandas 1.2.0, Rasterio 1.5.2 e Astropy 8.0.3; os dois smoke suites passaram novamente (2/2 cada). Sem esse `PYTHONPATH`, o Python-base permanece inalterado e sem esses imports.
- Consulta somente leitura à API atual do GitHub: ambos os repositórios SBN seguem com `license: null`; consulta a `LICENSE` retornou 404. Nenhum código dos clones foi executado.
- Fontes PDS-SBN consultadas identificam CSS, NEAT e Spacewatch como coleções arquivadas com identificadores/citações/DOIs. O material público confirma descoberta/proveniência, não os termos completos de uso para reprodução local do CATCH nem autorização do dump. O bundle ATLAS supplemental encontrado lista apenas documentos; não supre os metadados do banco CATCH. Acesso direto programático aos caminhos de arquivo testados retornou 403, portanto nenhum produto/dado foi baixado.
- O CFP A2A para revisão jurídica/proveniência ficou `blocked` sem voluntário; nenhum agente foi atribuído. Não houve contato com mantenedores.
- Estado: AC1–AC5 e AC8 atendidos para a mitigação de runtime; AC6 concluído como pesquisa de fontes, sem equivaler a licença; AC7 atendido. **O desbloqueio da execução dos clones e do domínio SBN continua pendente.**
