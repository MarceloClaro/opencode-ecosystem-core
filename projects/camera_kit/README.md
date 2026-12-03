# Camera Kit — CLI offline (SPEC-935-R1333)

Projeto funcional que gera artefatos para o MediaMTX a partir de uma
configuração local **sem senha**. A credencial nunca vem do JSON: a CLI lê a
variável indicada em `secret_env` e grava a URL RTSP somente em
`mediamtx.env`, com modo `0600`.

## Estrutura

```
projects/camera_kit/
├── README.md
├── pyproject.toml
├── config/cameras.example.json
└── src/camera_kit/
    ├── __init__.py
    └── cli.py
```

## Uso

```bash
export CAMERA_PORTAO_PASSWORD='senha-real-via-cofre'
export CAMERA_QUINTAL_PASSWORD='senha-real-via-cofre'

PYTHONPATH=src:../../ \
  python -m camera_kit.cli \
  --config config/cameras.example.json \
  --out /tmp/opencode/camera-kit-demo
```

Saída:

- `mediamtx.yml` — configuração sem credencial, API em loopback, WebRTC ligado.
- `mediamtx.env` — `MTX_PATHS_<NOME>_SOURCE` com as URLs reais (modo `0600`).
- `viewer.html` — página com um iframe por câmera.
- `report.json` — relatório redigido, sem segredos.

## Segurança

- Nenhuma chamada de rede, nenhum binário do MediaMTX executado.
- Credenciais apenas por variável de ambiente; nunca no JSON, no YAML, no HTML
  ou no relatório.
- O arquivo de convite Yoosee informado pelo operador não é usado e não deve
  ser gravado; tratá-lo como comprometido e revogá-lo.

## Limites

Este projeto **não** inicia o servidor, não verifica WebRTC em navegador, não
acessa câmera real e não promete compatibilidade com API não documentada.
A operação real exige decisão separada de exposição, controle de acesso e
validação com o proprietário dos dispositivos.
