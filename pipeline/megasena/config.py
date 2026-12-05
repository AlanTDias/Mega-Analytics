import os
from pathlib import Path

from dotenv import dotenv_values

RAIZ = Path(__file__).resolve().parents[2]
PASTA_DADOS = RAIZ / "dados"
PASTA_SITE = RAIZ / "site_publicado"


def ler_variavel(nome: str, padrao: str = "") -> str:
    if nome in os.environ:
        return os.environ[nome]
    return dotenv_values(RAIZ / ".env").get(nome) or padrao


def __getattr__(nome: str):
    if nome == "FONTE_RESULTADOS_URL":
        return ler_variavel(nome)
    raise AttributeError(nome)
