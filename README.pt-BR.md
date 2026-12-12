# Controle de vasilhames retornáveis

[![Read in English](docs/readme-en.svg)](README.md)

Uma distribuidora recebe 20 caixas, envia oito à ALFA e depois registra devolução, avaria e transferência para BETA. A API FastAPI reconstrói a custódia pelo histórico imutável de eventos. Uma caixa avariada continua contabilizada, embora esteja indisponível para remessa.

![Relatório de custódia comparando depósito, ALFA, BETA e avarias em 2 e 5 de abril](docs/report-pt.png)

*Resumo das duas consultas de saldo. Os três indicadores acima da tabela mostram a posição de 5 de abril.*

## Consultar as movimentações

Use o Docker Compose e o PowerShell na raiz do repositório. A API carrega automaticamente os cinco [movimentos de exemplo](dados/exemplo/movimentos.csv). Repetir o comando de carga exercita o tratamento de duplicatas. Aguarde a [API interativa](http://127.0.0.1:8015/docs) abrir antes de enviar as consultas.

```powershell
docker compose up --build -d
docker compose exec -T api python -m app.carga_exemplo
Invoke-RestMethod 'http://127.0.0.1:8015/saldos?tipo=CAIXA-R20&data=2025-04-02'
Invoke-RestMethod 'http://127.0.0.1:8015/saldos?tipo=CAIXA-R20&data=2025-04-05'
Invoke-RestMethod 'http://127.0.0.1:8015/locais/ALFA/extrato?tipo=CAIXA-R20'
docker compose exec -T api python -m pytest -q
docker compose stop
```

| Data | Depósito | ALFA | BETA | Avaria | Em custódia |
|---|---:|---:|---:|---:|---:|
| 02/04/2025 | 12 | 8 | 0 | 0 | 20 |
| 05/04/2025 | 15 | 2 | 2 | 1 | 20 |

O extrato da ALFA apresenta a sequência **+8, −3, −1, −2**. Três caixas voltam ao depósito, uma segue para a triagem de avarias e duas vão para BETA. Compare cada data com os [saldos esperados](dados/esperados/saldos.csv).

## Experimentar uma devolução inválida

Antes de parar os serviços, use `POST /movimentos` na API interativa com os dados abaixo.

```json
{"id":"M06","tipo":"CAIXA-R20","data":"2025-04-06","operacao":"devolucao","origem":"BETA","destino":"DEP","quantidade":3}
```

Espere HTTP **409**. BETA possui somente duas caixas. A recusa mantém os saldos intactos. Caso envie a mesma solicitação com duas unidades, os saldos locais mudarão.

## Regras de consistência e testes

- A [validação de rotas](app/modelos.py) distingue entrada, remessa, devolução, transferência, avaria e estorno. Novas aquisições entram por `EXTERNO → DEP`.
- O [registro de movimentos](app/movimentos.py) exige ordem crescente de data e ID por tipo de vasilhame. Repetir o mesmo ID e conteúdo retorna `ja_registrado`. Conteúdos conflitantes são recusados. O estorno inverte integralmente a rota e a quantidade originais, preservando o histórico.
- Travas de transação do PostgreSQL protegem os IDs e os saldos por categoria. Os [testes](tests/test_vasilhames.py) usam SQLite temporário para cenários da API e um esquema PostgreSQL isolado para retiradas concorrentes.

Use `docker compose stop` para liberar a porta `8015` e conservar o volume local. Os dados de exemplo e as credenciais do Compose são fictícios.

---

[**Desenvolvedor Christian Sousa**](https://christiansousa.dev)
