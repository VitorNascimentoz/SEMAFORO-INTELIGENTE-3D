"""Chat do gestor da Secretaria de Mobilidade.

O gestor pergunta em português e o bot responde com dados da simulação:
  * "como está o cruzamento?"          -> situação agora (hora do computador)
  * "e às 7h30?"                       -> situação em qualquer hora do dia
  * "quanto o novo semáforo reduz?"    -> comparação do dia com o fixo 40/40
  * "e no pico da tarde?"              -> comparação de um horário
  * "onde ele é pior?" / "justiça" / "segurança" / "maior espera" / "ajuda"

Uso:
  python -m semaforo.chat                 (simulador de chat no terminal)

Os dados são fictícios: um dia simulado de Vila Nova (semente 1) e os
resultados de resultados/resultados.json (gerados por semaforo.experimento).
"""

import re
import sys
import unicodedata
from datetime import datetime

from . import config as C
from .controladores import NOMES, criar
from .cruzamento import Cruzamento
from .experimento import carregar_ou_executar, variacao, veredito
from .trafego import CENARIOS, VOLUME_HORA, chegadas_dia, pedestres_dia

SEMENTE_DIA = 1
JANELA = 15 * 60          # "últimos 15 minutos"
VIA_NOME = {"principal": "principal", "lateral": "lateral"}


# --------------------------------------------------------------- texto
def normalizar(texto):
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower().strip()


def extrair_hora(texto):
    """Acha uma hora na pergunta: '7h', '07:30', '17h45', 'às 3', '15 horas'.
    Devolve (h, m) ou None."""
    t = normalizar(texto)
    padroes = [r"\b(\d{1,2})\s*[h:]\s*(\d{2})\b", r"\b(\d{1,2})\s*h\b", r"\b(\d{1,2})\s*horas?\b",
               r"\bas\s+(\d{1,2})\b"]
    for p in padroes:
        m = re.search(p, t)
        if m:
            h = int(m.group(1))
            mi = int(m.group(2)) if m.lastindex and m.lastindex >= 2 and m.group(2) else 0
            if 0 <= h <= 23 and 0 <= mi <= 59:
                return h, mi
    return None


def fmt_hora(seg):
    return f"{seg // 3600:02d}:{seg % 3600 // 60:02d}"


def pct(novo, antigo):
    v = variacao(novo, antigo)
    return f"{v:+.0f}%"


# --------------------------------------------------------- dia simulado
class DiaSimulado:
    """Simula o dia inteiro (mesmo tráfego) com o semáforo novo e com o fixo
    40/40, guardando as luzes e os carros segundo a segundo. É daqui que o bot
    tira 'como está o cruzamento' em qualquer horário."""

    def __init__(self, semente=SEMENTE_DIA):
        chegadas, pedestres = chegadas_dia(semente), pedestres_dia(semente)
        self.cz = {}
        for nome in ("adaptativo", "fixo"):
            cz = Cruzamento(criar(nome), registrar=True)
            cz.rodar(chegadas, lista_pedestres=pedestres)
            self.cz[nome] = cz

    def estado(self, t):
        cz = self.cz["adaptativo"]
        t = max(0, min(t, len(cz.luzes) - 1))
        luzes = cz.luzes[t]
        fila = cz.historico_filas[t]
        # há quanto tempo a cor atual está acesa
        dur = 0
        while t - dur >= 0 and cz.luzes[t - dur] == luzes:
            dur += 1
        espera_primeiro = {}
        for via in C.VIAS:
            esperando = [c[1] for c in cz.carros if c[0] == via and c[1] <= t and (c[2] is None or c[2] > t)]
            espera_primeiro[via] = t - min(esperando) if esperando else 0
        janela = {}
        for nome, c in self.cz.items():
            ws = [s - ch for _, ch, s in c.carros if s is not None and t - JANELA < s <= t]
            janela[nome] = (sum(ws) / len(ws) if ws else None, len(ws))
        calcada = cz.historico_pedestres[t]
        return {"t": t, "luzes": luzes, "dur": dur, "fila": {"principal": fila[0], "lateral": fila[1]},
                "calcada": {"principal": calcada[0], "lateral": calcada[1]},
                "espera_primeiro": espera_primeiro, "janela": janela}


