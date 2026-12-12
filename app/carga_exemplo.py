import csv
from pathlib import Path

from sqlalchemy.orm import Session

from .modelos import Base, Entrada, engine
from .movimentos import registrar


def carregar(sessao):
    caminho = Path(__file__).resolve().parents[1] / "dados/exemplo/movimentos.csv"
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            linha["quantidade"] = int(linha["quantidade"])
            registrar(sessao, Entrada(**linha))


def executar():
    Base.metadata.create_all(engine)
    with Session(engine) as s, s.begin():
        carregar(s)


if __name__ == "__main__":
    executar()
