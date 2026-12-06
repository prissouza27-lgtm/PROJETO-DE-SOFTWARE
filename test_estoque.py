import pytest
from estoque import calcular_duracao_estoque


def test_calculo_estoque():
    resultado = calcular_duracao_estoque(15, 3)
    assert resultado == 5


def test_estoque_negativo():
    with pytest.raises(ValueError):
        calcular_duracao_estoque(-5, 3)


def test_consumo_zero():
    with pytest.raises(ValueError):
        calcular_duracao_estoque(15, 0)


def test_consumo_negativo():
    with pytest.raises(ValueError):
        calcular_duracao_estoque(15, -3)


def test_estoque_zero():
    resultado = calcular_duracao_estoque(0, 3)
    assert resultado == 0
