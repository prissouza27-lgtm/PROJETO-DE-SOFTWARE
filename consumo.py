from datetime import date
from banco import conectar, criar_tabelas


def preparar_consumo():
    """Cria a tabela de consumo, caso ainda não exista."""

    criar_tabelas()

    with conectar() as conexao:
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS registro_consumo (
                id_consumo INTEGER PRIMARY KEY AUTOINCREMENT,
                id_produto INTEGER NOT NULL,
                data_consumo TEXT NOT NULL,
                quantidade_consumida REAL NOT NULL
                    CHECK (quantidade_consumida > 0),
                FOREIGN KEY (id_produto)
                    REFERENCES produto(id_produto)
            )
        """)


def registrar_consumo(id_produto, quantidade):
    """Registra o consumo e atualiza o estoque."""

    if quantidade <= 0:
        raise ValueError("O consumo deve ser maior que zero.")

    preparar_consumo()

    with conectar() as conexao:
        cursor = conexao.execute(
            """
            SELECT quantidade_estoque
            FROM produto
            WHERE id_produto = ?
            """,
            (id_produto,)
        )

        produto = cursor.fetchone()

        if produto is None:
            raise ValueError("Produto não encontrado.")

        estoque_atual = produto[0]

        if quantidade > estoque_atual:
            raise ValueError(
                "O consumo não pode superar o estoque disponível."
            )

        novo_estoque = estoque_atual - quantidade

        conexao.execute(
            """
            UPDATE produto
            SET quantidade_estoque = ?
            WHERE id_produto = ?
            """,
            (novo_estoque, id_produto)
        )

        conexao.execute(
            """
            INSERT INTO registro_consumo
                (id_produto, data_consumo, quantidade_consumida)
            VALUES (?, ?, ?)
            """,
            (id_produto, date.today().isoformat(), quantidade)
        )

    return novo_estoque
