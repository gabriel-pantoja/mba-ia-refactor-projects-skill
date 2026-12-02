"""Persistência de usuários. `to_dict` nunca expõe a senha."""


def to_dict(row):
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


def listar(conn):
    return [to_dict(r) for r in conn.execute("SELECT * FROM usuarios").fetchall()]


def buscar_por_id(conn, usuario_id):
    row = conn.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    return to_dict(row) if row else None


def buscar_row_por_email(conn, email):
    """Retorna a linha completa (inclui hash) — uso exclusivo da autenticação."""
    return conn.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()


def inserir(conn, nome, email, senha_hash, tipo):
    cur = conn.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, senha_hash, tipo),
    )
    conn.commit()
    return cur.lastrowid


def contar(conn):
    return conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
