# Controle de vasilhames retornáveis

Consulte a custódia histórica das embalagens fictícias CAIXA-R20. A distribuidora acompanha o depósito, os clientes ALFA e BETA e a triagem de avarias. A API informa disponibilidade no depósito e distingue embalagens avariadas das unidades ainda em condição de uso.

## Demonstração local

Requer Docker Compose. As cinco movimentações de exemplo são carregadas automaticamente ao iniciar.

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

Visite http://127.0.0.1:8015/docs para registrar movimentos. Por exemplo, a devolução de três unidades por BETA em 06/04 é recusada porque o cliente tem apenas duas. O extrato exibe o ID, os locais, a variação e o saldo após cada evento.

## Modelo

A tabela de eventos é a fonte de verdade. Cada ID identifica um movimento imutável. Reentregar seu conteúdo é seguro e a reconstrução do saldo usa data e ID em ordem crescente. Registros retroativos são recusados. O estorno integral inverte a rota e preserva o original. Uma transação com trava consultiva por categoria impede retiradas concorrentes acima do disponível. Cada nova entrada representa aquisição externa. O depósito é a única origem de remessa e a avaria é um local de custódia.

O [CSV de eventos](dados/exemplo/movimentos.csv) e os [saldos esperados](dados/esperados/saldos.csv) são inteiramente fictícios. A suíte usa SQLite temporário para a API e cria um esquema PostgreSQL efêmero para o ensaio de concorrência.
