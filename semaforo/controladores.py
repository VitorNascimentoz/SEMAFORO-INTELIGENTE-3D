"""Controladores: decidem MANTER ou TROCAR a cada segundo de verde.

* FixoAtual       - o semáforo de hoje: 40 s / 40 s, o dia inteiro.
* FixoWebster     - semáforo fixo bem regulado para o horário (método de
                    Webster). É uma comparação mais dura e honesta: mostra
                    quanto do ganho vem só de "ajustar o tempo" e quanto vem
                    de observar as filas.
* Adaptativo      - o semáforo novo: olha as filas e decide sozinho,
                    com regra de justiça para a faixa menor.
* (Adaptativo(justica=False) = mesma regra sem justiça, só para comparação.)
"""

from . import config as C
from .cruzamento import MANTER, TROCAR, outra_via


class FixoAtual:
    nome = "Fixo 40/40 (atual)"

    def __init__(self, verde_principal=C.FIXO_ATUAL_VERDE, verde_lateral=C.FIXO_ATUAL_VERDE):
        self.verde = {"principal": verde_principal, "lateral": verde_lateral}

    def decidir(self, obs):
        return TROCAR if obs.tempo_verde >= self.verde[obs.via_verde] else MANTER


class FixoWebster(FixoAtual):
    """Plano fixo calculado pelo método de Webster para volumes conhecidos.

    ciclo = (1,5 L + 5) / (1 - Y), com L = tempo perdido por ciclo e
    Y = soma de (volume / capacidade). O verde é dividido na proporção da
    demanda de cada via."""

    nome = "Fixo Webster (bem regulado)"

    def __init__(self, volume_principal_h, volume_lateral_h):
        sat = 3600 / C.INTERVALO_SAIDA                     # carros/h de verde
        y = {"principal": volume_principal_h / sat, "lateral": volume_lateral_h / sat}
        perdido = 2 * (C.AMARELO + C.VERMELHO_GERAL + C.PERDA_ARRANQUE)
        Y = min(sum(y.values()), 0.9)
        ciclo = (1.5 * perdido + 5) / (1 - Y)
        ciclo = max(2 * C.VERDE_MINIMO + perdido, min(ciclo, 150))
        verde_total = ciclo - perdido
        soma = sum(y.values()) or 1
        verdes = {}
        for via in y:
            g = verde_total * y[via] / soma + C.PERDA_ARRANQUE
            verdes[via] = int(round(min(max(g, C.VERDE_MINIMO), C.VERDE_MAXIMO)))
        super().__init__(verdes["principal"], verdes["lateral"])
        self.ciclo = ciclo


