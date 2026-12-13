# Vila Nova — semáforo que se organiza

Simulação de um cruzamento (via principal × via lateral) com um **semáforo adaptativo** que observa as filas (e, como regra secundária, os pedestres na calçada) e decide sozinho quando trocar, comparado de forma honesta com o semáforo atual (fixo 40 s / 40 s) e com um fixo bem regulado (método de Webster), sempre sob o **mesmo tráfego** (mesma semente). Inclui animação 3D para a reunião pública e um chat para o gestor.

Todos os dados são fictícios. Tudo roda no computador, sem hardware nem serviços pagos.

**Repositório:** https://github.com/VitorNascimentoz/SEMAFORO-INTELIGENTE-3D

## Baixar o projeto

```bash
git clone https://github.com/VitorNascimentoz/SEMAFORO-INTELIGENTE-3D.git
cd SEMAFORO-INTELIGENTE-3D
```

## Instalar e rodar (5 comandos)

Requer Python 3.10 ou mais novo.

```bash
pip install -r requirements.txt     # 1. instala matplotlib e pytest
python -m pytest                    # 2. testes automáticos (segurança, simulação, justiça, chat)
python -m semaforo.experimento      # 3. medições → resultados/resultados.md, .json e gráfico (~1 min)
python -m semaforo.chat             # 4. chat do gestor no terminal (digite "sair" para encerrar)
start web\mundo3d.html              # 5. animação 3D (Windows; no macOS: open, no Linux: xdg-open)
```

A animação também abre com dois cliques em `web/mundo3d.html`. Ela funciona sem internet; só as fontes arredondadas vêm da internet, e sem conexão o navegador usa a fonte padrão.

## Estrutura

```
SEMAFORO-INTELIGENTE-3D/
├── semaforo/      simulação, controladores, experimento e chat (Python)
├── tests/         testes automáticos (pytest)
├── resultados/    medições geradas e gráfico
├── web/           animação 3D e versão 2D (abre no navegador)
├── docs/          decisões do projeto e relato do uso de IA
├── README.md
└── requirements.txt
```

## O que tem em cada parte

| Caminho | O que é |
|---|---|
| `semaforo/config.py` | Tempos do cruzamento e regras de segurança (amarelo 3 s, vermelho geral 2 s, verde de 10 a 60 s, travessia de pedestre de 12 s). |
| `semaforo/trafego.py` | Tráfego fictício hora a hora (pico da manhã na principal, pico da tarde na lateral, madrugada vazia) e pedestres querendo atravessar cada via, com chegadas aleatórias reproduzíveis por semente. |
| `semaforo/cruzamento.py` | Simulação segundo a segundo. Mede a espera de cada carro e **impõe a segurança**: o controlador só sugere "manter" ou "trocar". |
| `semaforo/controladores.py` | Fixo 40/40 (atual), Fixo Webster e **Adaptativo** (o semáforo novo, com regra de justiça e regra secundária da calçada para pedestres). |
| `semaforo/experimento.py` | Compara os semáforos em 3 horários × 10 sementes, num dia inteiro e com/sem justiça. |
| `semaforo/alternativas.py` | Mede os caminhos descartados (opcional: `python -m semaforo.alternativas` → `resultados/alternativas.md`). |
| `semaforo/chat.py` | Chat do gestor: "como está o cruzamento?", "e às 7h?", "quanto reduz?", "onde é pior?", "e os pedestres?". |
| `tests/` | 162 testes: nunca dois verdes, verde mínimo e máximo, ninguém pego no meio da faixa, nenhuma via ou pedestre esperando para sempre, medição da espera, justiça, pedestres e chat. |
| `resultados/` | Resultados das medições (`resultados.md`, `alternativas.md`) e gráfico da espera ao longo do dia. |
| `web/mundo3d.html` | Animação 3D do cruzamento: carros chegando, parando e atravessando, scan das faixas, comparação ao vivo com o fixo, ciclo do dia. |
| `web/marca/` | Logo da Codax e QR code do Instagram (@codaxtecnologia), mostrados no canto inferior direito da animação 3D. |
| `web/index.html` | Versão 2D mais leve da animação (reserva para computadores lentos). |
| `docs/decisoes.md` · `docs/relato-ia.md` | Decisões do projeto e relato do uso de IA. |

## Atalhos da animação

- Clique numa rua para escolher quantos carros entram nela; arraste para girar e role para aproximar.
- Painel lateral em três passos: **① horário do dia** (muda o tráfego e o céu), **② carros nas faixas** (fila inicial, chegadas por minuto, "liberar agora" e pedestres por minuto em cada calçada) e **③ regras do semáforo**. As regras são: intervalo do scan, duração da animação, tempo do aviso da decisão, justiça (ligar/desligar, espera máxima, verde garantido) e calçada (ligar/desligar, quantas pessoas, espera máxima do pedestre).
- Botões no canto superior esquerdo: **Histórico** (cada decisão do semáforo) e **Resultados** (novo × fixo 40/40 no mesmo tráfego).
- `mundo3d.html?auto=1&horario=manha` já abre rodando no pico da manhã. Os horários são `manha`, `dia`, `tarde` e `madrugada`, e `&vel=4` acelera.
- **Personalizar HUD** (fim da lateral): arrastar ou ocultar os elementos da tela. O layout fica salvo no navegador.

Os números oficiais são os de `resultados/resultados.md`, gerados pelo Python. A animação usa uma cópia da mesma regra em JavaScript (`web/motor.js`), então os números na tela podem variar um pouco.
