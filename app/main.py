from contextlib import asynccontextmanager
from datetime import date

from fastapi import FastAPI, HTTPException
from sqlalchemy.orm import Session

from . import consultas
from .carga_exemplo import carregar
from .modelos import Base, Entrada, LOCAIS, engine
from .movimentos import Conflito, registrar


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with Session(engine) as s, s.begin():
        carregar(s)
    yield


app = FastAPI(title="Custódia de vasilhames", lifespan=lifespan)


@app.get("/saldos")
def saldos(tipo: str, data: date | None = None):
    with Session(engine) as s:
        return consultas.saldos(s, tipo, data)


@app.get("/locais/{local}/extrato")
def extrato(local: str, tipo: str):
    if local not in LOCAIS:
        raise HTTPException(404, "Local desconhecido")
    with Session(engine) as s:
        return consultas.extrato(s, local, tipo)


@app.post("/movimentos")
def movimentar(entrada: Entrada):
    try:
        with Session(engine) as s, s.begin():
            return registrar(s, entrada)
    except Conflito as exc:
        raise HTTPException(409, str(exc)) from exc
