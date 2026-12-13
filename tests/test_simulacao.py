"""Testes da simulação e da medição da espera."""

from semaforo import config as C
from semaforo.controladores import FixoAtual, FixoWebster, criar
from semaforo.cruzamento import MANTER, Cruzamento, simular
from semaforo.experimento import veredito
from semaforo.trafego import chegadas_cenario, chegadas_dia


class NuncaTroca:
    def decidir(self, obs):
        return MANTER


def vazio(n):
    return [{"principal": 0, "lateral": 0} for _ in range(n)]


def test_mesma_semente_mesmo_trafego():
    assert chegadas_cenario("manha", 42) == chegadas_cenario("manha", 42)
    assert chegadas_cenario("manha", 42) != chegadas_cenario("manha", 43)


def test_volume_segue_o_horario():
    def total(cen, via):
        return sum(c[via] for c in chegadas_cenario(cen, 1))
    assert total("manha", "principal") > 3 * total("manha", "lateral")
    assert total("tarde", "lateral") > total("tarde", "principal")
    assert total("madrugada", "principal") + total("madrugada", "lateral") < 100


def test_dia_tem_86400_segundos_e_picos():
    dia = chegadas_dia(1)
    assert len(dia) == 86400
    manha = sum(c["principal"] for c in dia[7 * 3600:8 * 3600])
    madrugada = sum(c["principal"] for c in dia[3 * 3600:4 * 3600])
    assert manha > 10 * madrugada


def test_carro_que_chega_no_verde_com_via_livre_nao_espera():
    ch = vazio(30)
    ch[10]["principal"] = 1         # principal está verde desde t=0
    cz = Cruzamento(NuncaTroca())
    cz.rodar(ch)
    assert cz.resultado.esperas["principal"] == [0]


def test_carro_no_vermelho_espera_amarelo_vermelho_geral_e_arranque():
    ch = vazio(200)
    ch[0]["lateral"] = 1            # chega no vermelho; principal vazia
    cz = Cruzamento(criar("adaptativo"))
    cz.rodar(ch)
    # o verde mínimo da principal precisa terminar, depois amarelo,
    # vermelho geral e a perda de arranque
    esperado = C.VERDE_MINIMO + C.AMARELO + C.VERMELHO_GERAL + C.PERDA_ARRANQUE
    assert cz.resultado.esperas["lateral"] == [esperado]


def test_fila_sai_no_ritmo_de_saturacao():
    ch = vazio(100)
    ch[0]["principal"] = 10
    cz = Cruzamento(NuncaTroca())
    cz.rodar(ch)
    esperas = cz.resultado.esperas["principal"]
    assert esperas == [C.PERDA_ARRANQUE + i * C.INTERVALO_SAIDA for i in range(10)]


def test_conservacao_de_carros():
    ch = chegadas_cenario("tarde", 3)
    total = sum(c["principal"] + c["lateral"] for c in ch)
    for nome in ("fixo", "webster", "adaptativo"):
        r = simular(criar(nome, 17), ch).resultado
        assert len(r.todas_esperas) == total
        assert r.nao_atendidos == 0


def test_fixo_atual_tem_ciclo_de_40_40():
    cz = Cruzamento(FixoAtual(), registrar=True)
    cz.rodar(vazio(400))
    verdes = "".join(p[0] for p in cz.luzes)
    assert "G" * 40 in verdes and "G" * 41 not in verdes


def test_webster_da_mais_verde_para_a_via_mais_cheia():
    w = FixoWebster(950, 200)
    assert w.verde["principal"] > w.verde["lateral"]
    assert w.verde["lateral"] >= C.VERDE_MINIMO


def test_veredito_honesto():
    assert veredito(10, 20) == "MELHOR"
    assert veredito(30, 20) == "PIOR"
    assert veredito(20.1, 20) == "igual"
