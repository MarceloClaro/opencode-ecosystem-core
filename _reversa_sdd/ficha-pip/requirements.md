# U2 — Ficha PIP de verdade no AiramVeras

## Problema 🟢

- A opção 4 de `airam.py` imprime "✅ Ficha PIP gerada com sucesso em: /reports/ficha_pip_aluno_102.pdf"
  sem criar arquivo algum.
- A opção 2 mostra números fixos (138 alunos, 89,4%) como se fossem diagnóstico.
- A opção 3 lista alunos fictícios sem dizer que são fictícios.

## Requisitos

- **RF1** `gerar_ficha_pip(aluno, destino=None) -> Path` cria um arquivo Markdown e devolve o caminho.
- **RF2** A ficha traz nome, frequência, média e situação recebidos em `aluno`. O que não foi recebido
  sai como `[PREENCHER]`. Ela nunca sugere diagnóstico, CID ou laudo.
- **RF3** A ficha avisa que é um rascunho e precisa de revisão da equipe pedagógica.
- **RF4** O destino padrão fica fora do repositório: `AIRAM_FICHAS_DIR`, se definida, ou
  `~/airam_fichas`. A pasta é criada se não existir.
- **RF5** Uma ficha existente não é sobrescrita: a nova recebe sufixo `_2`, `_3`, e assim por diante.
- **RF6** O nome do arquivo usa só o `id` do aluno, não o nome, e um `id` com `/` ou `..` não pode
  levar o arquivo para fora da pasta de destino.
- **RF7** A opção 4 só anuncia sucesso depois de conferir que o arquivo existe. Em erro, mostra o
  motivo. Ela não promete mais PDF nem prontuário AEE.
- **RF8** As opções 2 e 3 exibem "DADOS DE DEMONSTRAÇÃO".
- **RNF1** `import airam` continua sem iniciar o menu e sem exigir FastAPI.
