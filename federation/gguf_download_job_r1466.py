"""Job retomável de download seletivo R1466 (execução em background).

Usa os arquivos .incomplete do huggingface_hub para retomar. Não executa
runtime, scripts de terceiros nem altera configuração do Core.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from federation.gguf_selection_r1466 import SELECTION, download_selection  # noqa: E402

if __name__ == "__main__":
    print(f"retomando {len(SELECTION)} arquivos pinados", flush=True)
    for path in download_selection():
        print(f"concluido {path.relative_to(ROOT)} {path.stat().st_size} bytes", flush=True)
    print("JOB_CONCLUIDO", flush=True)
