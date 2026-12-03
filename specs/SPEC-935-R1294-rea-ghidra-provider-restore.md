---
spec_id: SPEC-935-R1294
title: Restauração isolada do provider nativo Ghidra do REA 6.8.0
component: ambiente local (~/.local/share/opencode-core/native-rea), integrations/rea_bridge, docs/REA_GHIDRA.md
status: implemented
round_id: R1294
test_file: tests/test_r1294_rea_ghidra_provider_restore.py
---

# SPEC-935-R1294 — Restauração do provider Ghidra

## Diagnóstico

REA 6.8.0 está instalado e responde pelo gateway `ecosystem_rea`, mas sessão e
camadas reportam `native_ghidra` como indisponível
(`GHIDRA_INSTALL_DIR`/`JAVA_HOME` ausentes). O diretório isolado documentado em
`docs/REA_GHIDRA.md` não existe nesta máquina; a documentação já apontava corretamente
o org oficial `NationalSecurityAgency/ghidra`. Uma consulta inicial com grafia
incorreta (`NationalSecurityAgenda`) gerou 404 e foi corrigida antes de qualquer
download; nenhuma fonte do repositório foi alterada por esse engano.

## Critérios de aceitação executáveis

1. `R1294-ISOLATION` — Ghidra 12.1.4 oficial e Temurin JDK 21.0.12.1+1 oficial são instalados somente nos
   caminhos isolados esperados pela ponte:
   `~/.local/share/opencode-core/native-rea/ghidra_12.1.4_PUBLIC` e
   `.../jdk-21.0.12.1+1`, com `support/analyzeHeadless`, `bin/java`, `bin/javac` e
   os nativos `Ghidra/Features/Decompiler/os/linux_x86_64/{decompile,sleigh}`
   executáveis. `zipfile.extractall` não preserva bits Unix; a restauração os
   reaplica a partir de `external_attr` do ZIP oficial. Nenhum Java global é alterado.
2. `R1294-DIGEST` — Os arquivos baixados têm SHA-256 conferido contra o digest publicado pelo
   release oficial da GitHub API, e o recibo
   `~/.local/share/opencode-core/native-rea/install-receipt-r823.json` registra
   nomes, versões, URLs, hashes, licenças e data da restauração.
3. `R1294-BRIDGE` — `ReaBridge._child_environment(native_required=True)` passa a resolver os dois
   caminhos isolados sem variáveis globais; overrides explícitos inválidos
   continuam sendo rejeitados, sem fallback silencioso.
4. `R1294-CONFIG` — Nenhuma entrada `env` com `GHIDRA_INSTALL_DIR`/`JAVA_HOME` é gravada em
   `opencode.json`: a configuração permanece implícita na ponte e auditável.
5. `R1294-DOCS` — Mitigação documental: `docs/REA_GHIDRA.md` mantém o org oficial e registra que
   indisponibilidade do provider é estado explícito, não falha de descoberta.
6. `R1294-GATEWAY` — `ecosystem_rea session/layers` passa a reportar `native_ghidra` pronto e
   provider Ghidra disponível como sonda de configuração local; nenhum alvo é
   executado e nenhuma validação externa é alegada.
7. `R1294-TESTS` — Testes focais R1294 e regressão R823 passam; evidência integral é salva por
   hash fora do Git.

## Fontes e limites

- Ghidra: https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.4_build
  (Apache-2.0), asset `ghidra_12.1.4_PUBLIC_20260921.zip`,
  SHA-256 `ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db`.
- JDK: https://github.com/adoptium/temurin21-binaries/releases/tag/jdk-21.0.12.1%2B1
  (GPL-2.0 + Classpath Exception), asset
  `OpenJDK21U-jdk_x64_linux_hotspot_21.0.12.1_1.tar.gz`,
  SHA-256 `ce79869e1307ed8ee1e2baa86a412b1eb5b75d10a01006d788a6f968bcfaee94`.

Prontidão de configuração não prova análise concluída. Pseudocódigo de
descompilação não é código-fonte original nem validação dinâmica. Esta spec não
autoriza execução de binários, download de fontes não oficiais ou promoção de
confiança por autoavaliação.

## Verificação adicional: smoke test estático sem alvo externo

- Fixture: `/tmp/opencode/rea-r1294/fixture-true.bin`, cópia de `/bin/true` com
  SHA-256 `8a63c98320173f79e263115e10cefc170155e47d1fd4b5a70e4429d2699cae28`
  (26936 bytes). O arquivo **não foi executado**; `cleanup.closed=true` em todas
  as tentativas.
- `ecosystem_rea session`: provider `ghidra` `available`,
  `declared_version=12.1.4`, `verification=installation_only`; evidência integral
  `4a936b4937d6acee65de76a85c6d81fa286f756ad25b70cfac96babbffc31af0`.
- `ecosystem_rea layers`: `native_ghidra.ready=true`, 8 camadas prontas e 10
  pendentes; sonda de configuração local, não prova de execução.
- `analyze_binary` com `procedure=main` e `0x19f0` retornou `invalid_input`: o
  fixture é stripped e o endereço de entry point precisa do image base
  `0x100000`. Evidências `9201947e6c402e6590ffa3e4a3a2701a14dd924e16d59dced52cc802387bb3f2`
  e `4f3b9145f1c76289b4952541e1152957360fbefe96b8ed800b8d8700493c26d6`.
- Com `procedure=0x1019f0`, o log nativo registrou `Analysis succeeded for file`
  com Ghidra 12.1.4 e Temurin 21.0.12.1, e a sessão foi fechada. O gateway ainda
  reportou falha porque o REA 6.8.0 entregou Evidence de projeção
  (`provider.id=rea-analysis-view`, `parent_operation=analyze_function`), enquanto
  o validador espera `provider.id=ghidra`. Evidência integral
  `da1acad82b7b8c0cead1553c9acc7371a66891f7e7aa64b0f26b6f2e54ad5124`. Essa
  incompatibilidade de contrato do gateway é limitação residual documentada; não
  foi usada para enfraquecer gate nem alterar código de validação.
- Nenhuma validação externa, nenhum alvo executado e nenhuma promoção de
  confiança foram alegados.
