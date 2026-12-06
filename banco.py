import sqlite3


NOME_BANCO = "creche_em_dia.db"


def conectar():
    """Abre uma conexão com o banco SQLite."""
    return sqlite3.connect(NOME_BANCO)


def criar_tabelas():
    """Cria a tabela de produtos, caso ainda não exista."""

    with conectar() as conexao:
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS produto (
                id_produto INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                unidade_medida TEXT NOT NULL
                    CHECK (unidade_medida IN ('kg', 'litro', 'unidade')),
                quantidade_estoque REAL NOT NULL DEFAULT 0
                    CHECK (quantidade_estoque >= 0),
                estoque_minimo REAL NOT NULL DEFAULT 0
                    CHECK (estoque_minimo >= 0)
            )
        """)


def cadastrar_produto(nome, unidade_medida, quantidade_estoque, estoque_minimo):
    """Valida e cadastra um produto no banco."""

    if not nome or not nome.strip():
        raise ValueError("O nome do produto é obrigatório.")

    if unidade_medida not in ("kg", "litro", "unidade"):
        raise ValueError("Unidade de medida inválida.")

    if quantidade_estoque < 0 or estoque_minimo < 0:
        raise ValueError("As quantidades não podem ser negativas.")

    with conectar() as conexao:
        cursor = conexao.execute(
            """
            INSERT INTO produto
                (nome, unidade_medida, quantidade_estoque, estoque_minimo)
            VALUES (?, ?, ?, ?)
            """,
            (nome.strip(), unidade_medida, quantidade_estoque, estoque_minimo)
        )

        return cursor.lastrowid
