"""Testes da regra de justiça: a faixa menor não pode ficar esperando só
porque a faixa maior nunca esvazia."""

import statistics

import pytest

from semaforo.controladores import Adaptativo
from semaforo.cruzamento import MANTER, TROCAR, Observacao, outra_via, simular
from semaforo.experimento import chegadas_saturada
from semaforo.trafego import chegadas_cenario


def obs(tempo_verde, fila_verde, fila_vermelha, espera_vermelha, via_verde="principal"):
    """Observação de um instante: a via verde tem fila e carros chegando
    (não há brecha), a vermelha tem `fila_vermelha` carros esperando."""
    outra = outra_via(via_verde)
    return Observacao(t=1000, via_verde=via_verde, tempo_verde=tempo_verde,
                      fila={via_verde: fila_verde, outra: fila_vermelha},
                      espera_primeiro={via_verde: 0, outra: espera_vermelha},
                      desde_ultima_chegada={via_verde: 0, outra: 0})


def test_justica_abre_a_faixa_menor_que_esperou_demais():
    a = Adaptativo()
    assert a.decidir(obs(tempo_verde=30, fila_verde=20, fila_vermelha=1, espera_vermelha=a.espera_max)) == TROCAR
    assert a.decidir(obs(tempo_verde=30, fila_verde=20, fila_vermelha=1, espera_vermelha=a.espera_max - 1)) == MANTER


def test_justica_respeita_o_verde_garantido_da_faixa_cheia():
    a = Adaptativo()
    # 200 s de espera: pontuação da fechada 1 + 20 = 21 — ainda menor que a da verde (30)
    # e abaixo da regra normal (2×30 + 4 = 64). Só a justiça poderia trocar.
    assert a.decidir(obs(tempo_verde=a.verde_garantido - 1, fila_verde=30, fila_vermelha=1, espera_vermelha=200)) == MANTER
    assert a.decidir(obs(tempo_verde=a.verde_garantido, fila_verde=30, fila_vermelha=1, espera_vermelha=200)) == TROCAR


def test_justica_so_vale_para_a_faixa_menor():
    """Se a faixa fechada já é a maior, quem decide é a regra normal de pressão,
    não a justiça (é isso que evita o 'pingue-pongue' no pico)."""
    a = Adaptativo()
    assert not a.justica_pede_troca(obs(tempo_verde=40, fila_verde=2, fila_vermelha=5, espera_vermelha=200))


def test_sem_justica_a_faixa_menor_espera_o_verde_maximo():
    sem = Adaptativo(justica=False)
    assert sem.decidir(obs(tempo_verde=40, fila_verde=20, fila_vermelha=1, espera_vermelha=200)) == MANTER


def pior_espera(controlador_fab, gerar, campo, sementes=range(1, 6)):
    return max(simular(controlador_fab(), gerar(s)).resultado.resumo()[campo] for s in sementes)


def test_justica_reduz_a_pior_espera_da_lateral_com_principal_saturada():
    com = pior_espera(Adaptativo, chegadas_saturada, "espera_max_lateral")
    sem = pior_espera(lambda: Adaptativo(justica=False), chegadas_saturada, "espera_max_lateral")
    assert com < sem
    assert com <= 120, com


@pytest.mark.parametrize("cenario", ["manha", "tarde", "madrugada"])
def test_justica_quase_nao_custa_nos_horarios_normais(cenario):
    def media(fab):
        return statistics.mean(simular(fab(), chegadas_cenario(cenario, s)).resultado.resumo()["espera_media"]
                               for s in range(1, 6))
    com, sem = media(Adaptativo), media(lambda: Adaptativo(justica=False))
    assert com <= sem * 1.05, (com, sem)
