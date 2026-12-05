import json
import random
import shutil
import subprocess
from math import comb
from pathlib import Path

import pytest

from .fabrica import concursos

PASTA_JS = Path(__file__).resolve().parents[2] / "site" / "js" / "nucleo"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node não instalado")


def rodar_js(corpo: str, entrada) -> object:
    script = f"""
        const cf = await import("{PASTA_JS.as_uri()}/conferencia.js");
        const fs = await import("node:fs");
        const entrada = JSON.parse(fs.readFileSync(0, "utf8"));
        {corpo}
    """
    saida = subprocess.run(["node", "--input-type=module", "-e", script], input=json.dumps(entrada),
                           capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(saida.stdout)


def test_ler_dezenas():
    textos = ["04 15 23 37 42 58", "4,15;23-37/42 58 15", "61 0 7 007 abc 60", ""]
    resultado = rodar_js("console.log(JSON.stringify(entrada.map(cf.lerDezenas)));", textos)
    assert resultado == [[4, 15, 23, 37, 42, 58], [4, 15, 23, 37, 42, 58], [7, 60], []]


def test_premiacoes_de_apostas_multiplas():
    casos = [(k, h) for k in range(6, 21) for h in range(0, 7) if h <= k]
    resultado = rodar_js("console.log(JSON.stringify(entrada.map(([k, h]) => cf.premiacoes(k, h))));", casos)
    for (k, h), premios in zip(casos, resultado):
        assert premios == {
            "sena": comb(h, 6),
            "quina": comb(h, 5) * comb(k - h, 1),
            "quadra": comb(h, 4) * comb(k - h, 2),
        }
    assert resultado[casos.index((8, 5))] == {"sena": 0, "quina": 3, "quadra": 15}
    assert resultado[casos.index((6, 6))] == {"sena": 1, "quina": 0, "quadra": 0}


def test_conferir_historico():
    historico = [c.para_dict() for c in concursos(300)]
    gerador = random.Random(4)
    apostas = [sorted(gerador.sample(range(1, 61), k)) for k in (6, 9, 15, 20)] + [historico[120]["dezenas"]]
    corpo = "console.log(JSON.stringify(entrada.apostas.map((a) => cf.conferirHistorico(a, entrada.historico))));"
    resultados = rodar_js(corpo, {"apostas": apostas, "historico": historico})
    for aposta, r in zip(apostas, resultados):
        acertos = [len(set(aposta) & set(c["dezenas"])) for c in historico]
        assert r["porAcertos"] == [acertos.count(h) for h in range(7)]
        premiados = [(c["numero"], h) for c, h in zip(historico, acertos) if h >= 4]
        assert sorted((p["numero"], p["acertos"]) for p in r["premiados"]) == sorted(premiados)
        assert [p["acertos"] for p in r["premiados"]] == sorted((p["acertos"] for p in r["premiados"]), reverse=True)
        k = len(aposta)
        assert r["totais"]["quadra"] == sum(comb(h, 4) * comb(k - h, 2) for h in acertos if h >= 4)
    assert any(p["acertos"] == 6 and p["numero"] == 121 for p in resultados[-1]["premiados"])


def test_simulacao_conta_todos_os_sorteios():
    corpo = """
        let s = 12345;
        const aleatorio = () => ((s = (s * 1103515245 + 12345) % 2147483648) / 2147483648);
        const r = cf.simular(entrada, 5000, aleatorio);
        console.log(JSON.stringify(r));
    """
    r = rodar_js(corpo, [3, 11, 24, 38, 45, 57])
    assert sum(r["porAcertos"]) == 5000
    assert len(r["ultimo"]) == 6
    media = sum(h * n for h, n in enumerate(r["porAcertos"])) / 5000
    assert media == pytest.approx(0.6, abs=0.05)
