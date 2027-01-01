#!/usr/bin/env python3
"""
AiramVeras Core - CLI Interativo Unificado (SPEC-935 / AiramVeras)
Orquestrador central de gestão pedagógica, inclusiva (PEI/PAEE) e jurídica educacional.
"""

from __future__ import annotations

import sys
import os
import re
import subprocess
from pathlib import Path
from typing import Any


def _campo_ficha(valor: Any) -> str:
    """Formata um campo recebido para a ficha, sem expor None ou vazio."""
    if valor is None:
        return "[PREENCHER]"
    texto = str(valor).strip()
    return texto if texto else "[PREENCHER]"


def _montar_ficha_pip(aluno: dict[str, Any], safe_id: str) -> str:
    """Monta o conteúdo Markdown do rascunho da ficha PIP."""
    nome = _campo_ficha(aluno.get("nome"))
    frequencia = _campo_ficha(aluno.get("frequencia"))
    media = _campo_ficha(aluno.get("media"))
    situacao_raw = aluno.get("status") if aluno.get("status") is not None else aluno.get("situacao")
    situacao = _campo_ficha(situacao_raw)

    return (
        f"# Ficha de Intervenção Pedagógica (PIP) — Estudante {safe_id}\n\n"
        "> **AVISO:** Este documento é um **rascunho** inicial e necessita de "
        "**revisão** e validação pela equipe pedagógica antes de qualquer uso oficial.\n\n"
        "## 1. Identificação\n\n"
        f"- **ID do estudante:** {safe_id}\n"
        f"- **Nome:** {nome}\n\n"
        "## 2. Desempenho\n\n"
        f"- **Frequência:** {frequencia}\n"
        f"- **Média:** {media}\n"
        f"- **Situação:** {situacao}\n\n"
        "## 3. Dificuldades observadas\n\n"
        "[PREENCHER]\n\n"
        "## 4. Objetivos\n\n"
        "[PREENCHER]\n\n"
        "## 5. Estratégias\n\n"
        "[PREENCHER]\n\n"
        "## 6. Acompanhamento\n\n"
        "[PREENCHER]\n\n"
        "## 7. Responsáveis\n\n"
        "[PREENCHER]\n"
    )


def gerar_ficha_pip(aluno: dict, destino: str | os.PathLike | None = None) -> Path:
    """Cria um rascunho de ficha PIP em Markdown e devolve o caminho salvo."""
    if not isinstance(aluno, dict):
        raise ValueError("Dados do aluno devem ser um dicionário com 'id'.")

    raw_id = aluno.get("id")
    if raw_id is None or isinstance(raw_id, bool):
        raise ValueError("ID do aluno ausente.")

    safe_id = re.sub(r"[^A-Za-z0-9_-]", "", str(raw_id))
    if not safe_id:
        raise ValueError("ID do aluno vazio ou inválido após sanitização.")

    if destino is not None:
        pasta_destino = Path(destino)
    else:
        env_dir = os.environ.get("AIRAM_FICHAS_DIR", "").strip()
        pasta_destino = Path(env_dir) if env_dir else (Path.home() / "airam_fichas")

    pasta_destino = pasta_destino.expanduser()
    pasta_destino.mkdir(parents=True, exist_ok=True)
    pasta_resolvida = pasta_destino.resolve()

    conteudo = _montar_ficha_pip(aluno, safe_id)
    indice = 1
    while True:
        sufixo = "" if indice == 1 else f"_{indice}"
        nome_arquivo = f"ficha_pip_aluno_{safe_id}{sufixo}.md"
        caminho = pasta_destino / nome_arquivo
        if caminho.resolve().parent != pasta_resolvida:
            raise ValueError("Caminho de destino inválido para a ficha PIP.")
        try:
            with caminho.open("x", encoding="utf-8") as fh:
                fh.write(conteudo)
            return caminho
        except FileExistsError:
            indice += 1

def limpar_tela():
    os.system('cls' if os.name == 'nt' else 'clear')

def exibir_banner():
    print("=" * 70)
    print("  🚀 AIRAM VERAS CORE — PLATAFORMA DE GESTÃO PEDAGÓGICA E JURÍDICA")
    print("  Ecossistema Integrado de Apoio à Gestão Escolar e Inclusiva (PEI/PAEE)")
    print("=" * 70)

