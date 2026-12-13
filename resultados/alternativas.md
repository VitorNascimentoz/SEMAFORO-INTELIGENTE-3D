# Caminhos considerados (medição)

Espera média em segundos (média de 10 sementes) e, entre parênteses, a maior espera de um carro (pior caso). Mesmo tráfego para todas as alternativas. Gerado por `python -m semaforo.alternativas`.

| Horário | Fixo 40/40 (atual) | Abrir sempre a mais cheia | Justiça V1: qualquer faixa, 45 s | Justiça V2: só a menor, 45 s | Escolhido: só a menor, 75 s + 30 s garantido | Adaptativo sem justiça |
|---|---|---|---|---|---|---|
| Pico da manhã (07h-08h) | 399.8 (1083) | 20.1 (83) | 15.3 (65) | 14.6 (71) | 14.4 (84) | 14.3 (100) |
| Pico da tarde (17h-18h) | 103.7 (446) | 481.2 (1130) | 546.4 (1696) | 364.2 (1671) | 26.3 (102) | 26.2 (103) |
| Madrugada (03h-04h) | 16.8 (52) | 4.2 (22) | 4.2 (22) | 4.2 (22) | 4.2 (22) | 4.2 (22) |
| Principal saturada (1320/h × 120/h) | 1166.2 (2466) | 57.6 (222) | 87.5 (360) | 86.2 (360) | 57.2 (244) | 54.0 (222) |