class Adaptativo:
    """Regra de "pressão" com detecção de brecha e justiça.

    A cada segundo de verde compara as duas vias:
      pressão(via) = carros na fila + espera do 1º carro / ESCALA_ESPERA
    e troca quando:
      0. JUSTIÇA: a via fechada é a MENOR (pressão <= a da verde), o 1º carro
         dela já espera ESPERA_MAX s e a via cheia já teve VERDE_GARANTIDO s
         de verde. Sem isso, uma lateral com 1-2 carros só abriria no verde
         máximo (medido: até 150 s de espera com a principal saturada).
         O verde garantido evita o "pingue-pongue" no pico, quando as duas
         vias passam do limite ao mesmo tempo (medido: piorava tudo).
         75 s / 30 s foi o melhor equilíbrio medido (ver docs/decisoes.md);
      1. a via verde esvaziou e não chega ninguém há BRECHA s (gap-out),
         e há alguém esperando do outro lado; ou
      2. a pressão do vermelho supera a do verde com folga (histerese),
         evitando trocar à toa, já que cada troca custa ~7 s perdidos.
    O mínimo/máximo de verde é garantido pelo cruzamento, não por aqui."""

    nome = "Adaptativo (novo)"

    def __init__(self, brecha=3, escala_espera=10.0, fator=2.0, folga=4,
                 justica=True, espera_max=75, verde_garantido=30,
                 pedestres=True, limite_pedestres=10, espera_max_pedestre=60):
        self.brecha = brecha
        self.escala_espera = escala_espera
        self.fator = fator
        self.folga = folga
        self.justica = justica
        self.espera_max = espera_max
        self.verde_garantido = verde_garantido
        self.trocas_por_justica = 0
        # Regra SECUNDÁRIA da calçada: os carros continuam mandando, mas se juntar
        # gente demais para atravessar a via verde (ou alguém esperar demais),
        # o semáforo fecha essa via — sempre depois do verde garantido dos carros.
        self.pedestres = pedestres
        self.limite_pedestres = limite_pedestres
        self.espera_max_pedestre = espera_max_pedestre
        self.trocas_por_pedestres = 0
        if not justica:
            self.nome = "Adaptativo sem justiça"

    def pressao(self, obs, via):
        return obs.fila[via] + obs.espera_primeiro[via] / self.escala_espera

    def decidir(self, obs):
        verde, vermelha = obs.via_verde, outra_via(obs.via_verde)
        if self.pedestres and self.calcada_pede_troca(obs):
            self.trocas_por_pedestres += 1
            return TROCAR
        if obs.fila[vermelha] == 0:
            return MANTER
        if self.justica and self.justica_pede_troca(obs):
            self.trocas_por_justica += 1
            return TROCAR
        if obs.fila[verde] == 0 and obs.desde_ultima_chegada[verde] >= self.brecha:
            return TROCAR
        if self.pressao(obs, vermelha) > self.fator * self.pressao(obs, verde) + self.folga:
            return TROCAR
        return MANTER

    def calcada_pede_troca(self, obs):
        """Scan da calçada: muita gente (ou alguém há muito tempo) esperando para
        atravessar a via que está verde para os carros."""
        verde = obs.via_verde
        n = obs.pedestres.get(verde, 0)
        muita_gente = n >= self.limite_pedestres
        alguem_esperando_demais = n > 0 and obs.espera_pedestre.get(verde, 0) >= self.espera_max_pedestre
        return (muita_gente or alguem_esperando_demais) and obs.tempo_verde >= self.verde_garantido

    def justica_pede_troca(self, obs):
        verde, vermelha = obs.via_verde, outra_via(obs.via_verde)
        return (obs.espera_primeiro[vermelha] >= self.espera_max
                and self.pressao(obs, vermelha) <= self.pressao(obs, verde)
                and obs.tempo_verde >= self.verde_garantido)


class WebsterPorHorario:
    """Fixo com um plano Webster diferente para cada hora do dia (como as
    prefeituras fazem com 'planos por horário'). Usado na simulação do dia."""

    nome = "Fixo Webster por horário"

    def __init__(self):
        from .trafego import VOLUME_HORA
        self.planos = [FixoWebster(VOLUME_HORA["principal"][h], VOLUME_HORA["lateral"][h])
                       for h in range(24)]

    def decidir(self, obs):
        return self.planos[(obs.t // 3600) % 24].decidir(obs)


def criar(nome, hora=None):
    """Fábrica usada pelo experimento, pela animação e pelo chat."""
    from .trafego import VOLUME_HORA
    if nome == "fixo":
        return FixoAtual()
    if nome == "webster":
        if hora is None:
            return WebsterPorHorario()
        return FixoWebster(VOLUME_HORA["principal"][hora], VOLUME_HORA["lateral"][hora])
    if nome == "adaptativo":
        return Adaptativo()
    if nome == "sem_justica":
        return Adaptativo(justica=False)
    raise ValueError(nome)


NOMES = {"fixo": FixoAtual.nome, "webster": FixoWebster.nome, "adaptativo": Adaptativo.nome,
         "sem_justica": "Adaptativo sem justiça"}
