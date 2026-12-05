from pathlib import Path

from megasena import config


def test_caminhos_resolvidos_a_partir_da_raiz():
    raiz = Path(__file__).resolve().parents[2]
    assert config.RAIZ == raiz
    assert config.PASTA_DADOS == raiz / "dados"
    assert config.PASTA_SITE == raiz / "site_publicado"


def test_variavel_de_ambiente_sobrescreve_env(monkeypatch):
    monkeypatch.setenv("FONTE_RESULTADOS_URL", "https://exemplo.test/api/")
    assert config.FONTE_RESULTADOS_URL == "https://exemplo.test/api/"


def test_le_env_quando_sem_variavel_de_ambiente(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text("FONTE_RESULTADOS_URL=https://do-env.test/\n")
    monkeypatch.delenv("FONTE_RESULTADOS_URL", raising=False)
    monkeypatch.setattr(config, "RAIZ", tmp_path)
    assert config.FONTE_RESULTADOS_URL == "https://do-env.test/"


def test_valor_padrao_sem_env_e_sem_variavel(monkeypatch, tmp_path):
    monkeypatch.delenv("FONTE_RESULTADOS_URL", raising=False)
    monkeypatch.setattr(config, "RAIZ", tmp_path)
    assert config.FONTE_RESULTADOS_URL == ""
