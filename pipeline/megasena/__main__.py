import argparse
import sys

SUBCOMANDOS = {
    "importar": "Importa os resultados para dados/historico.json",
    "estatisticas": "Calcula as estatisticas",
    "backtest": "Executa o backtest",
    "publicar": "Gera os arquivos em site_publicado/",
}


def montar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="megasena")
    sub = parser.add_subparsers(dest="comando", required=True)
    for nome, ajuda in SUBCOMANDOS.items():
        sub.add_parser(nome, help=ajuda)
    return parser


def principal(argv=None) -> int:
    args = montar_parser().parse_args(argv)
    print(f"{args.comando}: não implementado", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(principal())
