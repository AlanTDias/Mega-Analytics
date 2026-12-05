import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import httpx

from .historico import FAIXAS, Concurso

CABECALHOS = {"User-Agent": "Mozilla/5.0 (megasena-analytics)", "Accept": "application/json"}


class ErroFonte(RuntimeError):
    pass


def converter(dados: dict) -> Concurso:
    ganhadores = dict.fromkeys(FAIXAS, 0)
    premios = dict.fromkeys(FAIXAS, 0.0)
    for faixa in dados.get("listaRateioPremio") or []:
        indice = faixa.get("faixa")
        if indice in (1, 2, 3):
            nome = FAIXAS[indice - 1]
            ganhadores[nome] = int(faixa.get("numeroDeGanhadores") or 0)
            premios[nome] = float(faixa.get("valorPremio") or 0.0)
    return Concurso(
        numero=int(dados["numero"]),
        data=datetime.strptime(dados["dataApuracao"], "%d/%m/%Y").date().isoformat(),
        dezenas=dados["listaDezenas"],
        ordem_sorteio=dados.get("dezenasSorteadasOrdemSorteio") or [],
        ganhadores=ganhadores,
        premios=premios,
        acumulado=bool(dados.get("acumulado")),
        arrecadado=float(dados.get("valorArrecadado") or 0.0),
    )


class Fonte:
    def __init__(self, url_base: str, tentativas: int = 4, espera: float = 1.5, paralelos: int = 6, cliente=None):
        if not url_base:
            raise ErroFonte("FONTE_RESULTADOS_URL não configurada")
        self.url_base = url_base if url_base.endswith("/") else url_base + "/"
        self.tentativas = tentativas
        self.espera = espera
        self.paralelos = paralelos
        self.cliente = cliente or httpx.Client(headers=CABECALHOS, timeout=30, follow_redirects=True)

    def _obter(self, sufixo: str) -> dict:
        ultimo_erro = None
        for tentativa in range(self.tentativas):
            try:
                resposta = self.cliente.get(self.url_base + sufixo)
                resposta.raise_for_status()
                return resposta.json()
            except (httpx.HTTPError, ValueError) as erro:
                ultimo_erro = erro
                time.sleep(self.espera * (tentativa + 1))
        raise ErroFonte(f"falha ao obter '{sufixo or 'último'}': {ultimo_erro}")

    def ultimo(self) -> Concurso:
        return converter(self._obter(""))

    def concurso(self, numero: int) -> Concurso:
        concurso = converter(self._obter(str(numero)))
        if concurso.numero != numero:
            raise ErroFonte(f"pedido o concurso {numero}, recebido {concurso.numero}")
        return concurso

    def varios(self, numeros: list[int], progresso=None) -> list[Concurso]:
        resultados = []
        with ThreadPoolExecutor(max_workers=self.paralelos) as executor:
            for i, concurso in enumerate(executor.map(self.concurso, numeros), start=1):
                resultados.append(concurso)
                if progresso:
                    progresso(i, len(numeros))
        return resultados
