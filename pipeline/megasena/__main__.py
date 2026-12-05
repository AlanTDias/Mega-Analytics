import argparse
import json
import sys
from pathlib import Path

from . import backtest, config, historico
from .fonte import ErroFonte, Fonte
from .importador import conferir_com_fonte, importar, resumo
from .publicacao import publicar


def caminho_historico() -> Path:
    return config.PASTA_DADOS / "historico.json"


def progresso(feitos: int, total: int) -> None:
    if feitos == total or feitos % 100 == 0:
        print(f"  {feitos}/{total} concursos", file=sys.stderr)


def fonte_configurada() -> Fonte | None:
    url = config.FONTE_RESULTADOS_URL
    return Fonte(url) if url else None


def cmd_importar(args) -> int:
    fonte = None if args.sem_fonte else fonte_configurada()
    if fonte is None and not args.planilha and not args.url_site:
        print("Nada a importar: configure FONTE_RESULTADOS_URL ou use --planilha.", file=sys.stderr)
        return 1
    relatorio = importar(caminho_historico(), fonte, args.planilha, args.url_site, progresso)
    if fonte and relatorio.total:
        relatorio.divergencias = conferir_com_fonte(historico.carregar(caminho_historico()), fonte)
    print(resumo(relatorio))
    return 0 if relatorio.ok else 1


def cmd_conferir(args) -> int:
    concursos = historico.carregar(caminho_historico())
    problemas = historico.problemas_de_integridade(concursos)
    fonte = fonte_configurada()
    divergencias = conferir_com_fonte(concursos, fonte) if fonte and concursos else []
    for linha in problemas + divergencias:
        print(linha)
    if concursos:
        for c in concursos[-5:]:
            print(c.numero, c.data, " ".join(f"{d:02d}" for d in c.dezenas))
    print("OK" if not problemas and not divergencias else "FALHOU")
    return 0 if not problemas and not divergencias else 1


def cmd_backtest(args) -> int:
    concursos = historico.carregar(caminho_historico())
    resultado = backtest.executar(concursos, args.jogos, args.simulacoes, args.semente, args.inicio, progresso)
    destino = config.PASTA_DADOS / "backtest.json"
    destino.write_text(json.dumps(resultado, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for e in resultado["estrategias"]:
        testes = e["teste_acaso"]
        print(
            f"{e['nome']:<28} acertos/jogo {testes['acertos_por_jogo']['observado']:.4f} "
            f"(p={testes['acertos_por_jogo']['p_valor']:.3f})  quadras {e['quadra']['media']:.1f} "
            f"(p={testes['premiados']['p_valor']:.3f})"
        )
    print(resultado["conclusao"])
    return 0


def cmd_publicar(args) -> int:
    arquivos = publicar(config.RAIZ / "site", config.PASTA_DADOS, config.PASTA_SITE)
    print(f"{len(arquivos)} arquivos em {config.PASTA_SITE}")
    return 0


def cmd_tudo(args) -> int:
    for etapa in (cmd_importar, cmd_backtest, cmd_publicar):
        codigo = etapa(args)
        if codigo:
            return codigo
    return 0


def adicionar_opcoes_importar(p) -> None:
    p.add_argument("--planilha", type=Path, help="Planilha .xlsx com o histórico")
    p.add_argument("--url-site", help="Site publicado de onde baixar o histórico anterior")
    p.add_argument("--sem-fonte", action="store_true", help="Não consulta a fonte online")


def adicionar_opcoes_backtest(p) -> None:
    p.add_argument("--jogos", type=int, default=10, help="Jogos por concurso em cada simulação")
    p.add_argument("--simulacoes", type=int, default=30)
    p.add_argument("--semente", type=int, default=2026)
    p.add_argument("--inicio", type=int, default=101, help="Primeiro concurso testado")


def montar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="megasena")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("importar", help="Importa resultados para dados/historico.json")
    adicionar_opcoes_importar(p)
    p.set_defaults(funcao=cmd_importar)

    p = sub.add_parser("conferir", help="Confere a integridade do histórico")
    p.set_defaults(funcao=cmd_conferir)

    p = sub.add_parser("backtest", help="Gera dados/backtest.json")
    adicionar_opcoes_backtest(p)
    p.set_defaults(funcao=cmd_backtest)

    p = sub.add_parser("publicar", help="Monta o site estático em site_publicado/")
    p.set_defaults(funcao=cmd_publicar)

    p = sub.add_parser("tudo", help="Importa, roda o backtest e publica")
    adicionar_opcoes_importar(p)
    adicionar_opcoes_backtest(p)
    p.set_defaults(funcao=cmd_tudo)
    return parser


def principal(argv=None) -> int:
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8", errors="replace")
    args = montar_parser().parse_args(argv)
    try:
        return args.funcao(args)
    except (ErroFonte, ValueError, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(principal())
