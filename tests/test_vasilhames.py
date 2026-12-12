import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app import main
from app.modelos import Base, Entrada
from app.movimentos import registrar, Conflito


def movimento(**campos):
    return dict(
        {
            "id": "M06",
            "tipo": "CAIXA-R20",
            "data": "2025-04-06",
            "operacao": "devolucao",
            "origem": "BETA",
            "destino": "DEP",
            "quantidade": 3,
        },
        **campos,
    )


def test_amostra_e_regras(tmp_path, monkeypatch):
    monkeypatch.setattr(
        main, "engine", create_engine("sqlite:///" + str(tmp_path / "teste.db"))
    )
    with TestClient(main.app) as client:
        rota = "/saldos?tipo=CAIXA-R20&data="
        assert client.get(rota + "2025-04-02").json()["posicoes"]["DEP"] == 12
        assert client.get(rota + "2025-04-05").json()["posicoes"] == {
            "DEP": 15,
            "ALFA": 2,
            "BETA": 2,
            "AVARIA": 1,
        }
        assert client.post("/movimentos", json=movimento()).status_code == 409
        assert (
            client.post("/movimentos", json=movimento(quantidade=0)).status_code == 422
        )
        assert (
            client.post(
                "/movimentos", json=movimento(origem="BETA", destino="BETA")
            ).status_code
            == 422
        )
        repetido = movimento(
            id="M02",
            data="2025-04-02",
            operacao="remessa",
            origem="DEP",
            destino="ALFA",
            quantidade=8,
        )
        assert (
            client.post("/movimentos", json=repetido).json()["resultado"]
            == "ja_registrado"
        )
        cancelado = movimento(
            operacao="estorno",
            estorna="M05",
            origem="BETA",
            destino="ALFA",
            quantidade=2,
        )
        assert client.post("/movimentos", json=cancelado).status_code == 200
        assert (
            client.post("/movimentos", json={**cancelado, "id": "M07"}).status_code
            == 409
        )
        assert (
            client.get("/locais/ALFA/extrato?tipo=CAIXA-R20").json()["saldo_final"] == 4
        )


def test_concorrencia_postgres():
    import pytest

    url = os.getenv("DATABASE_URL", "")
    if not url.startswith("postgresql"):
        pytest.skip("Executar no Compose para exercitar concorrência PostgreSQL")
    db = create_engine(url)
    esquema = "teste_" + uuid4().hex
    with db.begin() as c:
        c.execute(text("CREATE SCHEMA " + esquema))
    isolado = create_engine(url, connect_args={"options": "-csearch_path=" + esquema})
    try:
        Base.metadata.create_all(isolado)
        base = movimento(
            id="E0", operacao="entrada", origem="EXTERNO", destino="DEP", quantidade=5
        )
        with Session(isolado) as sessao, sessao.begin():
            registrar(sessao, Entrada(**base))

        def enviar(id):
            with Session(isolado) as sessao:
                try:
                    with sessao.begin():
                        registrar(
                            sessao,
                            Entrada(
                                **{
                                    **base,
                                    "id": id,
                                    "operacao": "remessa",
                                    "origem": "DEP",
                                    "destino": "ALFA",
                                    "quantidade": 4,
                                }
                            ),
                        )
                    return True
                except Conflito:
                    return False

        with ThreadPoolExecutor(2) as executor:
            assert sum(executor.map(enviar, ["R1", "R2"])) == 1
    finally:
        isolado.dispose()
        with db.begin() as c:
            c.execute(text("DROP SCHEMA " + esquema + " CASCADE"))
        db.dispose()
