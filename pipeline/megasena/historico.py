import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

FAIXAS = ("sena", "quina", "quadra")


@dataclass
class Concurso:
    numero: int
    data: str
    dezenas: list[int]
    ordem_sorteio: list[int] = field(default_factory=list)
    ganhadores: dict[str, int] = field(default_factory=lambda: dict.fromkeys(FAIXAS, 0))
    premios: dict[str, float] = field(default_factory=lambda: dict.fromkeys(FAIXAS, 0.0))
    acumulado: bool = False
    arrecadado: float = 0.0

    def __post_init__(self):
        self.dezenas = sorted(int(d) for d in self.dezenas)
        self.ordem_sorteio = [int(d) for d in self.ordem_sorteio]
        validar_dezenas(self.dezenas, f"concurso {self.numero}")
        date.fromisoformat(self.data)

    def para_dict(self) -> dict:
        return {
            "numero": self.numero,
            "data": self.data,
            "dezenas": self.dezenas,
            "ordem_sorteio": self.ordem_sorteio,
            "ganhadores": self.ganhadores,
            "premios": self.premios,
            "acumulado": self.acumulado,
            "arrecadado": self.arrecadado,
        }

    @classmethod
    def de_dict(cls, dados: dict) -> "Concurso":
        return cls(**dados)


def validar_dezenas(dezenas: list[int], contexto: str = "jogo") -> None:
    if len(dezenas) != 6 or len(set(dezenas)) != 6 or not all(1 <= d <= 60 for d in dezenas):
        raise ValueError(f"{contexto}: dezenas inválidas {dezenas}")


def carregar(caminho: Path) -> list[Concurso]:
    if not caminho.exists():
        return []
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    return [Concurso.de_dict(c) for c in dados["concursos"]]


def serializar(concursos: list[Concurso]) -> str:
    ordenados = sorted(concursos, key=lambda c: c.numero)
    linhas = ",\n".join(json.dumps(c.para_dict(), ensure_ascii=False, separators=(",", ":")) for c in ordenados)
    return f'{{"total":{len(ordenados)},"concursos":[\n{linhas}\n]}}\n'


def salvar(caminho: Path, concursos: list[Concurso]) -> bool:
    conteudo = serializar(concursos)
    if caminho.exists() and caminho.read_text(encoding="utf-8") == conteudo:
        return False
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(".tmp")
    temporario.write_text(conteudo, encoding="utf-8", newline="\n")
    temporario.replace(caminho)
    return True


def mesclar(existentes: list[Concurso], novos: list[Concurso]) -> list[Concurso]:
    por_numero = {c.numero: c for c in existentes}
    por_numero.update({c.numero: c for c in novos})
    return sorted(por_numero.values(), key=lambda c: c.numero)


def numeros_faltantes(concursos: list[Concurso], ultimo: int) -> list[int]:
    presentes = {c.numero for c in concursos}
    return [n for n in range(1, ultimo + 1) if n not in presentes]


def problemas_de_integridade(concursos: list[Concurso]) -> list[str]:
    problemas = []
    if not concursos:
        return ["histórico vazio"]
    numeros = [c.numero for c in concursos]
    if len(set(numeros)) != len(numeros):
        problemas.append("concursos duplicados")
    faltando = numeros_faltantes(concursos, max(numeros))
    if faltando:
        amostra = ", ".join(map(str, faltando[:10]))
        problemas.append(f"{len(faltando)} concursos faltando (ex.: {amostra})")
    for anterior, atual in zip(concursos, concursos[1:]):
        if atual.data < anterior.data:
            problemas.append(f"data fora de ordem no concurso {atual.numero}")
    return problemas
