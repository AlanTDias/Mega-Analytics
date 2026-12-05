import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from megasena import antipopular, estatisticas, probabilidades
from megasena.antipopular import avaliar, mascara

PASTA_JS = Path(__file__).resolve().parents[2] / "site" / "js" / "nucleo"


def test_probabilidades_oficiais_jogo_simples():
    assert probabilidades.TOTAL_COMBINACOES == 50_063_860
    assert round(probabilidades.um_em(6, 6)) == 50_063_860
    assert round(probabilidades.um_em(6, 5)) == 154_518
    assert round(probabilidades.um_em(6, 4)) == 2_332


@pytest.mark.parametrize("dezenas,sena,quina,quadra,jogos", [
    (7, 7_151_980, 44_981, 1_038, 7),
    (8, 1_787_995, 17_192, 539, 28),
    (15, 10_003, 370, 37, 5_005),
    (20, 1_292, 81, 13, 38_760),
])
def test_tabela_apostas_multiplas(dezenas, sena, quina, quadra, jogos):
    linha = next(l for l in probabilidades.tabela() if l["dezenas"] == dezenas)
    assert (linha["sena"], linha["quina"], linha["quadra"], linha["jogos_simples"]) == (sena, quina, quadra, jogos)


def test_distribuicao_de_acertos_soma_um():
    distribuicao = probabilidades.distribuicao_acertos()
    assert sum(distribuicao) == pytest.approx(1.0)
    assert sum(k * p for k, p in enumerate(distribuicao)) == pytest.approx(0.6)


def test_caracteristicas():
    c = estatisticas.caracteristicas([1, 2, 3, 20, 41, 60], anterior=[3, 20, 22, 33, 44, 55])
    assert c == {"pares": 3, "soma": 127, "faixas": [3, 1, 0, 0, 1, 1],
                 "pares_seguidos": 2, "maior_sequencia": 3, "repetidas": 2}


def test_frequencias_e_atrasos():
    sorteios = [[1, 2, 3, 4, 5, 6], [1, 7, 8, 9, 10, 11], [2, 7, 12, 13, 14, 15]]
    freq = estatisticas.frequencias(sorteios)
    assert freq[0] == 2 and freq[6] == 2 and freq[59] == 0 and sum(freq) == 18
    atual, maximo = estatisticas.atrasos(sorteios)
    assert atual[0] == 1 and atual[1] == 0 and atual[2] == 2 and atual[59] == 3
    assert maximo[1] == 1 and maximo[59] == 3


@pytest.mark.parametrize("jogo,trecho", [
    ([1, 2, 3, 4, 5, 6], "jogo famoso"),
    ([4, 8, 15, 16, 23, 42], "jogo famoso"),
    ([3, 7, 12, 19, 25, 28], "parecem datas"),
    ([33, 34, 35, 41, 50, 57], "sequência de 3"),
    ([33, 41, 43, 46, 49, 57], "mesma linha"),
    ([2, 12, 22, 38, 45, 59], "mesma coluna"),
    ([11, 22, 33, 44, 50, 57], "diagonal"),
    ([8, 17, 26, 35, 44, 53], "progressão"),
    ([33, 35, 41, 47, 53, 59], "todas ímpares"),
])
def test_penalidades(jogo, trecho):
    avaliacao = avaliar(jogo)
    assert avaliacao["pontos"] > 0
    assert any(trecho in p for p in avaliacao["penalidades"]), avaliacao["penalidades"]


def test_jogo_pouco_popular_e_ja_sorteado():
    jogo = [7, 19, 34, 42, 53, 58]
    avaliacao = avaliar(jogo)
    assert avaliacao["pontos"] == 0, avaliacao["penalidades"]
    assert len(avaliacao["motivos"]) == 5
    assert not antipopular.pouco_popular(jogo, {mascara(jogo)})


def casos_aleatorios(quantidade=400, semente=7):
    gerador = random.Random(semente)
    return [sorted(gerador.sample(range(1, 61), 6)) for _ in range(quantidade)]


