import shutil
from pathlib import Path

ARQUIVOS_DE_DADOS = ("historico.json", "backtest.json")
IGNORAR = shutil.ignore_patterns("package.json", "*.map")


def publicar(pasta_site: Path, pasta_dados: Path, destino: Path) -> list[str]:
    faltando = [nome for nome in ARQUIVOS_DE_DADOS if not (pasta_dados / nome).exists()]
    if faltando:
        raise FileNotFoundError(f"arquivos ausentes em {pasta_dados}: {', '.join(faltando)}")
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(pasta_site, destino, ignore=IGNORAR)
    (destino / "dados").mkdir(exist_ok=True)
    for nome in ARQUIVOS_DE_DADOS:
        shutil.copy2(pasta_dados / nome, destino / "dados" / nome)
    (destino / ".nojekyll").write_text("", encoding="utf-8")
    return sorted(str(p.relative_to(destino)).replace("\\", "/") for p in destino.rglob("*") if p.is_file())
