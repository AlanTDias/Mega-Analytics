import json

import httpx
import pytest
from openpyxl import Workbook

from megasena import historico
from megasena.fonte import ErroFonte, Fonte, converter
from megasena.historico import Concurso
from megasena.importador import baixar_publicado, conferir_com_fonte, importar
from megasena.planilha import ler_planilha, valor_monetario

from .fabrica import URL, cliente, concursos, payload


def fonte(ultimo, **kwargs):
    return Fonte(URL, espera=0, paralelos=3, cliente=cliente(ultimo, **kwargs))


def test_converter_payload():
    c = converter(payload(10, dezenas=[53, 9, 17, 22, 1, 28], ganhadores_sena=2))
    assert c.numero == 10
    assert c.dezenas == [1, 9, 17, 22, 28, 53]
    assert c.ordem_sorteio == [53, 9, 17, 22, 1, 28]
    assert c.ganhadores == {"sena": 2, "quina": 50, "quadra": 4000}
    assert c.premios["quadra"] == 600.25
    assert c.acumulado is False
    assert c.data == "1996-04-10"


@pytest.mark.parametrize("dezenas", [[1, 2, 3, 4, 5], [1, 1, 2, 3, 4, 5], [0, 1, 2, 3, 4, 5], [1, 2, 3, 4, 5, 61]])
def test_dezenas_invalidas(dezenas):
    with pytest.raises(ValueError):
        Concurso(numero=1, data="2020-01-01", dezenas=dezenas)


def test_salvar_e_carregar_ida_e_volta(tmp_path):
    caminho = tmp_path / "h.json"
    originais = concursos(5)
    historico.salvar(caminho, list(reversed(originais)))
    carregados = historico.carregar(caminho)
    assert [c.para_dict() for c in carregados] == [c.para_dict() for c in originais]
    assert json.loads(caminho.read_text(encoding="utf-8"))["total"] == 5


def test_integridade_detecta_falhas():
    lista = concursos(6)
    assert historico.problemas_de_integridade(lista) == []
    sem_o_3 = [c for c in lista if c.numero != 3]
    assert any("faltando" in p for p in historico.problemas_de_integridade(sem_o_3))
    lista[4].data = "1990-01-01"
    assert any("fora de ordem" in p for p in historico.problemas_de_integridade(lista))
    assert historico.problemas_de_integridade([]) == ["histórico vazio"]


def test_importacao_completa(tmp_path):
    caminho = tmp_path / "historico.json"
    relatorio = importar(caminho, fonte(25))
    assert relatorio.ok
    assert relatorio.total == relatorio.novos == 25
    assert relatorio.ultimo.numero == 25
    assert [c.numero for c in historico.carregar(caminho)] == list(range(1, 26))


def test_importacao_incremental_busca_so_os_novos(tmp_path):
    caminho = tmp_path / "historico.json"
    importar(caminho, fonte(20))
    chamadas = []
    relatorio = importar(caminho, fonte(23, chamadas=chamadas))
    assert relatorio.novos == 3
    assert relatorio.total == 23
    assert sorted(c for c in chamadas if c not in ("", "api")) == ["21", "22"]


def test_importacao_preenche_buracos(tmp_path):
    caminho = tmp_path / "historico.json"
    historico.salvar(caminho, [c for c in concursos(10) if c.numero not in (4, 7)])
    relatorio = importar(caminho, fonte(10))
    assert relatorio.ok and relatorio.novos == 2


def test_fonte_tenta_de_novo_e_desiste():
    assert fonte(5, falhas={"3": 2}).concurso(3).numero == 3
    with pytest.raises(ErroFonte):
        fonte(5, falhas={"3": 10}).concurso(3)
    with pytest.raises(ErroFonte):
        Fonte("")


def test_conferencia_com_fonte(tmp_path):
    lista = concursos(12)
    assert conferir_com_fonte(lista, fonte(12)) == []
    lista[-1].dezenas = [10, 20, 30, 40, 50, 60]
    divergencias = conferir_com_fonte(lista, fonte(13))
    assert any("12 difere" in d for d in divergencias)
    assert any("13" in d for d in divergencias)


def test_baixar_publicado():
    dados = {"concursos": [c.para_dict() for c in concursos(3)]}
    ok = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=dados)))
    ausente = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(404)))
    assert len(baixar_publicado("https://site.test/x", ok)) == 3
    assert baixar_publicado("https://site.test/x", ausente) == []


def test_importacao_usa_site_publicado_como_base(tmp_path, monkeypatch):
    from megasena import importador
    monkeypatch.setattr(importador, "baixar_publicado", lambda url: concursos(18))
    chamadas = []
    relatorio = importar(tmp_path / "h.json", fonte(20, chamadas=chamadas), url_site="https://site.test/")
    assert relatorio.total == 20 and relatorio.novos == 2
    assert sorted(c for c in chamadas if c not in ("", "api")) == ["19"]


@pytest.mark.parametrize("entrada,esperado", [("R$ 1.234,56", 1234.56), ("0,00", 0.0), (None, 0.0), (17.5, 17.5), ("", 0.0)])
def test_valor_monetario(entrada, esperado):
    assert valor_monetario(entrada) == esperado


def test_planilha(tmp_path):
    pasta = Workbook()
    aba = pasta.active
    aba.append(["Concurso", "Data do Sorteio", "Bola1", "Bola2", "Bola3", "Bola4", "Bola5", "Bola6",
                "Ganhadores 6 acertos", "Cidade / UF", "Rateio 6 acertos", "Ganhadores 5 acertos",
                "Rateio 5 acertos", "Ganhadores 4 acertos", "Rateio 4 acertos", "Acumulado 6 acertos",
                "Arrecadação Total"])
    aba.append([1, "11/03/1996", 41, 5, 4, 52, 30, 33, 0, "", "R$0,00", 17, "R$39.158,92",
                2016, "R$330,21", "R$1.714.650,23", "R$0,00"])
    aba.append([2, "18/03/1996", 9, 39, 37, 49, 43, 41, 1, "PR", "R$2.307.162,23", 65, "R$14.424,02",
                4488, "R$208,91", "R$0,00", "R$0,00"])
    caminho = tmp_path / "resultados.xlsx"
    pasta.save(caminho)

    lidos = ler_planilha(caminho)
    assert [c.numero for c in lidos] == [1, 2]
    assert lidos[0].dezenas == [4, 5, 30, 33, 41, 52]
    assert lidos[0].acumulado is True and lidos[1].acumulado is False
    assert lidos[1].ganhadores == {"sena": 1, "quina": 65, "quadra": 4488}
    assert lidos[1].premios["sena"] == 2307162.23
    assert lidos[0].data == "1996-03-11"


def test_planilha_sem_cabecalho(tmp_path):
    pasta = Workbook()
    pasta.active.append(["x", "y"])
    caminho = tmp_path / "ruim.xlsx"
    pasta.save(caminho)
    with pytest.raises(ValueError):
        ler_planilha(caminho)