@pytest.mark.skipif(shutil.which("node") is None, reason="node não instalado")
def test_javascript_igual_ao_python():
    jogos = casos_aleatorios() + [[1, 2, 3, 4, 5, 6], [11, 22, 33, 44, 50, 57], [8, 17, 26, 35, 44, 53]]
    gerador = random.Random(9)
    grandes = [sorted(gerador.sample(range(1, 61), k)) for k in range(7, 21) for _ in range(40)]
    grandes += [sorted(set(jogos[5]) | {58, 59}), sorted(set(jogos[7]) | {2, 9, 31, 47})]
    sorteios = casos_aleatorios(150, semente=3)
    ja = [jogos[5]]
    script = f"""
        const base = "{PASTA_JS.as_uri()}/";
        const ap = await import(base + "antipopular.js");
        const es = await import(base + "estatisticas.js");
        const pr = await import(base + "probabilidades.js");
        const fs = await import("node:fs");
        const entrada = JSON.parse(fs.readFileSync(0, "utf8"));
        const ja = ap.prepararSorteadas(entrada.ja);
        console.log(JSON.stringify({{
            avaliacoes: entrada.jogos.map((j) => ap.avaliar(j, ja)),
            grandes: entrada.grandes.map((j) => ap.avaliar(j, ja)),
            carac: entrada.jogos.map((j, i) => es.caracteristicas(j, i ? entrada.jogos[i - 1] : null)),
            freq: es.frequencias(entrada.sorteios),
            atrasos: es.atrasos(entrada.sorteios),
            tabela: pr.tabela(),
        }}));
    """
    entrada = json.dumps({"jogos": jogos, "grandes": grandes, "sorteios": sorteios, "ja": ja})
    saida = subprocess.run(["node", "--input-type=module", "-e", script], input=entrada,
                           capture_output=True, text=True, encoding="utf-8", check=True)
    js = json.loads(saida.stdout)

    ja_py = {mascara(j) for j in ja}
    assert js["avaliacoes"] == [avaliar(j, ja_py) for j in jogos]
    assert js["grandes"] == [avaliar(j, ja_py) for j in grandes]
    assert any("contém uma combinação já sorteada" in a["penalidades"] for a in js["grandes"])
    assert js["carac"] == [estatisticas.caracteristicas(j, jogos[i - 1] if i else None) for i, j in enumerate(jogos)]
    assert js["freq"] == estatisticas.frequencias(sorteios)
    assert js["atrasos"] == [list(x) for x in estatisticas.atrasos(sorteios)]
    assert js["tabela"] == probabilidades.tabela()


def test_limites_de_6_dezenas_iguais_as_regras_originais():
    assert antipopular.limites(6) == {"ate31": 3, "pares_seguidos": 1, "sequencia": 3, "linha": 4, "coluna": 3, "diagonal": 3}
    with pytest.raises(ValueError):
        antipopular.limites(21)


@pytest.mark.parametrize("dezenas", [7, 10, 15, 20])
def test_aposta_maior_com_jogo_sorteado_dentro(dezenas):
    sorteado = [7, 19, 34, 42, 53, 58]
    extras = [d for d in (2, 13, 26, 37, 45, 50, 60, 9, 22, 31, 40, 47, 56, 15) if d not in sorteado][: dezenas - 6]
    avaliacao = avaliar(sorteado + extras, {mascara(sorteado)})
    assert "contém uma combinação já sorteada" in avaliacao["penalidades"]
    assert len(avaliacao["dezenas"]) == dezenas


@pytest.mark.parametrize("dezenas", [6, 8, 12, 16, 20])
def test_aprovacao_parecida_em_todos_os_tamanhos(dezenas):
    gerador = random.Random(dezenas)
    aprovados = sum(antipopular.pouco_popular(gerador.sample(range(1, 61), dezenas)) for _ in range(3000))
    assert 0.15 < aprovados / 3000 < 0.6
