"""Persistência de produtos (queries parametrizadas)."""


def to_dict(row):
    return {
        "id": row["id"],
        "nome": row["nome"],
        "descricao": row["descricao"],
        "preco": row["preco"],
        "estoque": row["estoque"],
        "categoria": row["categoria"],
        "ativo": row["ativo"],
        "criado_em": row["criado_em"],
    }


def listar(conn):
    rows = conn.execute("SELECT * FROM produtos").fetchall()
    return [to_dict(r) for r in rows]


def buscar_por_id(conn, produto_id):
    row = conn.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    return to_dict(row) if row else None


def buscar_por_ids(conn, ids):
    ids = list(set(ids))
    if not ids:
        return {}
    marcadores = ",".join("?" * len(ids))
    rows = conn.execute(f"SELECT * FROM produtos WHERE id IN ({marcadores})", ids).fetchall()
    return {r["id"]: to_dict(r) for r in rows}


def pesquisar(conn, termo=None, categoria=None, preco_min=None, preco_max=None):
    query, params = "SELECT * FROM produtos WHERE 1=1", []
    if termo:
        query += " AND (nome LIKE ? OR descricao LIKE ?)"
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        query += " AND categoria = ?"
        params.append(categoria)
    if preco_min is not None:
        query += " AND preco >= ?"
        params.append(preco_min)
    if preco_max is not None:
        query += " AND preco <= ?"
        params.append(preco_max)
    return [to_dict(r) for r in conn.execute(query, params).fetchall()]


def inserir(conn, nome, descricao, preco, estoque, categoria):
    cur = conn.execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (nome, descricao, preco, estoque, categoria),
    )
    conn.commit()
    return cur.lastrowid


def atualizar(conn, produto_id, nome, descricao, preco, estoque, categoria):
    conn.execute(
        "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
        (nome, descricao, preco, estoque, categoria, produto_id),
    )
    conn.commit()


def remover(conn, produto_id):
    conn.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
    conn.commit()


def contar(conn):
    return conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
