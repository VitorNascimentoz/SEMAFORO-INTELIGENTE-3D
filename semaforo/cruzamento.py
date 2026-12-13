"""Simulação do cruzamento, segundo a segundo.

Separação importante de responsabilidades:
  * o CONTROLADOR só sugere "manter" ou "trocar";
  * o CRUZAMENTO é quem acende as luzes e impõe as regras de segurança:
      - troca sempre passa por amarelo e vermelho geral (nunca 2 verdes);
      - pedido de troca antes do VERDE_MINIMO é ignorado;
      - ao atingir VERDE_MAXIMO com carro esperando na outra via, a troca é
        forçada (nenhuma via espera para sempre).
Pedestres: quem quer atravessar uma via espera na calçada e só atravessa
quando ESSA via está fechada e a outra está verde (nunca no vermelho geral).
Travessia leva TRAVESSIA s; enquanto alguém está na faixa, o verde paralelo
não termina (ninguém é pego no meio da rua). Quando a troca já foi pedida,
vale o "não inicie a travessia", e ninguém começa a atravessar
se não couber antes do VERDE_MAXIMO.

Assim, mesmo um controlador com defeito não consegue violar a segurança.
"""

from collections import deque
from dataclasses import dataclass, field

from . import config as C

VERDE, AMARELO, VERMELHO_GERAL = "VERDE", "AMARELO", "VERMELHO_GERAL"
MANTER, TROCAR = "MANTER", "TROCAR"


def outra_via(via):
    return "lateral" if via == "principal" else "principal"


@dataclass(frozen=True)
class Observacao:
    """O que o controlador enxerga (equivale a laços detectores no asfalto)."""
    t: int
    via_verde: str
    tempo_verde: int                 # segundos de verde já dados
    fila: dict                       # carros parados em cada via
    espera_primeiro: dict            # há quanto tempo o 1º da fila espera
    desde_ultima_chegada: dict       # segundos desde o último carro chegar
    # calçadas: pedestres esperando para ATRAVESSAR cada via (scan da calçada)
    pedestres: dict = field(default_factory=lambda: {v: 0 for v in C.VIAS})
    espera_pedestre: dict = field(default_factory=lambda: {v: 0 for v in C.VIAS})


@dataclass
class Resultado:
    esperas: dict = field(default_factory=lambda: {v: [] for v in C.VIAS})
    fila_max: dict = field(default_factory=lambda: {v: 0 for v in C.VIAS})
    por_carro: list = field(default_factory=list)   # (instante de chegada, espera)
    trocas: int = 0
    nao_atendidos: int = 0
    esperas_pedestres: dict = field(default_factory=lambda: {v: [] for v in C.VIAS})
    pedestres_max: dict = field(default_factory=lambda: {v: 0 for v in C.VIAS})
    pedestres_nao_atendidos: int = 0

    @property
    def todas_esperas(self):
        return self.esperas["principal"] + self.esperas["lateral"]

    def resumo(self):
        todas = sorted(self.todas_esperas)
        n = len(todas)
        ped = self.esperas_pedestres["principal"] + self.esperas_pedestres["lateral"]

        def media(xs):
            return sum(xs) / len(xs) if xs else 0.0

        return {
            "carros": n,
            "espera_media": media(todas),
            "espera_media_principal": media(self.esperas["principal"]),
            "espera_media_lateral": media(self.esperas["lateral"]),
            "espera_p95": todas[int(0.95 * (n - 1))] if n else 0,
            "espera_max": todas[-1] if n else 0,
            "espera_max_principal": max(self.esperas["principal"], default=0),
            "espera_max_lateral": max(self.esperas["lateral"], default=0),
            "fila_max": max(self.fila_max.values()),
            "fila_max_principal": self.fila_max["principal"],
            "fila_max_lateral": self.fila_max["lateral"],
            "trocas": self.trocas,
            "nao_atendidos": self.nao_atendidos,
            "pedestres": len(ped),
            "espera_media_pedestre": media(ped),
            "espera_max_pedestre": max(ped, default=0),
            "pedestres_max": max(self.pedestres_max.values()),
            "pedestres_nao_atendidos": self.pedestres_nao_atendidos,
        }


