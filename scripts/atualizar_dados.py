import argparse
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = "dados/historico.json"
sys.path.insert(0, str(RAIZ / "pipeline"))

from megasena import historico  # noqa: E402
from megasena.__main__ import principal  # noqa: E402


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Busca os concursos novos e envia o histórico para o GitHub")
    parser.add_argument("--sem-enviar", action="store_true", help="Só atualiza o arquivo local")
    args = parser.parse_args(argv)

    codigo = principal(["importar"])
    if codigo:
        print("Importação com problemas; nada foi enviado.")
        return codigo
    if not git("status", "--porcelain", "--", ARQUIVO).stdout.strip():
        print("Nenhum concurso novo. Nada a enviar.")
        return 0
    if args.sem_enviar:
        print("Histórico atualizado localmente (não enviado).")
        return 0

    ultimo = historico.carregar(RAIZ / ARQUIVO)[-1]
    for comando in (("add", "--", ARQUIVO), ("commit", "-m", f"Resultados até o concurso {ultimo.numero}"), ("push",)):
        resultado = git(*comando)
        if resultado.returncode:
            print(resultado.stdout, resultado.stderr, sep="\n")
            return resultado.returncode
    print(f"Enviado: histórico até o concurso {ultimo.numero} ({ultimo.data}). O site será republicado em alguns minutos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
