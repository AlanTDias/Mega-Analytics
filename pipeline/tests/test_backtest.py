import random

import numpy as np
import pytest

from megasena import backtest
from megasena.antipopular import mascara, pouco_popular
from megasena.backtest import Contexto, ESTRATEGIAS
from megasena.historico import Concurso


def historico_aleatorio(quantidade, semente=11):
    gerador = random.Random(semente)
    return [Concurso(numero=n, data="2000-01-01", dezenas=gerador.sample(range(1, 61), 6)) for n in range(1, quantidade + 1)]


def test_contexto_grupos():
    contexto = Contexto()
    for dezenas in ([1, 2, 3, 4, 5, 6], [1, 2, 3, 7, 8, 9], [1, 10, 11, 12, 13, 14]):
        contexto.registrar(dezenas)
    frequentes = contexto.mais_frequentes().tolist()
    assert frequentes[:3] == [1, 2, 3]
    atrasadas = contexto.mais_atrasadas().tolist()
    assert atrasadas[:3] == [15, 16, 17]
    assert 1 not in atrasadas and len(atrasadas) == backtest.TAMANHO_GRUPO


def test_sem_dados_do_futuro(monkeypatch):
    concursos = historico_aleatorio(40)
    original = backtest.gerar
    chamadas = []

    def espiao(estrategia, rng, contexto, quantidade):
        chamadas.append((contexto.indice, set(contexto.sorteadas), int(contexto.frequencias.sum())))
        return original(estrategia, rng, contexto, quantidade)

    monkeypatch.setattr(backtest, "gerar", espiao)
    resultado = backtest.simular(concursos, jogos=2, simulacoes=2, semente=1, inicio=21, sorteios_nulos=3)
    assert len(resultado["testados"]) == 20
    por_concurso = len(ESTRATEGIAS)
    for i, (indice, sorteadas, total_frequencias) in enumerate(chamadas):
        concurso = concursos[20 + i // por_concurso]
        assert indice == concurso.numero - 1
        assert total_frequencias == 6 * (concurso.numero - 1)
        assert sorteadas == {mascara(c.dezenas) for c in concursos[: concurso.numero - 1]}


@pytest.mark.parametrize("estrategia", ESTRATEGIAS)
def test_estrategias_geram_jogos_validos(estrategia):
    contexto = Contexto()
    for c in historico_aleatorio(60):
        contexto.registrar(c.dezenas)
    jogos = backtest.gerar(estrategia, np.random.default_rng(3), contexto, 200)
    assert jogos.shape == (200, 6)
    assert all(len(set(j)) == 6 and 1 <= j.min() and j.max() <= 60 for j in jogos)
    if estrategia == "frequentes":
        assert set(jogos.ravel()) <= set(contexto.mais_frequentes().tolist())
    if estrategia == "atrasadas":
        assert set(jogos.ravel()) <= set(contexto.mais_atrasadas().tolist())
    if estrategia == "equilibrio":
        minimo, maximo = np.percentile(contexto.somas, [25, 75])
        aceitos = set(np.argsort(-contexto.contagem_pares, kind="stable")[:3].tolist())
        assert all(minimo <= j.sum() <= maximo and int((j % 2 == 0).sum()) in aceitos for j in jogos)
    if estrategia == "antipopular":
        assert all(pouco_popular(j.tolist(), contexto.sorteadas) for j in jogos)


def test_estrategia_desconhecida():
    with pytest.raises(ValueError):
        backtest.gerar("palpite", np.random.default_rng(0), Contexto(), 1)


def test_relatorio_honesto_em_historico_aleatorio():
    relatorio = backtest.executar(historico_aleatorio(400), jogos=10, simulacoes=5, semente=5, inicio=101)
    assert relatorio["concursos_testados"] == {"total": 300, "primeiro": 101, "ultimo": 400}
    assert relatorio["jogos_por_simulacao"] == 3000
    ids = [e["id"] for e in relatorio["estrategias"]]
    assert ids == list(ESTRATEGIAS)
    for e in relatorio["estrategias"]:
        assert sum(e["distribuicao"]) == e["jogos"] == 15000
        assert e["teste_acaso"]["acertos_por_jogo"]["observado"] == pytest.approx(0.6, abs=0.05)
        assert 0 <= e["teste_acaso"]["premiados"]["p_valor"] <= 1
        assert ("vs_aleatoria" in e) == (e["id"] != "aleatoria")
    assert relatorio["teoria"]["alfa_corrigido"] == pytest.approx(0.005)
    assert "acaso" in relatorio["conclusao"]


def test_teste_contra_acaso():
    resultado = backtest.teste_contra_acaso(soma=62.0, variancia_nula=100 * 0.01, concursos=100, esperado=0.6)
    assert resultado["observado"] == pytest.approx(0.62)
    assert resultado["z"] == pytest.approx(2.0)
    assert resultado["p_valor"] == pytest.approx(0.0455, abs=1e-3)


def test_conclusao_sem_e_com_diferenca():
    assert "Nenhuma" in backtest.conclusao([{"nome": "A", "significativo": False}], 0.005)
    texto = backtest.conclusao([{"nome": "A", "significativo": True}], 0.005)
    assert texto.startswith("A se afastou") and "prever" in texto


@pytest.mark.parametrize("kwargs", [{"inicio": 5}, {"simulacoes": 1}, {"jogos": 0}, {"inicio": 30}])
def test_parametros_invalidos(kwargs):
    with pytest.raises(ValueError):
        backtest.executar(historico_aleatorio(30), **kwargs)
