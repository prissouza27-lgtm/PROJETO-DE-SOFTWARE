import sqlite3
from datetime import date
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Creche em Dia", layout="wide")

DB_PATH = Path(__file__).with_name("creche_em_dia.db")
DIAS_ALERTA = 3  # alerta quando o estoque dura menos de 3 dias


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
        conn.execute(
            "CREATE TABLE IF NOT EXISTS consumos ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "produto_id INTEGER NOT NULL, "
            "data TEXT NOT NULL, "
            "quantidade REAL NOT NULL, "
            "criancas INTEGER NOT NULL)"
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


def entrada_estoque(produto_id, quantidade):
    if quantidade <= 0:
        raise ValueError("Informe uma quantidade maior que zero.")
    with conectar() as conn:
        conn.execute(
            "UPDATE produtos SET quantidade = quantidade + ? WHERE id = ?",
            (quantidade, produto_id),
        )
        conn.execute(
            "INSERT INTO movimentacoes (produto_id, tipo, quantidade, data) "
            "VALUES (?, 'Entrada', ?, ?)",
            (produto_id, quantidade, date.today().isoformat()),
        )


def registrar_consumo(produto_id, quantidade, criancas):
    if quantidade <= 0:
        raise ValueError("Informe uma quantidade maior que zero.")
    if criancas <= 0:
        raise ValueError("Informe o número de crianças atendidas.")
    with conectar() as conn:
        linha = conn.execute(
            "SELECT quantidade FROM produtos WHERE id = ?", (produto_id,)
        ).fetchone()
        if linha is None:
            raise ValueError("Produto não encontrado.")
        if quantidade > linha["quantidade"]:
            raise ValueError("Estoque insuficiente para esse consumo.")
        hoje = date.today().isoformat()
        conn.execute(
            "UPDATE produtos SET quantidade = quantidade - ? WHERE id = ?",
            (quantidade, produto_id),
        )
        conn.execute(
            "INSERT INTO movimentacoes (produto_id, tipo, quantidade, data) "
            "VALUES (?, 'Saída', ?, ?)",
            (produto_id, quantidade, hoje),
        )
        conn.execute(
            "INSERT INTO consumos (produto_id, data, quantidade, criancas) "
            "VALUES (?, ?, ?, ?)",
            (produto_id, hoje, quantidade, criancas),
        )


def estatisticas_consumo(produto_id):
    """Retorna (consumo medio por dia, consumo medio por crianca)."""
    with conectar() as conn:
        r = conn.execute(
            "SELECT SUM(quantidade) AS total, SUM(criancas) AS criancas, "
            "COUNT(DISTINCT data) AS dias FROM consumos WHERE produto_id = ?",
            (produto_id,),
        ).fetchone()
    if r["total"] is None or r["dias"] == 0:
        return None, None
    por_dia = r["total"] / r["dias"]
    por_crianca = r["total"] / r["criancas"] if r["criancas"] else None
    return por_dia, por_crianca


def historico_movimentacoes():
    with conectar() as conn:
        return conn.execute(
            "SELECT m.data, p.nome, m.tipo, m.quantidade, p.unidade "
            "FROM movimentacoes m JOIN produtos p ON p.id = m.produto_id "
            "ORDER BY m.id DESC"
        ).fetchall()


def historico_consumos():
    with conectar() as conn:
        return conn.execute(
            "SELECT c.data, p.nome, c.quantidade, p.unidade, c.criancas "
            "FROM consumos c JOIN produtos p ON p.id = c.produto_id "
            "ORDER BY c.id DESC"
        ).fetchall()


def texto_qtd(valor, unidade):
    return str(round(valor, 2)) + " " + unidade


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
    "Controle de estoque, consumo e reposição de alimentos e insumos "
    "da creche comunitária."
)

pagina = st.sidebar.radio(
    "Menu principal",
    [
        "Visão geral",
        "Cadastrar produto",
        "Entrada de estoque",
        "Registrar consumo",
        "Histórico",
    ],
)

produtos = listar_produtos()

