import pytest

from megasena.publicacao import publicar


def montar(tmp_path):
    site = tmp_path / "site"
    (site / "js").mkdir(parents=True)
    (site / "index.html").write_text("<html></html>", encoding="utf-8")
    (site / "js" / "app.js").write_text("", encoding="utf-8")
    (site / "package.json").write_text("{}", encoding="utf-8")
    dados = tmp_path / "dados"
    dados.mkdir()
    return site, dados


def test_publicar_copia_site_e_dados(tmp_path):
    site, dados = montar(tmp_path)
    for nome in ("historico.json", "backtest.json"):
        (dados / nome).write_text("{}", encoding="utf-8")
    destino = tmp_path / "saida"
    (destino / "velho").mkdir(parents=True)
    arquivos = publicar(site, dados, destino)
    assert arquivos == [".nojekyll", "dados/backtest.json", "dados/historico.json", "index.html", "js/app.js"]
    assert not (destino / "velho").exists()


def test_publicar_exige_dados(tmp_path):
    site, dados = montar(tmp_path)
    (dados / "historico.json").write_text("{}", encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="backtest.json"):
        publicar(site, dados, tmp_path / "saida")
