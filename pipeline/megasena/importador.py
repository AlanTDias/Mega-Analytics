from dataclasses import dataclass, field
from pathlib import Path

import httpx

from . import historico
from .fonte import CABECALHOS, Fonte
from .historico import Concurso
from .planilha import ler_planilha


@dataclass
class Relatorio:
    total: int = 0
    novos: int = 0
    ultimo: Concurso | None = None
    problemas: list[str] = field(default_factory=list)
    divergencias: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problemas and not self.divergencias


def baixar_publicado(url_site: str, cliente=None) -> list[Concurso]:
    url = url_site.rstrip("/") + "/dados/historico.json"
    cliente = cliente or httpx.Client(headers=CABECALHOS, timeout=60, follow_redirects=True)
    try:
        resposta = cliente.get(url)
        if resposta.status_code != 200:
            return []
        return [Concurso.de_dict(c) for c in resposta.json()["concursos"]]
    except (httpx.HTTPError, ValueError, KeyError):
        return []


def conferir_com_fonte(concursos: list[Concurso], fonte: Fonte, quantidade: int = 5) -> list[str]:
    por_numero = {c.numero: c for c in concursos}
    ultimo = fonte.ultimo()
    divergencias = []
    if ultimo.numero not in por_numero:
        divergencias.append(f"último concurso da fonte ({ultimo.numero}) não está no histórico")
    inicio = max(1, ultimo.numero - quantidade + 1)
    for remoto in [ultimo] + [fonte.concurso(n) for n in range(inicio, ultimo.numero)]:
        local = por_numero.get(remoto.numero)
        if local is not None and local.para_dict() != remoto.para_dict():
            divergencias.append(f"concurso {remoto.numero} difere da fonte")
    if len(concursos) != ultimo.numero:
        divergencias.append(f"histórico tem {len(concursos)} concursos, a fonte indica {ultimo.numero}")
    return divergencias


def importar(
    caminho: Path,
    fonte: Fonte | None = None,
    planilha: Path | None = None,
    url_site: str | None = None,
    progresso=None,
) -> Relatorio:
    concursos = historico.carregar(caminho)
    if not concursos and url_site:
        concursos = baixar_publicado(url_site)
    antes = {c.numero for c in concursos}

    if planilha:
        concursos = historico.mesclar(concursos, ler_planilha(planilha))

    if fonte:
        ultimo = fonte.ultimo()
        faltantes = [n for n in historico.numeros_faltantes(concursos, ultimo.numero) if n != ultimo.numero]
        novos = fonte.varios(faltantes, progresso) if faltantes else []
        concursos = historico.mesclar(concursos, novos + [ultimo])

    relatorio = Relatorio(
        total=len(concursos),
        novos=len({c.numero for c in concursos} - antes),
        ultimo=concursos[-1] if concursos else None,
        problemas=historico.problemas_de_integridade(concursos),
    )
    if concursos:
        historico.salvar(caminho, concursos)
    return relatorio


def resumo(relatorio: Relatorio) -> str:
    linhas = [f"Concursos no histórico: {relatorio.total} (novos: {relatorio.novos})"]
    if relatorio.ultimo:
        u = relatorio.ultimo
        dezenas = " ".join(f"{d:02d}" for d in u.dezenas)
        linhas.append(f"Último: {u.numero} em {u.data} — {dezenas}")
    linhas += [f"PROBLEMA: {p}" for p in relatorio.problemas]
    linhas += [f"DIVERGÊNCIA: {d}" for d in relatorio.divergencias]
    linhas.append("Integridade: OK" if relatorio.ok else "Integridade: FALHOU")
    return "\n".join(linhas)
