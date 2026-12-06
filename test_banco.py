import sqlite3

import pytest

import banco


@pytest.fixture
def banco_temporario(tmp_path, monkeypatch):
    caminho = tmp_path / "teste_creche.db"
    monkeypatch.setattr(banco, "NOME_BANCO", str(caminho))
    banco.criar_tabelas()
    return caminho


def test_criar_tabela_produto(banco_temporario):
    with sqlite3.connect(banco_temporario) as conexao:
        cursor = conexao.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name = 'produto'"
        )
        resultado = cursor.fetchone()

    assert resultado is not None


def test_cadastrar_produto(banco_temporario):
    id_produto = banco.cadastrar_produto(
        "Arroz", "kg", 15, 5
    )

    with sqlite3.connect(banco_temporario) as conexao:
        cursor = conexao.execute(
            """
            SELECT nome, unidade_medida,
                   quantidade_estoque, estoque_minimo
            FROM produto
            WHERE id_produto = ?
            """,
            (id_produto,)
        )
        produto = cursor.fetchone()

    assert produto == ("Arroz", "kg", 15.0, 5.0)


def test_rejeitar_estoque_negativo(banco_temporario):
    with pytest.raises(ValueError):
        banco.cadastrar_produto("Arroz", "kg", -5, 2)


def test_rejeitar_nome_vazio(banco_temporario):
    with pytest.raises(ValueError):
        banco.cadastrar_produto("", "kg", 10, 2)


def test_rejeitar_unidade_invalida(banco_temporario):
    with pytest.raises(ValueError):
        banco.cadastrar_produto("Arroz", "caixa", 10, 2)