if pagina == "Visão geral":
    st.header("Painel de estoque")

    tabela = []
    alertas = []
    for p in produtos:
        por_dia, por_crianca = estatisticas_consumo(p["id"])
        dias = None
        if por_dia:
            dias = p["quantidade"] / por_dia

        motivo = None
        if p["quantidade"] <= p["minimo"]:
            motivo = "estoque no mínimo ou abaixo"
        elif dias is not None and dias <= DIAS_ALERTA:
            motivo = "previsão de acabar em " + str(round(dias, 1)) + " dia(s)"
        if motivo:
            alertas.append(p["nome"] + ": " + motivo + " (restam "
                           + texto_qtd(p["quantidade"], p["unidade"]) + ")")

        tabela.append(
            {
                "Produto": p["nome"],
                "Categoria": p["categoria"],
                "Estoque": texto_qtd(p["quantidade"], p["unidade"]),
                "Mínimo": texto_qtd(p["minimo"], p["unidade"]),
                "Consumo médio por dia": (
                    texto_qtd(por_dia, p["unidade"]) if por_dia else "Sem dados"
                ),
                "Consumo por criança": (
                    texto_qtd(por_crianca, p["unidade"]) if por_crianca else "Sem dados"
                ),
                "Dias de estoque": round(dias, 1) if dias is not None else "Sem dados",
                "Situação": "Repor" if motivo else "OK",
            }
        )

    col1, col2 = st.columns(2)
    col1.metric("Produtos cadastrados", len(produtos))
    col2.metric("Produtos para repor", len(alertas))

    st.subheader("Alertas de reposição")
    if alertas:
        st.warning("Existem produtos que precisam de reposição.")
        for texto in alertas:
            st.error(texto)
    else:
        st.success("Nenhum produto precisa de reposição.")

    st.subheader("Estoque atual e previsão")
    st.table(tabela)

elif pagina == "Cadastrar produto":
    st.header("Cadastrar produto")
    with st.form("form_cadastro"):
        nome = st.text_input("Nome do produto")
        categoria = st.selectbox(
            "Categoria", ["Alimentos", "Higiene", "Limpeza", "Outros"]
        )
        unidade = st.selectbox(
            "Unidade", ["kg", "un", "L", "pacote", "caixa", "g", "mL"]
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

elif pagina == "Entrada de estoque":
    st.header("Entrada de estoque")
    if not produtos:
        st.info("Cadastre um produto antes de registrar entradas.")
    else:
        opcoes = {}
        for p in produtos:
            opcoes[p["nome"] + " (" + texto_qtd(p["quantidade"], p["unidade"]) + ")"] = p["id"]
        with st.form("form_entrada"):
            escolhido = st.selectbox("Produto", list(opcoes.keys()))
            quantidade = st.number_input("Quantidade recebida", min_value=0.01, step=1.0)
            registrar = st.form_submit_button("Registrar entrada")
        if registrar:
            try:
                entrada_estoque(opcoes[escolhido], quantidade)
                st.success("Entrada registrada com sucesso!")
            except ValueError as erro:
                st.error(str(erro))

elif pagina == "Registrar consumo":
    st.header("Registrar consumo e atendimento de crianças")
    if not produtos:
        st.info("Cadastre um produto antes de registrar consumo.")
    else:
        opcoes = {}
        for p in produtos:
            opcoes[p["nome"] + " (" + texto_qtd(p["quantidade"], p["unidade"]) + ")"] = p["id"]
        with st.form("form_consumo"):
            escolhido = st.selectbox("Produto consumido", list(opcoes.keys()))
            quantidade = st.number_input("Quantidade consumida", min_value=0.01, step=1.0)
            criancas = st.number_input("Crianças atendidas", min_value=1, step=1)
            registrar = st.form_submit_button("Registrar consumo")
        if registrar:
            try:
                registrar_consumo(opcoes[escolhido], quantidade, int(criancas))
                st.success("Consumo registrado e estoque atualizado!")
            except ValueError as erro:
                st.error(str(erro))

else:
    st.header("Histórico")
    st.subheader("Consumo e atendimento")
    consumos = []
    for c in historico_consumos():
        consumos.append(
            {
                "Data": c["data"],
                "Produto": c["nome"],
                "Quantidade": c["quantidade"],
                "Unidade": c["unidade"],
                "Crianças atendidas": c["criancas"],
            }
        )
    st.table(consumos)

    st.subheader("Movimentações de estoque")
    movs = []
    for h in historico_movimentacoes():
        movs.append(
            {
                "Data": h["data"],
                "Produto": h["nome"],
                "Tipo": h["tipo"],
                "Quantidade": h["quantidade"],
                "Unidade": h["unidade"],
            }
        )
    st.table(movs)