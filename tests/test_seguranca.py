"""Testes de segurança: valem para QUALQUER controlador, inclusive um com
defeito, porque as regras são impostas pelo cruzamento."""

import random

import pytest

from semaforo import config as C
from semaforo.controladores import criar
from semaforo.cruzamento import MANTER, TROCAR, Cruzamento
from semaforo.trafego import CENARIOS, chegadas_cenario


class SempreTroca:
    """Controlador 'defeituoso' que pede troca o tempo todo."""
    def decidir(self, obs):
        return TROCAR


class NuncaTroca:
    """Controlador 'defeituoso' que nunca quer trocar."""
    def decidir(self, obs):
        return MANTER


class Aleatorio:
    def __init__(self, semente):
        self.rng = random.Random(semente)

    def decidir(self, obs):
        return self.rng.choice([MANTER, TROCAR])


def rodar(controlador, cenario="manha", semente=1, duracao=3600):
    cz = Cruzamento(controlador, registrar=True)
    cz.rodar(chegadas_cenario(cenario, semente, duracao))
    return cz


def intervalos_verde(luzes, idx):
    """Lista de durações de cada verde da via idx (0=principal, 1=lateral).
    O último verde é descartado se a simulação terminou no meio dele."""
    duracoes, atual = [], 0
    for par in luzes:
        if par[idx] == "G":
            atual += 1
        elif atual:
            duracoes.append(atual)
            atual = 0
    return duracoes


TODOS = [("fixo", None), ("webster", None), ("adaptativo", None),
         ("sempre", SempreTroca), ("nunca", NuncaTroca), ("aleatorio", None)]


def fazer(nome, cenario, semente):
    if nome == "sempre":
        return SempreTroca()
    if nome == "nunca":
        return NuncaTroca()
    if nome == "aleatorio":
        return Aleatorio(semente)
    return criar(nome, CENARIOS[cenario]["hora"])


@pytest.mark.parametrize("cenario", list(CENARIOS))
@pytest.mark.parametrize("nome", [n for n, _ in TODOS])
@pytest.mark.parametrize("semente", [1, 2, 3])
def test_nunca_dois_sentidos_liberados(nome, cenario, semente):
    cz = rodar(fazer(nome, cenario, semente), cenario, semente)
    for t, par in enumerate(cz.luzes):
        # se uma via está verde ou amarela, a outra está obrigatoriamente vermelha
        assert par in {"GR", "YR", "RR", "RG", "RY"}, f"conflito em t={t}: {par}"


@pytest.mark.parametrize("cenario", list(CENARIOS))
@pytest.mark.parametrize("nome", [n for n, _ in TODOS])
def test_verde_tem_minimo(nome, cenario):
    cz = rodar(fazer(nome, cenario, 1), cenario, 1)
    for idx in (0, 1):
        for d in intervalos_verde(cz.luzes, idx):
            assert d >= C.VERDE_MINIMO


def test_controlador_que_sempre_troca_recebe_exatamente_o_minimo():
    cz = rodar(SempreTroca(), "tarde")
    for idx in (0, 1):
        assert set(intervalos_verde(cz.luzes, idx)) == {C.VERDE_MINIMO}


def test_troca_passa_por_amarelo_e_vermelho_geral():
    cz = rodar(criar("adaptativo"), "tarde")
    L = cz.luzes
    for t in range(1, len(L)):
        antes, agora = L[t - 1], L[t]
        if antes == agora:
            continue
        # transições permitidas
        assert (antes, agora) in {("GR", "YR"), ("YR", "RR"), ("RR", "RG"),
                                  ("RG", "RY"), ("RY", "RR"), ("RR", "GR")}
    # duração do amarelo e do vermelho geral
    s = "".join("Y" if "Y" in p else ("A" if p == "RR" else "-") for p in L)
    for bloco in s.replace("-", " ").split():
        if bloco[0] == "Y":
            assert len(bloco.split("A")[0]) == C.AMARELO


@pytest.mark.parametrize("cenario", list(CENARIOS))
def test_controlador_que_nunca_troca_e_forcado_pelo_verde_maximo(cenario):
    """Verde além do máximo só é permitido se não há ninguém esperando do
    outro lado (ex.: madrugada vazia)."""
    cz = rodar(NuncaTroca(), cenario)
    for idx in (0, 1):
        tempo_verde = 0
        for t, par in enumerate(cz.luzes):
            tempo_verde = tempo_verde + 1 if par[idx] == "G" else 0
            if tempo_verde > C.VERDE_MAXIMO:
                fila_outra = cz.historico_filas[t - 1][1 - idx]
                assert fila_outra == 0, (cenario, t)
    assert cz.resultado.nao_atendidos == 0
    assert len(cz.resultado.esperas["lateral"]) > 0


@pytest.mark.parametrize("cenario", list(CENARIOS))
@pytest.mark.parametrize("semente", [1, 2, 3, 4, 5])
def test_nenhuma_via_espera_para_sempre(cenario, semente):
    """Todo carro é atendido e a maior espera do semáforo novo é limitada."""
    cz = rodar(criar("adaptativo"), cenario, semente)
    r = cz.resultado.resumo()
    assert r["nao_atendidos"] == 0
    assert r["espera_max"] <= 180, r


def test_vermelho_nunca_dura_mais_que_o_verde_maximo_da_outra_via_com_fila():
    """Com fila esperando, o vermelho de uma via dura no máximo
    VERDE_MAXIMO + AMARELO + 2*VERMELHO_GERAL."""
    limite = C.VERDE_MAXIMO + C.AMARELO + 2 * C.VERMELHO_GERAL
    for nome in ("adaptativo", "nunca", "aleatorio"):
        cz = rodar(fazer(nome, "manha", 7), "manha", 7)
        for idx in (0, 1):
            vermelho = 0
            for t, par in enumerate(cz.luzes):
                fila = cz.historico_filas[t][idx]
                if par[idx] == "R" and fila > 0:
                    vermelho += 1
                    assert vermelho <= limite, (nome, idx, t)
                elif par[idx] != "R":
                    vermelho = 0
