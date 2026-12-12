# Returnable container tracking

[![Ler em português (PT-BR)](docs/readme-pt-br.svg)](README.pt-BR.md)

A distributor receives 20 crates, ships eight to ALFA and later records returns, damage and a transfer to BETA. This FastAPI service reconstructs custody from an immutable movement log. A damaged crate is still accounted for, even though it cannot be shipped.

![Custody report comparing warehouse, ALFA, BETA and damaged units on April 2 and April 5](docs/report-en.png)

*Summary of the two balance queries. The three figures above the table describe April 5.*

## Query the sample ledger

Use Docker Compose and PowerShell from the repository root. The API loads the five [sample movements](dados/exemplo/movimentos.csv) at startup. Running the loader again exercises duplicate handling. Wait until the [interactive API](http://127.0.0.1:8015/docs) opens before sending the queries.

```powershell
docker compose up --build -d
docker compose exec -T api python -m app.carga_exemplo
Invoke-RestMethod 'http://127.0.0.1:8015/saldos?tipo=CAIXA-R20&data=2025-04-02'
Invoke-RestMethod 'http://127.0.0.1:8015/saldos?tipo=CAIXA-R20&data=2025-04-05'
Invoke-RestMethod 'http://127.0.0.1:8015/locais/ALFA/extrato?tipo=CAIXA-R20'
docker compose exec -T api python -m pytest -q
docker compose stop
```

| Date | Warehouse | ALFA | BETA | Damaged | In custody |
|---|---:|---:|---:|---:|---:|
| 2025-04-02 | 12 | 8 | 0 | 0 | 20 |
| 2025-04-05 | 15 | 2 | 2 | 1 | 20 |

The ALFA statement shows the sequence **+8, −3, −1, −2**. A return of three goes to the warehouse, one unit moves into damage inspection and two move to BETA. Compare each snapshot with the [expected balances](dados/esperados/saldos.csv).

## Try an invalid return

Before stopping the stack, use `POST /movimentos` in the interactive API with this body.

```json
{"id":"M06","tipo":"CAIXA-R20","data":"2025-04-06","operacao":"devolucao","origem":"BETA","destino":"DEP","quantidade":3}
```

Expect HTTP **409**. BETA has only two crates. The rejected movement leaves balances unchanged. The same request for two units would modify the local example.

## Consistency rules and tests

- [Route validation](app/modelos.py) distinguishes acquisition, shipment, return, transfer, damage and reversal. New acquisitions enter through `EXTERNO → DEP`.
- [Movement recording](app/movimentos.py) requires ascending date and ID within each container type. Retrying the same ID and payload returns `ja_registrado`. A conflicting payload is rejected. A reversal swaps the original route and quantity in full, preserving history.
- PostgreSQL transaction locks protect both movement IDs and balances by container type. The [tests](tests/test_vasilhames.py) use temporary SQLite storage for API scenarios and an isolated PostgreSQL schema for concurrent withdrawals.

Use `docker compose stop` to release port `8015` while preserving the local volume. The sample data and Compose credentials are fictitious.

---

[**Developer Christian Sousa**](https://christiansousa.dev)
