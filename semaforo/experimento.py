"""Experimento de comparação: roda os três semáforos sob o MESMO tráfego
(mesma semente) nos três horários e ao longo de um dia inteiro.

Uso:  python -m semaforo.experimento            (10 sementes, ~1 min)
      python -m semaforo.experimento --sementes 3
Gera resultados/resultados.json, resultados/resultados.md e
resultados/espera_por_hora.png.
"""

import argparse
import json
import statistics
from pathlib import Path

from . import config as C
from .controladores import NOMES, criar
from .cruzamento import simular
from .trafego import (CENARIOS, PEDESTRES_HORA, VOLUME_HORA, chegadas_cenario, chegadas_dia,
                      gerar_chegadas, pedestres_cenario, pedestres_dia)
from .controladores import Adaptativo

PASTA = Path(__file__).resolve().parent.parent / "resultados"
CONTROLADORES = ("fixo", "webster", "adaptativo")
METRICAS = ("espera_media", "espera_media_principal", "espera_media_lateral",
            "espera_p95", "espera_max", "fila_max", "trocas", "nao_atendidos",
            "espera_media_pedestre", "espera_max_pedestre", "pedestres_max", "pedestres_nao_atendidos")


def media_dp(xs):
    return {"media": statistics.mean(xs), "dp": statistics.pstdev(xs) if len(xs) > 1 else 0.0,
            "pior": max(xs)}


def rodar_cenarios(sementes):
    saida = {}
    for cen, info in CENARIOS.items():
        brutos = {c: [] for c in CONTROLADORES}
        for s in sementes:
            chegadas = chegadas_cenario(cen, s)          # mesmo tráfego para todos
            pedestres = pedestres_cenario(cen, s)        # e os mesmos pedestres
            for c in CONTROLADORES:
                brutos[c].append(simular(criar(c, info["hora"]), chegadas, pedestres=pedestres).resultado.resumo())
        saida[cen] = {
            "nome": info["nome"],
            "volume_h": {v: VOLUME_HORA[v][info["hora"]] for v in C.VIAS},
            "pedestres_h": {v: PEDESTRES_HORA[v][info["hora"]] for v in C.VIAS},
            "controladores": {
                c: {m: media_dp([r[m] for r in brutos[c]]) for m in METRICAS} for c in CONTROLADORES
            },
        }
    return saida


# Cenário extra só para testar a justiça: principal quase saturada e lateral
# com poucos carros (o caso em que a faixa menor mais sofre).
SATURADA = {"nome": "Principal saturada (1320/h × 120/h)", "volume_h": {"principal": 1320, "lateral": 120}}


def chegadas_saturada(semente):
    return gerar_chegadas(semente, 3600, lambda via, t: SATURADA["volume_h"][via] / 3600)


def rodar_justica(sementes):
    """Mesmo semáforo novo, com e sem a regra de justiça, sob o mesmo tráfego."""
    casos = {cen: (info["nome"], lambda s, c=cen: chegadas_cenario(c, s)) for cen, info in CENARIOS.items()}
    casos["saturada"] = (SATURADA["nome"], chegadas_saturada)
    saida = {}
    for cen, (nome, gerar) in casos.items():
        brutos = {"sem_justica": [], "adaptativo": []}
        for s in sementes:
            chegadas = gerar(s)
            for c in brutos:
                ctl = criar(c)
                r = simular(ctl, chegadas).resultado.resumo()
                r["trocas_por_justica"] = ctl.trocas_por_justica
                brutos[c].append(r)
        saida[cen] = {"nome": nome, "controladores": {
            c: {m: media_dp([r[m] for r in rs]) for m in
                ("espera_media", "espera_max", "espera_max_principal", "espera_max_lateral", "trocas", "trocas_por_justica")}
            for c, rs in brutos.items()}}
    return saida


def rodar_calcada(sementes):
    """Regra secundária da calçada: sem ela, só por quantidade, e a escolhida."""
    variantes = {"sem": lambda: Adaptativo(pedestres=False),
                 "quantidade": lambda: Adaptativo(espera_max_pedestre=10 ** 9),
                 "escolhida": Adaptativo}
    saida = {}
    for cen, info in CENARIOS.items():
        brutos = {k: [] for k in variantes}
        for s in sementes:
            ch, pd = chegadas_cenario(cen, s), pedestres_cenario(cen, s)
            for k, fab in variantes.items():
                ctl = fab()
                r = simular(ctl, ch, pedestres=pd).resultado.resumo()
                r["trocas_por_pedestres"] = ctl.trocas_por_pedestres
                brutos[k].append(r)
        saida[cen] = {"nome": info["nome"], "variantes": {
            k: {m: media_dp([r[m] for r in rs]) for m in
                ("espera_media", "espera_max", "espera_media_pedestre", "espera_max_pedestre",
                 "pedestres_nao_atendidos", "trocas_por_pedestres")}
            for k, rs in brutos.items()}}
    return saida


