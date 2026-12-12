from sqlalchemy import or_, select

from .modelos import LOCAIS, Movimento


def eventos(sessao, tipo, ate=None, local=None):
    consulta = select(Movimento).where(Movimento.tipo == tipo)
    if ate:
        consulta = consulta.where(Movimento.data <= ate)
    if local:
        consulta = consulta.where(
            or_(Movimento.origem == local, Movimento.destino == local)
        )
    return sessao.scalars(consulta.order_by(Movimento.data, Movimento.id)).all()


def saldos(sessao, tipo, data=None):
    posicoes = dict.fromkeys(sorted(LOCAIS), 0)
    for evento in eventos(sessao, tipo, data):
        if evento.origem in posicoes:
            posicoes[evento.origem] -= evento.quantidade
        if evento.destino in posicoes:
            posicoes[evento.destino] += evento.quantidade
    custodia = sum(posicoes.values())
    return {
        "tipo": tipo,
        "data": data,
        "posicoes": posicoes,
        "custodia": custodia,
        "em_condicao_de_uso": custodia - posicoes["AVARIA"],
        "disponivel_no_deposito": posicoes["DEP"],
    }


def extrato(sessao, local, tipo):
    saldo = 0
    linhas = []
    for evento in eventos(sessao, tipo, local=local):
        variacao = evento.quantidade if evento.destino == local else -evento.quantidade
        saldo += variacao
        linhas.append(
            {
                "id": evento.id,
                "data": evento.data,
                "operacao": evento.operacao,
                "origem": evento.origem,
                "destino": evento.destino,
                "variacao": variacao,
                "saldo": saldo,
            }
        )
    return {
        "tipo": tipo,
        "local": local,
        "saldo_inicial": 0,
        "saldo_final": saldo,
        "eventos": linhas,
    }
