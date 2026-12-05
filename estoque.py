def calcular_duracao_estoque(estoque, consumo_medio):
    """Calcula por quantos dias o estoque será suficiente."""

    if estoque < 0:
        raise ValueError("O estoque não pode ser negativo.")

    if consumo_medio <= 0:
        raise ValueError("O consumo médio deve ser maior que zero.")

    return estoque / consumo_medio
