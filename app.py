import streamlit as st
from datetime import date

from banco import conectar, criar_tabelas, cadastrar_produto
from consumo import registrar_consumo, preparar_consumo
from estoque import calcular_duracao_estoque


# CONFIGURACAO DA APLICACAO

st.set_page_config(
    page_title="Creche em Dia",
    page_icon="🏠",
    layout="centered"
)

criar_tabelas()
preparar_consumo()


# CONSULTA DE PRODUTOS

def listar_produtos():
    with conectar() as conexao:
        produtos = conexao.execute(
            """
            SELECT id_produto, nome, unidade_medida,
                   quantidade_estoque, estoque_minimo
            FROM produto
            ORDER BY nome
            """
        ).fetchall()

    return produtos


# CALCULO DO CONSUMO MEDIO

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

    if resultado[0] is None:
        return 0

    return resultado[0]


# REGISTRO DE CRIANCAS ATENDIDAS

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
            "A quantidade de criancas nao pode ser negativa."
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


# TELA PRINCIPAL

st.title("🏠 Creche em Dia")

st.write(
    "Controle de estoque e previsao de reposicao "
    "de insumos da Creche Sao Francisco."
)

st.info("Ambiente de demonstracao do MVP.")

pagina = st.radio(
    "O que deseja fazer?",
    [
        "Cadastrar produto",
        "Registrar consumo",
        "Estoque e alertas"
    ]
)


# TELA 1 - CADASTRO DE PRODUTOS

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
            "Estoque minimo",
            min_value=0.0,
            step=1.0
        )

        salvar = st.form_submit_button(
            "Salvar produto"
        )

    if salvar:
        try:
            cadastrar_produto(
                nome,
                unidade,
                quantidade,
                minimo
            )

            st.success(
                "Produto cadastrado com sucesso!"
            )

        except (ValueError, TypeError) as erro:
            st.error(str(erro))


# TELA 2 - REGISTRO DE CONSUMO

elif pagina == "Registrar consumo":

    st.header("Registrar consumo")

    produtos = listar_produtos()

    if not produtos:

        st.warning(
            "Cadastre um produto antes de registrar o consumo."
        )

    else:

        opcoes = {
            f"{p[1]} ({p[2]}) - {pg} disponiveis": p
            for p in produtos
        }

        with st.form("form_consumo"):

            escolha = st.selectbox(
                "Produto",
                list(opcoes.keys())
            )

            produto = opcoes[escolha]

            st.write(
                f"Estoque disponivel: "
                f"{produtog} {produto[2]}"
            )

            quantidade = st.number_input(
                "Quantidade consumida",
                min_value=0.0,
                step=1.0
            )

            criancas = st.number_input(
                "Criancas atendidas hoje",
                min_value=0,
                step=1
            )

            st.caption(
                "Informe apenas a quantidade total. "
                "Nao registre nomes das criancas."
            )

            salvar = st.form_submit_button(
                "Salvar consumo"
            )

        if salvar:

            try:

                if quantidade <= 0:
                    raise ValueError(
                        "Informe um consumo maior que zero."
                    )

                if quantidade > produtoraise ValueError(
                        "O consumo nao pode superar "
                        "o estoque disponivel."
                    )

                novo_estoque = registrar_consumo(
                    produto[0],
                    quantidade
                )

                registrar_atendimento(criancas)

                st.success(
                    "Consumo registrado com sucesso!"
                )

                st.write(
                    f"Estoque atualizado: "
                    f"{novo_estoque:g} {produto[2]}"
                )

                if novo_estoque <= produtost.warning(
                        "⚠ Estoque baixo. Planeje a reposicao."
                    )

            except (ValueError, TypeError) as erro:
                st.error(str(erro))


# TELA 3 - ESTOQUE E ALERTAS

elif pagina == "Estoque e alertas":

    st.header("Estoque e alertas")

    produtos = listar_produtos()

    if not produtos:
        st.info("Nenhum produto cadastrado.")

    for produto in produtos:

        id_produto, nome, unidade, estoque, minimo = produto

        st.subheader(nome)

        st.write(
            f"Estoque disponivel: {estoque:g} {unidade}"
        )

        media = calcular_consumo_medio(id_produto)

        if media > 0:

            dias = calcular_duracao_estoque(
                estoque,
                media
            )

            st.write(
                f"Consumo medio: {media:.2f} "
                f"{unidade}/dia com consumo registrado"
            )

            st.write(
                f"Duracao estimada: {dias:.1f} dias"
            )

        else:

            st.write(
                "Aguardando historico de consumo "
                "para calcular a previsao."
            )

        if estoque <= minimo:

            st.warning(
                "⚠ ESTOQUE BAIXO - Planejar reposicao."
            )

        else:

            st.success(
                "✓ Estoque acima do minimo."
            )

        st.divider()


# RODAPE

st.caption(
    "Creche em Dia | MVP academico | "
    "Utilizar somente dados ficticios nesta demonstracao."
)
