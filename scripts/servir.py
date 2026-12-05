import argparse
import functools
import http.server
import sys
from pathlib import Path

PASTA_SITE = Path(__file__).resolve().parents[1] / "site"


class Servidor(http.server.ThreadingHTTPServer):
    allow_reuse_address = False


def servir(porta: int) -> None:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(PASTA_SITE))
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
