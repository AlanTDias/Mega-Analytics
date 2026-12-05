import pytest

from megasena import config, historico
from megasena.__main__ import principal

from .fabrica import concursos


@pytest.fixture
def raiz_vazia(monkeypatch, tmp_path):
    monkeypatch.delenv("FONTE_RESULTADOS_URL", raising=False)
    monkeypatch.setattr(config, "RAIZ", tmp_path)
    monkeypatch.setattr(config, "PASTA_DADOS", tmp_path / "dados")
    monkeypatch.setattr(config, "PASTA_SITE", tmp_path / "site_publicado")
    return tmp_path


def test_sem_subcomando_e_erro_de_uso():
    with pytest.raises(SystemExit) as saida:
        principal([])
    assert saida.value.code == 2


def test_importar_sem_fonte_nem_planilha(raiz_vazia, capsys):
    assert principal(["importar"]) == 1
    assert "Nada a importar" in capsys.readouterr().err


def test_conferir_historico_vazio_falha(raiz_vazia, capsys):
    assert principal(["conferir"]) == 1
    assert "FALHOU" in capsys.readouterr().out


def test_conferir_historico_integro(raiz_vazia, capsys):
    historico.salvar(raiz_vazia / "dados" / "historico.json", concursos(8))
    assert principal(["conferir"]) == 0
    assert capsys.readouterr().out.strip().endswith("OK")
