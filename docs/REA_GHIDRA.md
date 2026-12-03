# Análise estática nativa pelo MarceloClaro

O REA usa Ghidra 12.1.4 e JDK completo 21 isolados em
`~/.local/share/opencode-core/native-rea`. Não altera o Java padrão do sistema.
As distribuições oficiais, suas licenças e hashes estão no recibo
`install-receipt-r823.json` desse diretório; os artefatos grandes ficam fora do Git.

Para inspecionar uma função de um binário local:

```bash
python3 -m marceloclaro.cli rea analyze_binary /caminho/arquivo.elf --procedure main --timeout 180
```

No gateway MCP `ecosystem_rea`, envie:

```json
{"operation":"analyze_binary","path":"/caminho/arquivo.elf","procedure":"main","timeout_seconds":180}
```

MarceloClaro conserva a coordenação e registra a observação sem elevar confiança
por autoavaliação. A ponte admite arquivo até 128 MiB e procedimento textual até
256 caracteres. Somente chama `open_binary` com Ghidra, `analyze_function`,
`binary_session` e `close_binary`. O alvo não é executado. A função pode ser
identificada pelo símbolo ou por endereço informado pelo provider.

`analyze` permanece a análise JavaScript existente. `session` consulta identidade
e disponibilidade de providers; `status` só inspeciona arquivos/configuração e
declara `installation_only`. Descoberta não comprova análise concluída.

`GHIDRA_INSTALL_DIR` e `JAVA_HOME` explícitos têm precedência. Um override
inválido não usa instalação alternativa. Na ausência dessas variáveis, a ponte
transporta os caminhos isolados para o processo filho, inclusive no launcher
MCP. Não carrega `.env` implicitamente nem edita configurações globais de clientes.

A conclusão exige Evidence do provider e digest correspondente ao alvo.
O fechamento é comprovado por sessão posterior com `open=false`, porque o ACK
de `close_binary` é `result=null`. Timeout/cancelamento mantêm resultado de falha;
o fechamento cooperativo é blindado e limitado, seguido da limpeza do transporte.
`cleanup.closed=false` indica ausência de confirmação MCP, mesmo quando a prova
de processos mostra que a limpeza forçada terminou. Não substituir esse estado
por uma alegação de fechamento gracioso.

O gateway exporta a resposta completa em `.opencode/rea/evidence/<sha256>.json`
e entrega resumo finito com o arquivo e hash. Consulte pseudocódigo, assembly,
fluxo de valores, limitações e perfil no artefato integral. O pseudocódigo não é
código-fonte original nem valida comportamento dinâmico.

Em `outputs/core-r823`, a prova real do fixture ELF e as provas de cancelamento,
timeout e MCP estão separadas dos testes herméticos. O fixture não foi executado,
seu digest permaneceu igual e o marker de execução não foi criado. As provas são
internas; não constituem validação externa.

Fontes: [Ghidra 12.1.4 oficial](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.4_build),
[Temurin JDK 21 oficial](https://github.com/adoptium/temurin21-binaries/releases/tag/jdk-21.0.12.1%2B1),
[REA upstream](https://github.com/morluto/rea).

Restauração R1294: se `GHIDRA_INSTALL_DIR` ou `JAVA_HOME` não apontarem para
instalações absolutas completas e executáveis, o provider permanece
`not_configured` e a ponte recusa `analyze_binary`. Isso é uma mitigação
explícita, não uma falha de descoberta: não há fallback silencioso, configuração
global de cliente ou alegação de análise. O recibo
`install-receipt-r823.json` no diretório isolado registra os hashes oficiais
conferidos no download. A extração com `zipfile` exige reaplicar os bits
executáveis do ZIP; sem `Ghidra/Features/Decompiler/os/linux_x86_64/decompile`
executável a camada fica pronta, mas o provider reporta `executable_missing`.
Prontidão de configuração não comprova sessão real nem validação externa.

Smoke test R1294 (fixture ELF local, não executado, SHA-256
`8a63c98320173f79e263115e10cefc170155e47d1fd4b5a70e4429d2699cae28`): o Ghidra
12.1.4 chegou a registrar `Analysis succeeded` com Temurin 21.0.12.1 e a sessão
foi fechada, mas o gateway `analyze_binary` reportou falha porque o REA 6.8.0
devolvia uma projeção de Evidence (`rea-analysis-view`) cujo pai é
`analyze_function`, enquanto o validador exige `provider.id=ghidra`. Isso era
uma incompatibilidade de contrato do gateway, não ausência do provider; nenhum
gate foi relaxado. Detalhes e hashes em
`specs/SPEC-935-R1294-rea-ghidra-provider-restore.md`.

**Resolvido na SPEC-935-R1426.** O REA 6.8.0 anuncia `analyze_function` com
`detail: ["complete", "summary"]`; sem `detail`, entrega a visão resumida
(`rea-analysis-view`), e a Evidence nativa completa do Ghidra fica retida na
sessão. A ponte agora envia `detail: "complete"` somente quando o schema o
anuncia (REA 6.4.x continua enviando apenas `procedure`), e registra
`analysis_detail` no resultado. O validador permanece o mesmo: exige
`operation=analyze_function`, `provider.id=ghidra` com versão, digest do alvo e
vínculo de sessão Ghidra. Prova real registrada em
`install-receipt-r1426.json`: `success=true`, `analysis_detail=complete`,
provider `ghidra` 12.1.4, procedure `entry`, sessão fechada (`cleanup.closed=true`),
`response_sha256 ac6c6b58962be1c92791d9734ad136c7aff34d6e85cc3b961ddc45443928f945`.
