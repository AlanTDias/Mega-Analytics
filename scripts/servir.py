import argparse
import functools
import http.server
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PASTA_SITE = RAIZ / "site"
PASTA_DADOS = RAIZ / "dados"


class Servidor(http.server.ThreadingHTTPServer):
    allow_reuse_address = False


class Manipulador(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        caminho = super().translate_path(path)
        relativo = Path(caminho).relative_to(PASTA_SITE)
        if relativo.parts[:1] == ("dados",):
            return str(PASTA_DADOS.joinpath(*relativo.parts[1:]))
        return caminho


def servir(porta: int) -> None:
    handler = functools.partial(Manipulador, directory=str(PASTA_SITE))
    with Servidor(("127.0.0.1", porta), handler) as servidor:
        print(f"Servindo {PASTA_SITE} em http://127.0.0.1:{porta}/")
        servidor.serve_forever()


def principal(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Servidor local do site")
    parser.add_argument("--porta", type=int, default=8000)
    args = parser.parse_args(argv)
    try:
        servir(args.porta)
    except OSError as erro:
        print(f"Não foi possível usar a porta {args.porta}: {erro}. Tente outra com --porta.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(principal())
