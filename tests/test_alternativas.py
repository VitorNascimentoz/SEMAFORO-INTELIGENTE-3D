"""Os caminhos descartados continuam piores que o escolhido (evidência do docs/decisoes.md)."""

import statistics

from semaforo.alternativas import JusticaQualquerFaixa, MaisCheia
from semaforo.controladores import Adaptativo, FixoAtual
from semaforo.cruzamento import simular
from semaforo.trafego import chegadas_cenario


def media(fab, cenario="tarde", sementes=(1, 2, 3)):
    return statistics.mean(simular(fab(), chegadas_cenario(cenario, s)).resultado.resumo()["espera_media"]
                           for s in sementes)


def test_abrir_sempre_a_mais_cheia_fica_pior_que_o_fixo_no_pico_da_tarde():
    """Trocar sem folga desperdiça ~7 s a cada troca e congestiona o cruzamento."""
    assert media(MaisCheia) > media(FixoAtual) > media(Adaptativo)


def test_justica_para_qualquer_faixa_causa_pingue_pongue_no_pico():
    v1 = media(lambda: JusticaQualquerFaixa(espera_max=45, verde_garantido=0))
    assert v1 > 5 * media(Adaptativo)
