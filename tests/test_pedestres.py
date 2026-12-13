"""Testes dos pedestres e da regra secundária da calçada.

Os carros continuam sendo a regra principal; a calçada só fecha a via verde
quando junta gente demais (ou alguém espera demais) para atravessá-la."""

import statistics

import pytest

from semaforo import config as C
from semaforo.controladores import Adaptativo, FixoAtual
from semaforo.cruzamento import MANTER, TROCAR, Cruzamento, Observacao, outra_via, simular
from semaforo.trafego import CENARIOS, chegadas_cenario, pedestres_cenario


def obs(tempo_verde, pedestres_verde, espera_pedestre=0, via_verde="principal", fila_vermelha=0):
    """Instante em que a via verde tem fila de carros chegando e a calçada dela tem gente."""
    outra = outra_via(via_verde)
    return Observacao(t=1000, via_verde=via_verde, tempo_verde=tempo_verde,
                      fila={via_verde: 5, outra: fila_vermelha}, espera_primeiro={via_verde: 0, outra: 0},
                      desde_ultima_chegada={via_verde: 0, outra: 0},
                      pedestres={via_verde: pedestres_verde, outra: 0},
                      espera_pedestre={via_verde: espera_pedestre, outra: 0})


def rodar(controlador, cenario, semente=1):
    cz = Cruzamento(controlador, registrar=True)
    cz.rodar(chegadas_cenario(cenario, semente), lista_pedestres=pedestres_cenario(cenario, semente))
    return cz


# ------------------------------------------------------------- a regra
def test_calcada_cheia_fecha_a_via_mesmo_sem_carro_do_outro_lado():
    a = Adaptativo()
    assert a.decidir(obs(tempo_verde=40, pedestres_verde=a.limite_pedestres)) == TROCAR
    assert a.decidir(obs(tempo_verde=40, pedestres_verde=a.limite_pedestres - 1)) == MANTER


def test_pedestre_esperando_demais_fecha_a_via():
    a = Adaptativo()
    assert a.decidir(obs(tempo_verde=40, pedestres_verde=1, espera_pedestre=a.espera_max_pedestre)) == TROCAR
    assert a.decidir(obs(tempo_verde=40, pedestres_verde=1, espera_pedestre=a.espera_max_pedestre - 1)) == MANTER


def test_carros_mandam_calcada_respeita_o_verde_garantido():
    a = Adaptativo()
    assert a.decidir(obs(tempo_verde=a.verde_garantido - 1, pedestres_verde=50, espera_pedestre=500)) == MANTER


def test_sem_a_regra_da_calcada_os_pedestres_sao_ignorados():
    assert Adaptativo(pedestres=False).decidir(obs(tempo_verde=40, pedestres_verde=50, espera_pedestre=500)) == MANTER


# ------------------------------------------------------ na simulação
@pytest.mark.parametrize("cenario", list(CENARIOS))
def test_pedestre_so_atravessa_com_a_via_dele_fechada_e_a_outra_verde(cenario):
    cz = rodar(Adaptativo(), cenario)
    for t in range(1, len(cz.luzes)):
        for idx in (0, 1):
            if cz.historico_pedestres[t][idx] < cz.historico_pedestres[t - 1][idx]:     # alguém atravessou
                assert cz.luzes[t][idx] == "R" and cz.luzes[t][1 - idx] == "G", (cenario, t, cz.luzes[t])


@pytest.mark.parametrize("cenario", list(CENARIOS))
def test_pedestres_nao_mudam_a_seguranca(cenario):
    cz = rodar(Adaptativo(), cenario)
    assert all(par in {"GR", "YR", "RR", "RG", "RY"} for par in cz.luzes)


@pytest.mark.parametrize("cenario", list(CENARIOS))
@pytest.mark.parametrize("semente", [1, 2, 3])
def test_nenhum_pedestre_espera_para_sempre(cenario, semente):
    r = rodar(Adaptativo(), cenario, semente).resultado.resumo()
    assert r["pedestres_nao_atendidos"] == 0
    # 60 s da regra da calçada + uma travessia em curso + amarelo e vermelho geral + folga
    assert r["espera_max_pedestre"] <= 60 + C.TRAVESSIA + C.AMARELO + C.VERMELHO_GERAL + 10, r["espera_max_pedestre"]


def test_sem_a_regra_um_pedestre_fica_esquecido():
    """Sem carro do outro lado o verde não acaba; quem quer atravessar espera muito."""
    piores = [rodar(Adaptativo(pedestres=False), "madrugada", s).resultado.resumo()["espera_max_pedestre"] for s in (1, 2, 3)]
    assert max(piores) > 200


@pytest.mark.parametrize("cenario", ["manha", "tarde", "madrugada"])
def test_regra_da_calcada_quase_nao_custa_para_os_carros(cenario):
    def media(fab):
        return statistics.mean(simular(fab(), chegadas_cenario(cenario, s), pedestres=pedestres_cenario(cenario, s))
                               .resultado.resumo()["espera_media"] for s in (1, 2, 3))
    assert media(Adaptativo) <= media(lambda: Adaptativo(pedestres=False)) * 1.05


def test_fixo_atende_pedestres_a_cada_ciclo():
    r = rodar(FixoAtual(), "manha").resultado.resumo()
    assert r["pedestres"] > 0 and r["espera_max_pedestre"] <= 80


# ------------------------------------------------------ tempo de travessia
def inicios_de_travessia(cz, idx):
    """Instantes em que alguém começou a atravessar a via idx (a calçada esvaziou)."""
    return [t for t in range(1, len(cz.luzes)) if cz.historico_pedestres[t][idx] < cz.historico_pedestres[t - 1][idx]
            or (cz.historico_pedestres[t][idx] == 0 and cz.historico_pedestres[t - 1][idx] > 0)]


@pytest.mark.parametrize("cenario", list(CENARIOS))
@pytest.mark.parametrize("fab", [Adaptativo, FixoAtual], ids=["novo", "fixo"])
def test_ninguem_e_pego_no_meio_da_faixa(cenario, fab):
    """Durante os TRAVESSIA s depois de alguém começar a atravessar, a via atravessada
    continua no vermelho (o verde paralelo não termina antes)."""
    cz = rodar(fab(), cenario)
    for idx in (0, 1):
        for t in inicios_de_travessia(cz, idx):
            for u in range(t, min(t + C.TRAVESSIA, len(cz.luzes))):
                assert cz.luzes[u][idx] == "R", (cenario, idx, t, u, cz.luzes[u])


@pytest.mark.parametrize("cenario", list(CENARIOS))
def test_verde_maximo_so_estica_pelo_tempo_de_uma_travessia(cenario):
    """Passado o verde máximo, quando há carro esperando do outro lado a troca vem em
    no máximo TRAVESSIA s (o tempo de quem já está na faixa terminar)."""
    cz = rodar(Adaptativo(), cenario)
    for idx in (0, 1):
        verde = excesso = 0
        for t, par in enumerate(cz.luzes):
            verde = verde + 1 if par[idx] == "G" else 0
            if verde > C.VERDE_MAXIMO and cz.historico_filas[t - 1][1 - idx] > 0:
                excesso += 1
                assert excesso <= C.TRAVESSIA + 1, (cenario, idx, t, excesso)
            else:
                excesso = 0