class Cruzamento:
    def __init__(self, controlador, via_inicial="principal", t_inicial=0, registrar=False):
        self.controlador = controlador
        self.t = t_inicial
        self.fase = VERDE
        self.via_da_vez = via_inicial      # via com verde/amarelo (ou a que acabou de ter)
        self.tempo_fase = 0
        self.proxima_saida = t_inicial + C.PERDA_ARRANQUE
        self.filas = {v: deque() for v in C.VIAS}   # (id, instante de chegada)
        self.calcadas = {v: deque() for v in C.VIAS}  # pedestres: instante de chegada
        self.travessia_ate = t_inicial      # até quando há pedestre na faixa
        self.fechando = False               # troca pedida, esperando a travessia acabar
        self.ultima_chegada = {v: t_inicial for v in C.VIAS}
        self.resultado = Resultado()
        self._prox_id = 0
        # registros opcionais (testes e animação)
        self.registrar = registrar
        self.luzes = []          # por segundo: "GR", "YR", "RR", "RG", "RY" (principal, lateral)
        self.carros = []         # [via, chegada, saida]
        self.historico_filas = []
        self.historico_pedestres = []

    # ------------------------------------------------------------------ luzes
    def luz(self, via):
        if via != self.via_da_vez or self.fase == VERMELHO_GERAL:
            return "R"
        return "G" if self.fase == VERDE else "Y"

    def luzes_agora(self):
        return self.luz("principal") + self.luz("lateral")

    # ------------------------------------------------------------- observação
    def observar(self):
        return Observacao(
            t=self.t,
            via_verde=self.via_da_vez,
            tempo_verde=self.tempo_fase if self.fase == VERDE else 0,
            fila={v: len(q) for v, q in self.filas.items()},
            espera_primeiro={v: (self.t - q[0][1]) if q else 0 for v, q in self.filas.items()},
            desde_ultima_chegada={v: self.t - self.ultima_chegada[v] for v in C.VIAS},
            pedestres={v: len(q) for v, q in self.calcadas.items()},
            espera_pedestre={v: (self.t - q[0]) if q else 0 for v, q in self.calcadas.items()},
        )

    def pedestre_pode_atravessar(self, via):
        """Só começa a atravessar a via que está fechada, com a outra verde, se a
        troca ainda não foi pedida ("não inicie"). Se há carro esperando na via a
        ser atravessada, a travessia também precisa caber antes do verde máximo."""
        if not (self.fase == VERDE and self.via_da_vez == outra_via(via) and not self.fechando):
            return False
        return not self.filas[via] or self.tempo_fase + C.TRAVESSIA <= C.VERDE_MAXIMO

    def pedestre_na_faixa(self):
        return self.t < self.travessia_ate

    # ------------------------------------------------------------------ passo
    def passo(self, chegadas, pedestres=None):
        t = self.t

        # 0) pedestres chegam à calçada; atravessam se a via deles estiver fechada
        for via, n in (pedestres or {}).items():
            self.calcadas[via].extend([t] * n)
        for via in C.VIAS:
            if self.pedestre_pode_atravessar(via) and self.calcadas[via]:
                while self.calcadas[via]:
                    self.resultado.esperas_pedestres[via].append(t - self.calcadas[via].popleft())
                self.travessia_ate = max(self.travessia_ate, t + C.TRAVESSIA)

        # 1) chegadas: o carro entra no fim da fila da sua via
        for via, n in chegadas.items():
            for _ in range(n):
                self.filas[via].append((self._prox_id, t))
                if self.registrar:
                    self.carros.append([via, t, None])
                self._prox_id += 1
                self.ultima_chegada[via] = t

        # 2) saída: no verde, respeitando a perda de arranque e o intervalo
        if self.fase == VERDE and t >= self.proxima_saida:
            fila = self.filas[self.via_da_vez]
            if fila:
                cid, chegada = fila.popleft()
                self.resultado.esperas[self.via_da_vez].append(t - chegada)
                self.resultado.por_carro.append((chegada, t - chegada))
                if self.registrar:
                    self.carros[cid][2] = t
                self.proxima_saida = t + C.INTERVALO_SAIDA

        # 3) medições
        for v in C.VIAS:
            self.resultado.fila_max[v] = max(self.resultado.fila_max[v], len(self.filas[v]))
            self.resultado.pedestres_max[v] = max(self.resultado.pedestres_max[v], len(self.calcadas[v]))
        if self.registrar:
            self.luzes.append(self.luzes_agora())
            self.historico_filas.append((len(self.filas["principal"]), len(self.filas["lateral"])))
            self.historico_pedestres.append((len(self.calcadas["principal"]), len(self.calcadas["lateral"])))

        # 4) decide a luz do próximo segundo
        self.tempo_fase += 1
        if self.fase == VERDE:
            pedido = self.controlador.decidir(self.observar())
            outra = outra_via(self.via_da_vez)
            forcar = self.tempo_fase >= C.VERDE_MAXIMO and len(self.filas[outra]) > 0
            permitido = self.tempo_fase >= C.VERDE_MINIMO and pedido == TROCAR
            if forcar or permitido or self.fechando:
                if t + 1 < self.travessia_ate:
                    self.fechando = True          # espera quem está na faixa terminar
                else:
                    self.fase, self.tempo_fase = AMARELO, 0
                    self.fechando = False
                    self.resultado.trocas += 1
        elif self.fase == AMARELO and self.tempo_fase >= C.AMARELO:
            self.fase, self.tempo_fase = VERMELHO_GERAL, 0
        elif self.fase == VERMELHO_GERAL and self.tempo_fase >= C.VERMELHO_GERAL:
            self.fase, self.tempo_fase = VERDE, 0
            self.via_da_vez = outra_via(self.via_da_vez)
            self.proxima_saida = t + 1 + C.PERDA_ARRANQUE

        self.t += 1

    # ---------------------------------------------------------------- rodadas
    def rodar(self, lista_chegadas, drenar_ate=1800, lista_pedestres=None):
        """Roda todas as chegadas e depois continua sem chegadas até as filas
        esvaziarem (no máximo `drenar_ate` s), para que a espera de quem ficou
        na fila no fim do horário também seja contada."""
        for i, ch in enumerate(lista_chegadas):
            self.passo(ch, lista_pedestres[i] if lista_pedestres else None)
        vazio = {v: 0 for v in C.VIAS}
        extra = 0
        while (any(self.filas.values()) or any(self.calcadas.values())) and extra < drenar_ate:
            self.passo(vazio)
            extra += 1
        # pedestre que nunca conseguiu atravessar entra com a espera acumulada
        for v, q in self.calcadas.items():
            while q:
                self.resultado.esperas_pedestres[v].append(self.t - q.popleft())
                self.resultado.pedestres_nao_atendidos += 1
        # quem não saiu (não deveria acontecer) entra com a espera acumulada
        for v, q in self.filas.items():
            for _, chegada in q:
                self.resultado.esperas[v].append(self.t - chegada)
                self.resultado.por_carro.append((chegada, self.t - chegada))
                self.resultado.nao_atendidos += 1
        return self.resultado


def simular(controlador, lista_chegadas, registrar=False, pedestres=None):
    cz = Cruzamento(controlador, registrar=registrar)
    cz.rodar(lista_chegadas, lista_pedestres=pedestres)
    return cz