# ------------------------------------------------------------------ bot
class GestorBot:
    def __init__(self, dados=None, dia=None, agora=None):
        self.dados = dados if dados is not None else carregar_ou_executar()
        self._dia = dia
        self._agora = agora            # função que devolve datetime (testes)

    @property
    def dia(self):
        if self._dia is None:
            self._dia = DiaSimulado()
        return self._dia

    # --------------------------------------------------------- respostas
    def ajuda(self):
        return ("Olá! Sou o assistente do cruzamento da Vila Nova (dados fictícios, simulados). Pergunte, por exemplo:\n"
                "• como está o cruzamento?  (ou: e às 7h30?)\n"
                "• quanto o novo semáforo reduz a espera?\n"
                "• e no pico da manhã / da tarde / de madrugada?\n"
                "• onde o novo semáforo é pior?\n"
                "• e os pedestres?\n"
                "• qual foi a maior espera?\n"
                "• como funciona a justiça? / é seguro?")

    def estado(self, hora=None):
        if hora is None:
            agora = (self._agora or datetime.now)()
            hora, quando = (agora.hour, agora.minute), "agora"
        else:
            quando = "às"
        t = hora[0] * 3600 + hora[1] * 60
        e = self.dia.estado(t)
        if e["luzes"][0] in "GY":
            via, cor = "principal", "VERDE" if e["luzes"][0] == "G" else "AMARELO"
            sinal = f"{cor} para a via principal há {e['dur']} s (lateral no vermelho)"
        elif e["luzes"][1] in "GY":
            via, cor = "lateral", "VERDE" if e["luzes"][1] == "G" else "AMARELO"
            sinal = f"{cor} para a via lateral há {e['dur']} s (principal no vermelho)"
        else:
            sinal = "todos em VERMELHO (2 s de segurança entre uma troca e outra)"
        linhas = [f"🚦 Cruzamento {quando} {fmt_hora(t)} (simulação de um dia, dados fictícios)",
                  f"Sinal: {sinal}."]
        for via in C.VIAS:
            n, w = e["fila"][via], e["espera_primeiro"][via]
            linhas.append(f"Via {via}: {n} carro(s) parado(s)" + (f", o 1º espera há {w} s." if n else "."))
        c = e["calcada"]
        linhas.append(f"Calçadas: {c['principal']} pessoa(s) esperando para atravessar a principal, "
                      f"{c['lateral']} para atravessar a lateral.")
        novo, nn = e["janela"]["adaptativo"]
        fixo, nf = e["janela"]["fixo"]
        if novo is not None and fixo is not None:
            linhas.append(f"Últimos 15 min: espera média de {novo:.0f} s com o semáforo novo, contra {fixo:.0f} s "
                          f"com o fixo 40/40 no mesmo tráfego ({pct(novo, fixo)}).")
        else:
            linhas.append("Últimos 15 min: quase nenhum carro passou (horário vazio).")
        h = hora[0]
        linhas.append(f"Movimento nesta hora: principal {VOLUME_HORA['principal'][h]} carros/h, "
                      f"lateral {VOLUME_HORA['lateral'][h]} carros/h.")
        return "\n".join(linhas)

    def comparacao_dia(self):
        d = self.dados["dia"]
        a, f, w = d["adaptativo"], d["fixo"], d["webster"]
        economia = f["horas_paradas_total"] - a["horas_paradas_total"]
        L = ["📊 Comparação de um dia inteiro (mesmo tráfego para todos os semáforos):",
             f"• Espera média: {a['espera_media']:.0f} s com o novo × {f['espera_media']:.0f} s com o fixo 40/40 "
             f"({pct(a['espera_media'], f['espera_media'])}).",
             f"• Tempo parado somado de todos os motoristas: {a['horas_paradas_total']:.0f} h × {f['horas_paradas_total']:.0f} h "
             f"— cerca de {economia:.0f} horas a menos por dia.",
             f"• Maior espera de um carro: {a['espera_max']} s × {f['espera_max']} s.",
             f"• Pedestres: espera média {a['espera_media_pedestre']:.0f} s × {f['espera_media_pedestre']:.0f} s; "
             f"maior espera {a['espera_max_pedestre']} s × {f['espera_max_pedestre']} s.",
             f"• Comparação honesta: contra um fixo bem regulado (Webster, {w['espera_media']:.0f} s), "
             f"o ganho é menor ({pct(a['espera_media'], w['espera_media'])}).",
             "Por horário:"]
        for cen, info in self.dados["cenarios"].items():
            ctl = info["controladores"]
            n, fx = ctl["adaptativo"]["espera_media"]["media"], ctl["fixo"]["espera_media"]["media"]
            L.append(f"  - {info['nome']}: {n:.0f} s × {fx:.0f} s ({pct(n, fx)})")
        return "\n".join(L)

    def cenario(self, cen):
        info = self.dados["cenarios"][cen]
        ctl = info["controladores"]
        def m(c, k):
            return ctl[c][k]["media"]
        L = [f"🕐 {info['nome']} — volume: principal {info['volume_h']['principal']}/h, lateral {info['volume_h']['lateral']}/h "
             f"(média de {self.dados['n_sementes']} simulações):",
             f"• Espera média: novo {m('adaptativo', 'espera_media'):.0f} s × fixo 40/40 {m('fixo', 'espera_media'):.0f} s "
             f"({pct(m('adaptativo', 'espera_media'), m('fixo', 'espera_media'))}) × Webster {m('webster', 'espera_media'):.0f} s.",
             f"• Fila máxima: novo {m('adaptativo', 'fila_max'):.0f} × fixo {m('fixo', 'fila_max'):.0f} carros.",
             f"• Maior espera de um carro: novo {ctl['adaptativo']['espera_max']['pior']:.0f} s × fixo {ctl['fixo']['espera_max']['pior']:.0f} s."]
        piores = [k for k in ("espera_media_principal", "espera_media_lateral")
                  if veredito(m("adaptativo", k), m("fixo", k)) == "PIOR"]
        for k in piores:
            via = "principal" if "principal" in k else "lateral"
            L.append(f"• Atenção: na via {via} o novo é pior ({m('adaptativo', k):.0f} s × {m('fixo', k):.0f} s) — "
                     "ele tira tempo da via vazia para dar à via cheia.")
        return "\n".join(L)

    def onde_pior(self):
        L = ["🔎 Onde o semáforo novo perde (comparação honesta, média por via):"]
        for cen, info in self.dados["cenarios"].items():
            ctl = info["controladores"]
            for base in ("fixo", "webster"):
                for k, via in (("espera_media_principal", "principal"), ("espera_media_lateral", "lateral")):
                    a, b = ctl["adaptativo"][k]["media"], ctl[base][k]["media"]
                    if veredito(a, b) == "PIOR":
                        L.append(f"• {info['nome']}, via {via}: {a:.0f} s × {b:.0f} s do {NOMES[base]}.")
        if len(L) == 1:
            L.append("• Em nenhum horário testado.")
        L.append("No total de cada horário, o novo ganha: ele aceita piorar um pouco a via mais vazia "
                 "para esvaziar a via cheia, onde está a maioria dos carros.")
        return "\n".join(L)

    def maior_espera(self):
        L = ["⏱ Maior espera de um único carro (pior caso entre as simulações):"]
        for cen, info in self.dados["cenarios"].items():
            ctl = info["controladores"]
            L.append(f"• {info['nome']}: novo {ctl['adaptativo']['espera_max']['pior']:.0f} s × "
                     f"fixo 40/40 {ctl['fixo']['espera_max']['pior']:.0f} s.")
        d = self.dados["dia"]
        L.append(f"• Dia inteiro: novo {d['adaptativo']['espera_max']} s × fixo {d['fixo']['espera_max']} s.")
        L.append(f"Nenhuma via espera para sempre: o verde acaba em no máximo {C.VERDE_MAXIMO} s se houver carro do outro lado.")
        return "\n".join(L)

    def justica(self):
        j = self.dados.get("justica")
        L = ["⚖️ Justiça para a faixa menor: se o 1º carro da via mais vazia esperar 75 s, ela abre — "
             "desde que a via cheia já tenha tido 30 s de verde (senão o sinal vira pingue-pongue no pico)."]
        if j and "saturada" in j:
            s = j["saturada"]["controladores"]
            L.append(f"Com a principal saturada, a maior espera na lateral cai de {s['sem_justica']['espera_max_lateral']['pior']:.0f} s "
                     f"para {s['adaptativo']['espera_max_lateral']['pior']:.0f} s; em troca a espera média sobe de "
                     f"{s['sem_justica']['espera_media']['media']:.0f} s para {s['adaptativo']['espera_media']['media']:.0f} s.")
        return "\n".join(L)

    def pedestres(self):
        L = ["🚶 Pedestres: os carros continuam sendo a regra principal. O scan também olha a calçada: se 10 pessoas "
             "esperam para atravessar a via verde, ou alguém espera 60 s, o semáforo fecha essa via (sempre depois de "
             "30 s de verde para os carros). Quem atravessa só vai com a via dele fechada e a outra verde, "
             "e o verde não termina enquanto houver alguém na faixa (12 s de travessia)."]
        cal = self.dados.get("calcada", {}).get("madrugada")
        if cal:
            v = cal["variantes"]
            L.append(f"Sem essa regra, de madrugada um pedestre chegou a esperar {v['sem']['espera_max_pedestre']['pior']:.0f} s "
                     f"(não havia carro para o sinal trocar); com ela, no máximo {v['escolhida']['espera_max_pedestre']['pior']:.0f} s.")
        d = self.dados["dia"]
        if "espera_media_pedestre" in d["adaptativo"]:
            L.append(f"No dia inteiro: espera média do pedestre {d['adaptativo']['espera_media_pedestre']:.0f} s com o novo × "
                     f"{d['fixo']['espera_media_pedestre']:.0f} s com o fixo; a maior espera é um pouco pior no novo "
                     f"({d['adaptativo']['espera_max_pedestre']} s × {d['fixo']['espera_max_pedestre']} s).")
        return "\n".join(L)

    def seguranca(self):
        return ("🛡 Segurança em primeiro lugar — quem acende as luzes é o cruzamento, não o 'cérebro' do semáforo:\n"
                f"• nunca dois sentidos com verde: toda troca passa por {C.AMARELO} s de amarelo e {C.VERMELHO_GERAL} s de todos em vermelho;\n"
                f"• verde mínimo de {C.VERDE_MINIMO} s e máximo de {C.VERDE_MAXIMO} s quando há carro esperando do outro lado;\n"
                "• isso é provado por testes automáticos (tests/test_seguranca.py), inclusive com controladores defeituosos "
                "que pedem troca o tempo todo ou nunca.")

    # ------------------------------------------------------- roteamento
    def responder(self, texto):
        t = normalizar(texto)
        hora = extrair_hora(texto)
        tem = lambda *ps: any(p in t for p in ps)  # noqa: E731
        if not t or t in {"oi", "ola", "bom dia", "boa tarde", "boa noite", "menu"} or tem("ajuda", "help"):
            return self.ajuda()
        if tem("pior", "perde", "honest"):
            return self.onde_pior()
        if tem("justic", "esquec", "faixa menor", "via menor"):
            return self.justica()
        if tem("segur", "dois verdes", "dois sinais", "acidente"):
            return self.seguranca()
        if tem("pedestre", "calcada", "atravess"):
            return self.pedestres()
        if tem("maior espera", "esperou mais", "mais tempo parado", "pior caso"):
            return self.maior_espera()
        if hora is not None or tem("como esta", "agora", "situac", "status", "sinal", "fila"):
            return self.estado(hora)
        for cen, palavras in (("manha", ("manha",)), ("tarde", ("tarde",)), ("madrugada", ("madrugada", "noite"))):
            if tem(*palavras):
                return self.cenario(cen)
        if tem("compar", "reduz", "quanto", "ganho", "economi", "melhor", "dia", "resultado"):
            return self.comparacao_dia()
        if tem("cruzamento"):
            return self.estado(None)
        return "Não entendi 🙂\n" + self.ajuda()


# -------------------------------------------------------------- terminal
def rodar_terminal(bot):
    print("Chat do gestor — Vila Nova (dados fictícios). Digite 'sair' para encerrar.\n")
    print(bot.ajuda(), "\n")
    while True:
        try:
            pergunta = input("Gestor> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if normalizar(pergunta) in {"sair", "exit", "quit"}:
            break
        print("\nBot> " + bot.responder(pergunta).replace("\n", "\n     ") + "\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rodar_terminal(GestorBot())
