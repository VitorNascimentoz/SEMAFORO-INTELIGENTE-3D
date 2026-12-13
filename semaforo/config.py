"""Parâmetros físicos do cruzamento e regras de segurança.

Todos os tempos estão em segundos. A simulação avança de 1 em 1 segundo.
"""

VIAS = ("principal", "lateral")

# --- Custo de trocar o sinal -------------------------------------------------
AMARELO = 3            # duração do amarelo
VERMELHO_GERAL = 2     # todos em vermelho entre um amarelo e o próximo verde
PERDA_ARRANQUE = 2     # o 1º carro da fila só sai 2 s depois do verde acender
INTERVALO_SAIDA = 2    # depois disso, sai 1 carro a cada 2 s (1800 carros/h de verde)

# --- Regras de segurança (impostas pelo cruzamento, não pelo controlador) ---
VERDE_MINIMO = 10      # nenhum verde dura menos que isto
VERDE_MAXIMO = 60      # se a outra via tem carro esperando, o verde acaba aqui
TRAVESSIA = 12         # tempo para o pedestre atravessar: 10 m a 0,8 m/s (idosos, crianças)

# --- Semáforo atual da cidade -------------------------------------------------
FIXO_ATUAL_VERDE = 40  # 40 s para cada via, o dia inteiro
