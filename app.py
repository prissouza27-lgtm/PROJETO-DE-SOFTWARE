import streamlit as st
from datetime import date

from banco import conectar, criar_tabelas, cadastrar_produto
from consumo import registrar_consumo, preparar_consumo
from estoque import calcular_duracao_estoque


st.set_page_config(
    page_title="Creche em Dia",
    page_icon="🏠",
    layout="centered"
)

criar_tabelas()
preparar_consumo()


def listar_produtos():
    with conectar() as conexao:
        return conexao.execute(
            """
            SELECT id_produto, nome, unidade_medida,
                   quantidade_estoque, estoque_minimo
            FROM produto
            ORDER BY nome
            """
        ).fetchall()


def calcular_consumo_medio(id_produto):
    with conectar() as conexao:
        resultado = conexao.execute(
            """
            SELECT AVG(consumo_diario)
            FROM (
                SELECT data_consumo,
                       SUM(quantidade_consumida) AS consumo_diario
                FROM registro_consumo
                WHERE id_produto = ?
                GROUP BY data_consumo
            )
            """,
            (id_produto,)
        ).fetchone()

    return resultado[0] if resultado[0] is not None else 0


def preparar_atendimentos():
    with conectar() as conexao:
        conexao.execute(
            """
            CREATE TABLE IF NOT EXISTS atendimento_diario (
                data TEXT PRIMARY KEY,
                quantidade_criancas INTEGER NOT NULL
                    CHECK (quantidade_criancas >= 0)
            )
            """
        )


def registrar_atendimento(quantidade):
    if quantidade < 0:
        raise ValueError(
            "A quantidade de crianças não pode ser negativa."
        )

    with conectar() as conexao:
        conexao.execute(
            """
            INSERT INTO atendimento_diario
                (data, quantidade_criancas)
            VALUES (?, ?)
            ON CONFLICT(data)
            DO UPDATE SET
                quantidade_criancas = excluded.quantidade_criancas
            """,
            (date.today().isoformat(), quantidade)
        )


preparar_atendimentos()


st.title("🏠 Creche em Dia")

st.write(
    "Controle de estoque e previsão de reposição "
    "de insumos da Creche São Francisco."
)

st.info("Ambiente de demonstração do MVP.")

pagina = st.radio(
    "O que deseja fazer?",
    [
        "Cadastrar produto",
        "Registrar consumo",
        "Estoque e alertas"
    ]
)


if pagina == "Cadastrar produto":

    st.header("Cadastrar produto")

    with st.form("form_produto"):

        nome = st.text_input("Nome do produto")

        unidade = st.selectbox(
            "Unidade de medida",
            ["kg", "litro", "unidade"]
        )

        quantidade = st.number_input(
            "Quantidade inicial",
            min_value=0.0,
            step=1.0
        )

        minimo = st.number_input(
            "Estoque mínimo",
            min_value=0.0,
            step=1.0
        )

        salvar = st.form_submit_button
