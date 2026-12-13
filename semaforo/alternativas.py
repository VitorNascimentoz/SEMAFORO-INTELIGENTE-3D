"""Mede os caminhos que foram considerados e descartados (evidência do docs/decisoes.md).

Uso:  python -m semaforo.alternativas      (~1 min)
Gera resultados/alternativas.md.

Compara, sob o MESMO tráfego (10 sementes por horário):
  * Fixo 40/40 (atual)
  * "Abrir sempre a faixa mais cheia" (a ideia inicial, ao pé da letra)
  * Justiça V1: abre QUALQUER faixa cujo 1º carro espere 45 s
  * Justiça V2: só a faixa menor, 45 s, sem verde garantido
  * Escolhido: só a faixa menor, 75 s, com 30 s de verde garantido
  * Adaptativo sem justiça
"""

import statistics
import sys
from pathlib import Path

from .controladores import Adaptativo, FixoAtual
from .cruzamento import MANTER, TROCAR, outra_via, simular
from .experimento import SATURADA, chegadas_saturada
from .trafego import CENARIOS, chegadas_cenario

PASTA = Path(__file__).resolve().parent.parent / "resultados"


class MaisCheia(Adaptativo):
    """Troca sempre que a outra faixa tem pontuação maior (sem folga)."""
    nome = "Abrir sempre a mais cheia"

    def __init__(self):
        super().__init__(justica=False)

    def decidir(self, obs):
        verde, vermelha = obs.via_verde, outra_via(obs.via_verde)
        if obs.fila[vermelha] == 0:
            return MANTER
        return TROCAR if self.pressao(obs, vermelha) > self.pressao(obs, verde) else MANTER


class JusticaQualquerFaixa(Adaptativo):
    """Justiça V1: limite fixo de espera para qualquer faixa."""

    def justica_pede_troca(self, obs):
        return obs.espera_primeiro[outra_via(obs.via_verde)] >= self.espera_max


ALTERNATIVAS = {
    "Fixo 40/40 (atual)": FixoAtual,
    "Abrir sempre a mais cheia": MaisCheia,
    "Justiça V1: qualquer faixa, 45 s": lambda: JusticaQualquerFaixa(espera_max=45, verde_garantido=0),
    "Justiça V2: só a menor, 45 s": lambda: Adaptativo(espera_max=45, verde_garantido=0),
    "Escolhido: só a menor, 75 s + 30 s garantido": Adaptativo,
    "Adaptativo sem justiça": lambda: Adaptativo(justica=False),
}


def medir(sementes=range(1, 11)):
    casos = {cen: (info["nome"], lambda s, c=cen: chegadas_cenario(c, s)) for cen, info in CENARIOS.items()}
    casos["saturada"] = (SATURADA["nome"], chegadas_saturada)
    tabela = {}
    for cen, (nome_cen, gerar) in casos.items():
        trafegos = [gerar(s) for s in sementes]
        tabela[nome_cen] = {}
        for nome, fab in ALTERNATIVAS.items():
            rs = [simular(fab(), ch).resultado.resumo() for ch in trafegos]
            tabela[nome_cen][nome] = (statistics.mean(r["espera_media"] for r in rs), max(r["espera_max"] for r in rs))
    return tabela


def relatorio(tabela):
    nomes = list(ALTERNATIVAS)
    L = ["# Caminhos considerados (medição)", "",
         "Espera média em segundos (média de 10 sementes) e, entre parênteses, a maior espera de um carro "
         "(pior caso). Mesmo tráfego para todas as alternativas. Gerado por `python -m semaforo.alternativas`.", "",
         "| Horário | " + " | ".join(nomes) + " |", "|---|" + "---|" * len(nomes)]
    for cen, linha in tabela.items():
        L.append(f"| {cen} | " + " | ".join(f"{m:.1f} ({mx:.0f})" for m, mx in (linha[n] for n in nomes)) + " |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    PASTA.mkdir(exist_ok=True)
    md = relatorio(medir())
    (PASTA / "alternativas.md").write_text(md, encoding="utf-8")
    print(md)