def rodar_dia(semente):
    chegadas = chegadas_dia(semente)
    pedestres = pedestres_dia(semente)
    dia = {}
    for c in CONTROLADORES:
        res = simular(criar(c), chegadas, pedestres=pedestres).resultado
        por_hora = [[] for _ in range(24)]
        for chegada, espera in res.por_carro:
            por_hora[min(chegada // 3600, 23)].append(espera)
        resumo = res.resumo()
        dia[c] = {
            "espera_media": resumo["espera_media"],
            "espera_max": resumo["espera_max"],
            "fila_max": resumo["fila_max"],
            "carros": resumo["carros"],
            "horas_paradas_total": sum(res.todas_esperas) / 3600,
            "espera_media_pedestre": resumo["espera_media_pedestre"],
            "espera_max_pedestre": resumo["espera_max_pedestre"],
            "pedestres": resumo["pedestres"],
            "espera_media_por_hora": [statistics.mean(h) if h else 0 for h in por_hora],
        }
    return dia


def variacao(novo, antigo):
    if antigo == 0:
        return 0.0
    return 100.0 * (novo - antigo) / antigo


def veredito(novo, antigo, tolerancia=0.02):
    """Menor é melhor para todas as métricas de espera e fila."""
    if antigo == 0 and novo == 0:
        return "igual"
    if novo < antigo * (1 - tolerancia):
        return "MELHOR"
    if novo > antigo * (1 + tolerancia):
        return "PIOR"
    return "igual"


def relatorio_md(dados):
    n = dados["n_sementes"]
    L = ["# Resultados do experimento", "",
         f"Cada horário foi simulado por 1 hora com **{n} sementes** (os mesmos carros e os mesmos "
         "pedestres para os três semáforos). Valores: média entre sementes (± desvio padrão). "
         "Carros e pedestres que ainda esperavam no fim da hora continuam sendo contados até passar.", ""]
    for cen, d in dados["cenarios"].items():
        vol = d["volume_h"]
        L += [f"## {d['nome']}", "",
              f"Volume: principal {vol['principal']} carros/h, lateral {vol['lateral']} carros/h. "
              f"Pedestres atravessando: principal {d['pedestres_h']['principal']}/h, lateral {d['pedestres_h']['lateral']}/h.", "",
              "| Métrica | " + " | ".join(NOMES[c] for c in CONTROLADORES) + " | Novo vs atual | Novo vs Webster |",
              "|---|" + "---|" * (len(CONTROLADORES) + 2)]
        rot = {"espera_media": "Espera média (s)", "espera_media_principal": "  ↳ via principal (s)",
               "espera_media_lateral": "  ↳ via lateral (s)", "espera_p95": "Espera p95 (s)",
               "espera_max": "Maior espera de um carro (s)", "fila_max": "Fila máxima (carros)",
               "espera_media_pedestre": "Pedestres: espera média (s)",
               "espera_max_pedestre": "Pedestres: maior espera (s)",
               "pedestres_max": "Pedestres na calçada (máx.)",
               "trocas": "Trocas de sinal na hora"}
        ctl = d["controladores"]
        for m, nome in rot.items():
            cel = []
            for c in CONTROLADORES:
                v = ctl[c][m]
                txt = f"{v['media']:.1f} ± {v['dp']:.1f}"
                if m in ("espera_max", "espera_max_pedestre"):
                    txt += f" (pior: {v['pior']:.0f})"
                cel.append(txt)
            if m == "trocas":
                comp = ["—", "—"]
            else:
                comp = []
                for base in ("fixo", "webster"):
                    a, b = ctl["adaptativo"][m]["media"], ctl[base][m]["media"]
                    comp.append(f"{variacao(a, b):+.0f}% {veredito(a, b)}")
            L.append(f"| {nome} | " + " | ".join(cel) + " | " + " | ".join(comp) + " |")
        L.append("")

    dia = dados["dia"]
    L += ["## Um dia inteiro (00h-24h, semente 1)", "",
          "| Semáforo | Espera média (s) | Maior espera (s) | Fila máxima | Horas paradas somadas | Pedestres: espera média | Pedestres: maior espera |",
          "|---|---|---|---|---|---|---|"]
    for c in CONTROLADORES:
        x = dia[c]
        L.append(f"| {NOMES[c]} | {x['espera_media']:.1f} | {x['espera_max']} | {x['fila_max']} | "
                 f"{x['horas_paradas_total']:.0f} h | {x['espera_media_pedestre']:.1f} s | {x['espera_max_pedestre']} s |")
    L += ["", "Espera média por hora de chegada: ver `espera_por_hora.png`.", ""]

    j = dados.get("justica")
    if j:
        L += ["## Justiça para a faixa menor: com × sem", "",
              "Mesmo semáforo novo, mesmo tráfego, com e sem a regra de justiça "
              "(abre a faixa menor quando o 1º carro dela espera 75 s, desde que a "
              "faixa cheia já tenha tido 30 s de verde). \"Maior espera\" = pior "
              "caso entre todas as sementes.", "",
              "| Horário | Espera média sem → com | Maior espera geral sem → com | "
              "Maior espera na principal sem → com | Maior espera na lateral sem → com | Trocas por justiça/h |",
              "|---|---|---|---|---|---|"]
        for cen, d in j.items():
            sj, cj = d["controladores"]["sem_justica"], d["controladores"]["adaptativo"]
            L.append(f"| {d['nome']} | {sj['espera_media']['media']:.1f} → {cj['espera_media']['media']:.1f} s | "
                     f"{sj['espera_max']['pior']:.0f} → {cj['espera_max']['pior']:.0f} s | "
                     f"{sj['espera_max_principal']['pior']:.0f} → {cj['espera_max_principal']['pior']:.0f} s | "
                     f"{sj['espera_max_lateral']['pior']:.0f} → {cj['espera_max_lateral']['pior']:.0f} s | "
                     f"{cj['trocas_por_justica']['media']:.1f} |")
        L.append("")

    cal = dados.get("calcada")
    if cal:
        L += ["## Pedestres: regra secundária da calçada", "",
              "Os carros continuam sendo a regra principal. O scan da calçada só fecha a via verde se "
              "juntar **10 pessoas** para atravessá-la, ou se alguém esperar **60 s**, e sempre depois do "
              "verde garantido dos carros (30 s). \"Só quantidade\" é a mesma regra sem o limite de tempo.", "",
              "| Horário | Carros: espera média (sem → só quantidade → escolhida) | Pedestres: espera média | "
              "Pedestres: maior espera | Pedestres que não atravessaram | Fechamentos pela calçada/h |",
              "|---|---|---|---|---|---|"]
        for cen, d in cal.items():
            v = d["variantes"]
            def tr(m, f="{:.1f}", campo="media"):
                return " → ".join(f.format(v[k][m][campo]) for k in ("sem", "quantidade", "escolhida"))
            L.append(f"| {d['nome']} | {tr('espera_media')} s | {tr('espera_media_pedestre')} s | "
                     f"{tr('espera_max_pedestre', '{:.0f}', 'pior')} s | {tr('pedestres_nao_atendidos', '{:.1f}')} | "
                     f"{v['escolhida']['trocas_por_pedestres']['media']:.1f} |")
        L.append("")

    piores = [(cen, m, base) for cen, d in dados["cenarios"].items()
              for base in ("fixo", "webster")
              for m in ("espera_media", "espera_media_principal", "espera_media_lateral",
                        "espera_p95", "espera_max", "fila_max", "espera_media_pedestre", "espera_max_pedestre")
              if veredito(d["controladores"]["adaptativo"][m]["media"],
                          d["controladores"][base][m]["media"]) == "PIOR"]
    L += ["## Onde o semáforo novo foi PIOR", ""]
    if piores:
        for cen, m, base in piores:
            L.append(f"- {CENARIOS[cen]['nome']}: `{m}` pior que {NOMES[base]}.")
    else:
        L.append("- Em nenhuma métrica / horário testado.")
    return "\n".join(L) + "\n"


def grafico(dados, caminho):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cores = {"fixo": "#d1495b", "webster": "#edae49", "adaptativo": "#00798c"}
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})
    horas = list(range(24))
    for c in CONTROLADORES:
        ax1.plot(horas, dados["dia"][c]["espera_media_por_hora"], marker="o", ms=3,
                 color=cores[c], label=NOMES[c])
    ax1.set_yscale("log")
    ax1.set_ylabel("Espera média (s, escala log)")
    ax1.set_title("Vila Nova — espera média por hora do dia (mesmo tráfego, semente 1)")
    ax1.legend()
    ax1.grid(alpha=.3)
    ax2.bar([h - .2 for h in horas], VOLUME_HORA["principal"], width=.4, label="principal", color="#30638e")
    ax2.bar([h + .2 for h in horas], VOLUME_HORA["lateral"], width=.4, label="lateral", color="#8fb8de")
    ax2.set_ylabel("carros/h")
    ax2.set_xlabel("hora do dia")
    ax2.set_xticks(horas)
    ax2.legend()
    ax2.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(caminho, dpi=120)
    plt.close(fig)


def executar(n_sementes=10, pasta=PASTA, com_grafico=True):
    pasta.mkdir(exist_ok=True)
    sementes = list(range(1, n_sementes + 1))
    dados = {"n_sementes": n_sementes, "cenarios": rodar_cenarios(sementes), "dia": rodar_dia(1),
             "justica": rodar_justica(sementes), "calcada": rodar_calcada(sementes)}
    (pasta / "resultados.json").write_text(json.dumps(dados, indent=1, ensure_ascii=False), encoding="utf-8")
    (pasta / "resultados.md").write_text(relatorio_md(dados), encoding="utf-8")
    if com_grafico:
        grafico(dados, pasta / "espera_por_hora.png")
    return dados


def carregar_ou_executar():
    arq = PASTA / "resultados.json"
    if arq.exists():
        return json.loads(arq.read_text(encoding="utf-8"))
    return executar(n_sementes=3, com_grafico=False)


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--sementes", type=int, default=10)
    a = ap.parse_args()
    executar(a.sementes)
    print((PASTA / "resultados.md").read_text(encoding="utf-8"))
