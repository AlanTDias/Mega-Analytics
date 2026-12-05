from datetime import date, timedelta

import httpx

from megasena.historico import Concurso

URL = "https://fonte.test/api/"


def payload(numero: int, dezenas=None, ganhadores_sena=0) -> dict:
    dezenas = dezenas or [((numero * k) % 60) + 1 for k in (1, 7, 13, 19, 29, 41)]
    if len(set(dezenas)) < 6:
        dezenas = [1, 2, 3, 4, 5, 6]
    data = date(1996, 3, 11) + timedelta(days=3 * numero)
    return {
        "numero": numero,
        "dataApuracao": data.strftime("%d/%m/%Y"),
        "listaDezenas": [f"{d:02d}" for d in sorted(dezenas)],
        "dezenasSorteadasOrdemSorteio": [f"{d:02d}" for d in dezenas],
        "listaRateioPremio": [
            {"faixa": 1, "numeroDeGanhadores": ganhadores_sena, "valorPremio": 1000000.0 if ganhadores_sena else 0.0},
            {"faixa": 2, "numeroDeGanhadores": 50, "valorPremio": 30000.5},
            {"faixa": 3, "numeroDeGanhadores": 4000, "valorPremio": 600.25},
        ],
        "acumulado": ganhadores_sena == 0,
        "valorArrecadado": 1234567.89,
    }


def transporte(ultimo: int, chamadas: list | None = None, falhas: dict | None = None) -> httpx.MockTransport:
    falhas = dict(falhas or {})

    def responder(request: httpx.Request) -> httpx.Response:
        sufixo = request.url.path.rsplit("/", 1)[-1]
        if chamadas is not None:
            chamadas.append(sufixo)
        if falhas.get(sufixo, 0) > 0:
            falhas[sufixo] -= 1
            return httpx.Response(503)
        numero = ultimo if sufixo in ("", "api") else int(sufixo)
        if numero > ultimo:
            return httpx.Response(404)
        return httpx.Response(200, json=payload(numero))

    return httpx.MockTransport(responder)


def cliente(ultimo: int, **kwargs) -> httpx.Client:
    return httpx.Client(transport=transporte(ultimo, **kwargs))


def concursos(quantidade: int) -> list[Concurso]:
    from megasena.fonte import converter
    return [converter(payload(n)) for n in range(1, quantidade + 1)]
