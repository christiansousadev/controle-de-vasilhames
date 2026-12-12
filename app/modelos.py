import os
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator
from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    ForeignKey,
    Integer,
    String,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Movimento(Base):
    __tablename__ = "movimentos"
    __table_args__ = (
        CheckConstraint("quantidade > 0"),
        CheckConstraint("origem <> destino"),
    )
    id = Column(String, primary_key=True)
    tipo = Column(String, nullable=False, index=True)
    data = Column(Date, nullable=False)
    operacao = Column(String, nullable=False)
    origem = Column(String, nullable=False)
    destino = Column(String, nullable=False)
    quantidade = Column(Integer, nullable=False)
    estorna = Column(String, ForeignKey("movimentos.id"), unique=True)


engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///./vasilhames.db"))
LOCAIS = {"DEP", "ALFA", "BETA", "AVARIA"}
CLIENTES = {"ALFA", "BETA"}


class Entrada(BaseModel):
    id: str = Field(min_length=1, max_length=60)
    tipo: str = Field(min_length=1, max_length=50)
    data: date
    operacao: Literal[
        "entrada", "remessa", "devolucao", "avaria", "transferencia", "estorno"
    ]
    origem: str
    destino: str
    quantidade: int = Field(strict=True, gt=0, le=2147483647)
    estorna: str | None = None

    @model_validator(mode="after")
    def rota(self):
        if self.origem == self.destino:
            raise ValueError("Origem e destino devem ser distintos")
        if self.operacao == "estorno":
            if not self.estorna:
                raise ValueError("Indique o evento original")
            return self
        rotas = {
            "entrada": self.origem == "EXTERNO" and self.destino == "DEP",
            "remessa": self.origem == "DEP" and self.destino in CLIENTES,
            "devolucao": self.origem in CLIENTES and self.destino == "DEP",
            "avaria": self.origem in CLIENTES | {"DEP"} and self.destino == "AVARIA",
            "transferencia": self.origem in CLIENTES and self.destino in CLIENTES,
        }
        if self.estorna or not rotas[self.operacao]:
            raise ValueError("Rota inválida para a operação")
        return self