def menu_principal():
    while True:
        limpar_tela()
        exibir_banner()
        print("\n[ MENU PRINCIPAL ]")
        print("  1. 🌐 Iniciar Dashboard Web Interativo (Servidor Local)")
        print("  2. 📊 Consultar Diagnóstico de Metas (Metas A e B)")
        print("  3. 🧠 Gerenciar Prontuário AEE & Protocolo TOD (F91.3)")
        print("  4. 📑 Gerar Ficha de Intervenção Pedagógica (PIP) em Markdown")
        print("  5. 🧪 Executar Suíte de Testes Automatizados (TDD/Pytest)")
        print("  6. 🔌 Iniciar API REST FastAPI com Swagger (/docs)")
        print("  0. Sair")
        print("-" * 70)
        
        opcao = input("👉 Escolha uma opção (0-6): ").strip()
        
        if opcao == '1':
            print("\n🌐 Iniciando Servidor Web AiramVeras na porta 8000...")
            print("Pressione Ctrl+C para retornar ao menu.\n")
            try:
                subprocess.run([sys.executable, "-m", "uvicorn", "educ_system.app:app", "--host", "127.0.0.1", "--port", "8000"])
            except KeyboardInterrupt:
                pass
        elif opcao == '2':
            print("\n📊 [DIAGNÓSTICO DE METAS — DADOS DE DEMONSTRAÇÃO]")
            print("⚠️  DADOS DE DEMONSTRAÇÃO: os indicadores abaixo são ilustrativos e não constituem diagnóstico real.")
            print("- Total de Alunos Monitorados: 138")
            print("- Turmas Ativas: 3 (1º, 2º e 3º Anos)")
            print("- Taxa Média de Adequação: 89.4%")
            print("- Status: Metas A e B em conformidade com o padrão CAEd/SPAECE (cenário demonstrativo).")
            input("\nPressione ENTER para continuar...")
        elif opcao == '3':
            print("\n🧠 [PRONTUÁRIO AEE & PROTOCOLO TOD — DADOS DE DEMONSTRAÇÃO]")
            print("⚠️  DADOS DE DEMONSTRAÇÃO: os registros abaixo são fictícios e apenas ilustrativos.")
            print("Alunos fictícios cadastrados com atendimento especial:")
            print("  - [101] Ana Clara Souza - TEA (Nível 1 de Suporte)")
            print("  - [102] Bruno Silva Santos - TDAH / Comportamento (Protocolo TOD F91.3)")
            print("Diretrizes ilustrativas de Manejo Comportamental PBS carregadas.")
            input("\nPressione ENTER para continuar...")
        elif opcao == '4':
            print("\n📑 [GERADOR DE FICHA PIP (RASCUNHO MARKDOWN)]")
            try:
                from educ_system.app import DB
            except Exception as exc:
                print(f"❌ Não foi possível carregar os dados escolares (educ_system.app): {exc}")
                input("\nPressione ENTER para continuar...")
                continue

            alunos = DB.get("alunos", [])
            print("⚠️  DADOS DE DEMONSTRAÇÃO (base simulada em memória):")
            for item in alunos:
                print(f"  - [{item.get('id')}] {item.get('nome', '[PREENCHER]')}")

            escolha = input("\nInforme o ID do aluno para gerar a ficha PIP: ").strip()
            aluno = next((a for a in alunos if str(a.get("id")) == escolha), None)
            if aluno is None:
                print(f"❌ Aluno com ID '{escolha}' não encontrado na base de demonstração.")
                input("\nPressione ENTER para continuar...")
                continue

            try:
                caminho = Path(gerar_ficha_pip(aluno))
                if caminho.is_file():
                    print(f"✅ Ficha PIP (rascunho) gerada em: {caminho}")
                else:
                    print(f"❌ Não foi possível confirmar a criação do arquivo em: {caminho}")
            except Exception as exc:
                print(f"❌ Erro ao gerar ficha PIP: {exc}")
            input("\nPressione ENTER para continuar...")
        elif opcao == '5':
            print("\n🧪 [EXECUTANDO TESTES TDD]")
            subprocess.run([sys.executable, "-m", "pytest", "tests/test_educ_diretor.py", "-v"])
            input("\nPressione ENTER para continuar...")
        elif opcao == '6':
            print("\n🔌 [API REST / FASTAPI]")
            print("Iniciando API com documentação interativa em http://127.0.0.1:8000/docs ...")
            try:
                subprocess.run([sys.executable, "-m", "uvicorn", "educ_system.app:app", "--host", "127.0.0.1", "--port", "8000"])
            except KeyboardInterrupt:
                pass
        elif opcao == '0':
            print("\nEncerrando AiramVeras Core. Até logo! 👋\n")
            break
        else:
            input("\n❌ Opção inválida. Pressione ENTER para tentar novamente...")

if __name__ == "__main__":
    menu_principal()
