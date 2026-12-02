"""Persistência de pedidos e itens, com operações transacionais."""
from src.errors import ValidationError


def _agrupar(rows):
    pedidos = {}
    for r in rows:
        pedido = pedidos.setdefault(r["id"], {
            "id": r["id"],
            "usuario_id": r["usuario_id"],
            "status": r["status"],
            "total": r["total"],
            "criado_em": r["criado_em"],
            "itens": [],
        })
        if r["produto_id"] is not None:
            pedido["itens"].append({
                "produto_id": r["produto_id"],
                "produto_nome": r["produto_nome"] or "Desconhecido",
                "quantidade": r["quantidade"],
                "preco_unitario": r["preco_unitario"],
            })
    return list(pedidos.values())


def listar(conn, usuario_id=None):
    """Lista pedidos com itens em uma única query (sem N+1)."""
    rows = conn.execute(
        """
        SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
               i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
        FROM pedidos p
        LEFT JOIN itens_pedido i ON i.pedido_id = p.id
        LEFT JOIN produtos pr ON pr.id = i.produto_id
        WHERE (? IS NULL OR p.usuario_id = ?)
        ORDER BY p.id, i.id
        """,
        (usuario_id, usuario_id),
    ).fetchall()
    return _agrupar(rows)


def buscar_status(conn, pedido_id):
    row = conn.execute("SELECT status FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
    return row["status"] if row else None


def inserir_com_itens(conn, usuario_id, itens, total, status):
    """Cria pedido, itens e baixa estoque em uma única transação."""
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, status, total),
        )
        pedido_id = cur.lastrowid
        for item in itens:
            cur.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (item["quantidade"], item["produto_id"], item["quantidade"]),
            )
            if cur.rowcount == 0:
                raise ValidationError(f"Estoque insuficiente para o produto {item['produto_id']}")
            cur.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) "
                "SELECT ?, id, ?, preco FROM produtos WHERE id = ?",
                (pedido_id, item["quantidade"], item["produto_id"]),
            )
        conn.commit()
        return pedido_id
    except Exception:
        conn.rollback()
        raise


def atualizar_status(conn, pedido_id, novo_status, devolver_estoque=False):
    """Atualiza status; opcionalmente devolve o estoque dos itens (atômico)."""
    try:
        conn.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
        if devolver_estoque:
            conn.execute(
                "UPDATE produtos SET estoque = estoque + "
                "(SELECT COALESCE(SUM(quantidade), 0) FROM itens_pedido "
                " WHERE pedido_id = ? AND produto_id = produtos.id) "
                "WHERE id IN (SELECT produto_id FROM itens_pedido WHERE pedido_id = ?)",
                (pedido_id, pedido_id),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def resumo_vendas(conn):
    row = conn.execute(
        """
        SELECT COUNT(*) AS total_pedidos,
               COALESCE(SUM(total), 0) AS faturamento,
               COALESCE(SUM(status = 'pendente'), 0) AS pendentes,
               COALESCE(SUM(status = 'aprovado'), 0) AS aprovados,
               COALESCE(SUM(status = 'cancelado'), 0) AS cancelados
        FROM pedidos
        """
    ).fetchone()
    return dict(row)


def contar(conn):
    return conn.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]


def apagar_tudo(conn):
    conn.execute("DELETE FROM itens_pedido")
    conn.execute("DELETE FROM pedidos")
    conn.execute("DELETE FROM produtos")
    conn.execute("DELETE FROM usuarios")
    conn.commit()
