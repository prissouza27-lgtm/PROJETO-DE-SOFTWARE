import sqlite3
from datetime import date
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Creche em Dia", layout="wide")

DB_PATH = Path(__file__).with_name("creche_em_dia.db")


def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def criar_tabelas():
    with conectar() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS produtos ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "nome TEXT NOT NULL UNIQUE, "
            "categoria TEXT NOT NULL, "
            "unidade TEXT NOT NULL, "
            "quantidade REAL NOT NULL DEFAULT 0, "
            "minimo REAL NOT NULL DEFAULT 0)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS movimentacoes ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "produto_id INTEGER NOT NULL, "
            "tipo TEXT NOT NULL, "
            "quantidade REAL NOT NULL, "
            "data TEXT NOT NULL)"
        )


def listar_produtos():
    with conectar() as conn:
        return conn.execute(
            "SELECT id, nome, categoria, unidade, quantidade, minimo "
            "FROM produtos ORDER BY nome"
        ).fetchall()


def cadastrar_produto(nome, categoria, unidade, quantidade, minimo):
    nome = nome.strip()
    if not nome:
        raise ValueError("Informe o nome do produto.")
    with conectar() as conn:
        conn.execute(
            "INSERT INTO produtos (nome, categoria, unidade, quantidade, minimo) "
            "VALUES (?, ?, ?, ?, ?)",
            (nome, categoria, unidade, quantidade, minimo),
        )


def registrar_movimentacao(produto_id, tipo, quantidade):
    if quantidade <= 0:
        raise ValueError("Informe uma quantidade maior que zero.")
    with conectar() as conn:
        linha = conn.execute(
            "SELECT quantidade FROM produtos WHERE id = ?", (produto_id,)
        ).fetchone()
        if linha is None:
            raise ValueError("Produto não encontrado.")
        atual = linha["quantidade"]
        if tipo == "Entrada":
            novo = atual + quantidade
        else:
            if quantidade > atual:
                raise ValueError("Estoque insuficiente para essa saída.")
            novo = atual - quantidade
        conn.execute(
            "UPDATE produtos SET quantidade = ? WHERE id = ?", (novo, produto_id)
        )
        conn.execute(
            "INSERT INTO movimentacoes (produto_id, tipo, quantidade, data) "
            "VALUES (?, ?, ?, ?)",
            (produto_id, tipo, quantidade, date.today().isoformat()),
        )


def listar_historico():
    with conectar() as conn:
        return conn.execute(
            "SELECT m.data, p.nome, m.tipo, m.quantidade, p.unidade "
            "FROM movimentacoes m JOIN produtos p ON p.id = m.produto_id "
            "ORDER BY m.id DESC"
        ).fetchall()


def texto_qtd(valor, unidade):
    return str(valor) + " " + unidade


criar_tabelas()

# Acessibilidade: modo de alto contraste
st.sidebar.header("Acessibilidade")
alto_contraste = st.sidebar.checkbox("Ativar alto contraste")

if alto_contraste:
    css = (
        "<style>"
        ".stApp {background-color: #000000;}"
        ".stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label, "
        ".stApp span {color: #FFFFFF !important;}"
        "[data-testid='stSidebar'] {background-color: #1a1a1a;}"
        "div.stButton button, div.stFormSubmitButton button "
        "{border: 2px solid #FFFF00;}"
        "</style>"
    )
    st.markdown(css, unsafe_allow_html=True)

st.title("Creche em Dia")
st.write(
    "Controle de estoque e reposição de alimentos e insumos "
    "da creche comunitária."
)

pagina = st.sidebar.radio(
    "Menu principal",
    ["Visão geral", "Cadastrar produto", "Registrar movimentação", "Histórico"],
)

produtos = listar_produtos()

if pagina == "Visão geral":
    st.header("Painel de estoque")
    alertas = [p for p in produtos if p["quantidade"] <= p["minimo"]]

    col1, col2 = st.columns(2)
    col1.metric("Produtos cadastrados", len(produtos))
    col2.metric("Produtos para repor", len(alertas))

    st.subheader("Alertas de reposição")
    if alertas:
        st.warning("Existem produtos que precisam de reposição.")
        for p in alertas:
            st.error(
                p["nome"]
                + ": estoque atual "
                + texto_qtd(p["quantidade"], p["unidade"])
                + " | mínimo "
                + texto_qtd(p["minimo"], p["unidade"])
            )
    else:
        st.success("Nenhum produto precisa de reposição.")

    st.subheader("Estoque atual")
    tabela = []
    for p in produtos:
        situacao = "Repor" if p["quantidade"] <= p["minimo"] else "OK"
        tabela.append(
            {
                "Produto": p["nome"],
                "Categoria": p["categoria"],
                "Unidade": p["unidade"],
                "Quantidade": p["quantidade"],
                "Estoque mínimo": p["minimo"],
                "Situação": situacao,
            }
        )
    st.dataframe(tabela, use_container_width=True, hide_index=True)

elif pagina == "Cadastrar produto":
    st.header("Cadastrar produto")
    with st.form("form_cadastro"):
        nome = st.text_input("Nome do produto")
        categoria = st.selectbox(
            "Categoria", ["Alimentos", "Higiene", "Limpeza", "Outros"]
        )
        unidade = st.selectbox(
            "Unidade", ["un", "kg", "g", "L", "mL", "pacote", "caixa"]
        )
        quantidade = st.number_input("Quantidade inicial", min_value=0.0, step=1.0)
        minimo = st.number_input("Estoque mínimo", min_value=0.0, step=1.0)
        salvar = st.form_submit_button("Salvar produto")

    if salvar:
        try:
            cadastrar_produto(nome, categoria, unidade, quantidade, minimo)
            st.success("Produto cadastrado com sucesso!")
        except sqlite3.IntegrityError:
            st.error("Este produto já está cadastrado.")
        except ValueError as erro:
            st.error(str(erro))

elif pagina == "Registrar movimentação":
    st.header("Movimentação de estoque")
    if not produtos:
        st.info("Cadastre um produto antes de registrar movimentações.")
    else:
        opcoes = {}
        for p in produtos:
            rotulo = p["nome"] + " (" + texto_qtd(p["quantidade"], p["unidade"]) + ")"
            opcoes[rotulo] = p["id"]

        with st.form("form_movimentacao"):
            escolhido = st.selectbox("Produto", list(opcoes.keys()))
            tipo = st.radio("Tipo de movimentação", ["Entrada", "Saída"])
            quantidade = st.number_input("Quantidade", min_value=0.01, step=1.0)
            registrar = st.form_submit_button("Registrar movimentação")

        if registrar:
            try:
                registrar_movimentacao(opcoes[escolhido], tipo, quantidade)
                st.success("Movimentação registrada com sucesso!")
            except ValueError as erro:
                st.error(str(erro))

else:
    st.header("Histórico de movimentações")
    tabela = []
    for h in listar_historico():
        tabela.append(
            {
                "Data": h["data"],
                "Produto": h["nome"],
                "Tipo": h["tipo"],
                "Quantidade": h["quantidade"],
                "Unidade": h["unidade"],
            }
        )
    st.dataframe(tabela, use_container_width=True, hide_index=True)
