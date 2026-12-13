"""Testes do chat do gestor."""

from datetime import datetime

import pytest

from semaforo.chat import DiaSimulado, GestorBot, extrair_hora
from semaforo.experimento import carregar_ou_executar


@pytest.fixture(scope="module")
def bot():
    return GestorBot(dados=carregar_ou_executar(), dia=DiaSimulado(),
                     agora=lambda: datetime(2026, 11, 24, 7, 30))


@pytest.mark.parametrize("texto,esperado", [
    ("como está às 7h?", (7, 0)), ("e às 17h45", (17, 45)), ("07:30", (7, 30)),
    ("às 3", (3, 0)), ("15 horas", (15, 0)), ("como está o cruzamento?", None), ("às 25h", None),
])
def test_extrair_hora(texto, esperado):
    assert extrair_hora(texto) == esperado


def test_como_esta_o_cruzamento_usa_a_hora_atual(bot):
    r = bot.responder("Como está o cruzamento?")
    assert "07:30" in r and "Sinal:" in r and "Via principal" in r and "fixo 40/40" in r


def test_como_esta_em_hora_pedida(bot):
    r = bot.responder("e às 17h?")
    assert "17:00" in r and "lateral" in r


def test_estado_bate_com_a_simulacao(bot):
    e = bot.dia.estado(7 * 3600)
    assert e["luzes"] in {"GR", "YR", "RR", "RG", "RY"}          # nunca dois verdes
    assert e["fila"]["principal"] >= 0 and e["fila"]["lateral"] >= 0


def test_comparacao_do_dia_traz_numeros_e_webster(bot):
    r = bot.responder("Quanto o novo semáforo reduz a espera?")
    assert "%" in r and "fixo 40/40" in r and "Webster" in r and "Pico da manhã" in r


def test_cenario_especifico(bot):
    assert "Pico da tarde" in bot.responder("e no pico da tarde?")
    assert "Madrugada" in bot.responder("como fica de madrugada?") or "Madrugada" in bot.responder("e de madrugada")


def test_resposta_honesta_sobre_onde_e_pior(bot):
    r = bot.responder("onde ele é pior?")
    assert "perde" in r and "via" in r


def test_justica_e_seguranca(bot):
    assert "75 s" in bot.responder("como funciona a justiça?")
    assert "amarelo" in bot.responder("é seguro?")


def test_pergunta_desconhecida_mostra_ajuda(bot):
    assert "Não entendi" in bot.responder("qual a cor do céu?")


def test_pedestres_no_chat(bot):
    r = bot.responder("e os pedestres?")
    assert "calçada" in r and "60 s" in r
    assert "Calçadas:" in bot.responder("como está às 12h?")
