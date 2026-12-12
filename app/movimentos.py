from sqlalchemy import select, text

from .consultas import saldos
from .modelos import Movimento


class Conflito(ValueError):
    pass


def registrar(sessao, entrada):
    if sessao.bind.dialect.name == "postgresql":
        # O primeiro domínio protege o ID global. O segundo serializa o saldo por categoria.
        sessao.execute(
            text("SELECT pg_advisory_xact_lock(1501, hashtext(:id))"),
            {"id": entrada.id},
        )
        sessao.execute(
            text("SELECT pg_advisory_xact_lock(1502, hashtext(:tipo))"),
            {"tipo": entrada.tipo},
        )
    campos = entrada.model_dump()
    atual = sessao.get(Movimento, entrada.id)
    if atual:
        if any(getattr(atual, k) != v for k, v in campos.items()):
            raise Conflito("O ID já existe com outro conteúdo")
        return {"id": atual.id, "resultado": "ja_registrado"}
    ultimo = sessao.execute(
        select(Movimento.data, Movimento.id)
        .where(Movimento.tipo == entrada.tipo)
        .order_by(Movimento.data.desc(), Movimento.id.desc())
        .limit(1)
    ).first()
    if ultimo and (entrada.data, entrada.id) <= tuple(ultimo):
        raise Conflito("Registre em ordem de data e, no mesmo dia, em ordem de ID")
    if entrada.operacao == "estorno":
        original = sessao.get(Movimento, entrada.estorna)
        if (
            not original
            or original.operacao == "estorno"
            or (original.tipo, original.destino, original.origem, original.quantidade)
            != (entrada.tipo, entrada.origem, entrada.destino, entrada.quantidade)
        ):
            raise Conflito("O estorno deve inverter exatamente um movimento original")
        if sessao.scalar(select(Movimento.id).where(Movimento.estorna == original.id)):
            raise Conflito("O movimento original já foi estornado")
    if (
        entrada.origem != "EXTERNO"
        and saldos(sessao, entrada.tipo)["posicoes"].get(entrada.origem, 0)
        < entrada.quantidade
    ):
        raise Conflito("Saldo insuficiente na origem")
    sessao.add(Movimento(**campos))
    sessao.flush()
    return {"id": entrada.id, "resultado": "registrado"}
