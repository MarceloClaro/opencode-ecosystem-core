# U2 — Desenho

Arquivo: `airam.py`. Só biblioteca padrão.

- `gerar_ficha_pip(aluno: dict, destino: str | os.PathLike | None = None) -> pathlib.Path`
  - Nome: `ficha_pip_aluno_<id>.md`, com o `id` reduzido a letras, números, `_` e `-`.
    `id` ausente ou vazio depois disso gera `ValueError`.
  - Crie o arquivo com modo exclusivo (`"x"`) e tente o próximo sufixo em `FileExistsError`.
  - Codificação UTF-8.
- Seções da ficha: identificação; desempenho; dificuldades observadas; objetivos; estratégias;
  acompanhamento; responsáveis. Só as duas primeiras usam dados; as demais saem com `[PREENCHER]`.
- Opção 4: lê os alunos de `educ_system.app.DB["alunos"]` com import dentro da opção, mostra a lista
  marcada como demonstração, pede o id e chama a função. Se o import falhar, explica e volta ao menu.
- Não altere `educ_system/`. Não acrescente dados de alunos ao código.
