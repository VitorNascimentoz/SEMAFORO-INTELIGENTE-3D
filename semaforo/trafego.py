"""Tráfego fictício de Vila Nova: perfil de volume ao longo do dia e geração
de chegadas aleatórias reprodutíveis (mesma semente => mesmo tráfego)."""

import math
import random

# Carros por hora que chegam em cada via, hora a hora (00h ... 23h). Fictício.
# Pico da manhã (7h): principal bem mais cheia. Pico da tarde (17h): lateral
# mais cheia. Madrugada (3h): quase vazio.
VOLUME_HORA = {
    "principal": [60, 40, 30, 25, 30, 80, 350, 950, 800, 450, 400, 420,
                  450, 420, 400, 420, 500, 550, 450, 350, 250, 180, 120, 80],
    "lateral":   [30, 20, 15, 12, 15, 40, 120, 200, 180, 180, 200, 220,
                  250, 230, 230, 300, 550, 800, 650, 350, 200, 120, 70, 45],
}

# Pedestres por hora que querem ATRAVESSAR cada via (fictício). Quem atravessa a
# principal só pode ir quando a principal está fechada para os carros, e vice-versa.
PEDESTRES_HORA = {
    "principal": [4, 2, 2, 2, 3, 10, 60, 180, 150, 80, 90, 140,
                  220, 160, 110, 120, 170, 240, 200, 120, 70, 40, 20, 10],
    "lateral":   [2, 1, 1, 1, 2, 6, 40, 120, 100, 60, 70, 110,
                  170, 120, 80, 90, 130, 180, 150, 90, 50, 30, 15, 6],
}

CENARIOS = {
    "manha": {"nome": "Pico da manhã (07h-08h)", "hora": 7},
    "tarde": {"nome": "Pico da tarde (17h-18h)", "hora": 17},
    "madrugada": {"nome": "Madrugada (03h-04h)", "hora": 3},
}


def taxa(via, segundo_do_dia, tabelas=VOLUME_HORA):
    """Carros (ou pedestres) por segundo na via, interpolando entre as horas."""
    h = (segundo_do_dia / 3600.0) % 24
    h0 = int(h)
    h1 = (h0 + 1) % 24
    frac = h - h0
    tabela = tabelas[via]
    return ((1 - frac) * tabela[h0] + frac * tabela[h1]) / 3600.0


def taxa_constante(via, hora):
    return VOLUME_HORA[via][hora] / 3600.0


def _poisson(rng, lam):
    """Sorteio de Poisson (algoritmo de Knuth; lam é pequeno, < 1)."""
    if lam <= 0:
        return 0
    limite = math.exp(-lam)
    k, p = 0, 1.0
    while True:
        p *= rng.random()
        if p <= limite:
            return k
        k += 1


class FonteChegadas:
    """Gera quantos carros chegam em cada via a cada segundo.

    Cada via tem o seu próprio gerador derivado da semente, então o tráfego é
    idêntico para qualquer semáforo que use a mesma semente."""

    def __init__(self, semente, funcao_taxa):
        self.funcao_taxa = funcao_taxa  # (via, t) -> carros/s
        self.rngs = {via: random.Random(f"{semente}-{via}") for via in ("principal", "lateral")}

    def chegadas(self, t):
        return {via: _poisson(rng, self.funcao_taxa(via, t)) for via, rng in self.rngs.items()}


def gerar_chegadas(semente, duracao, funcao_taxa):
    """Lista pré-gerada: chegadas[t] = {via: n_carros}."""
    fonte = FonteChegadas(semente, funcao_taxa)
    return [fonte.chegadas(t) for t in range(duracao)]


def chegadas_cenario(cenario, semente, duracao=3600):
    hora = CENARIOS[cenario]["hora"]
    return gerar_chegadas(semente, duracao, lambda via, t: taxa_constante(via, hora))


def chegadas_dia(semente):
    return gerar_chegadas(semente, 24 * 3600, taxa)


def pedestres_cenario(cenario, semente, duracao=3600):
    """Pedestres chegando à calçada em cada segundo (semente própria, independente dos carros)."""
    hora = CENARIOS[cenario]["hora"]
    return gerar_chegadas(f"ped-{semente}", duracao, lambda via, t: PEDESTRES_HORA[via][hora] / 3600.0)


def pedestres_dia(semente):
    return gerar_chegadas(f"ped-{semente}", 24 * 3600, lambda via, t: taxa(via, t, PEDESTRES_HORA))
