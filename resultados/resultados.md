# Resultados do experimento

Cada horário foi simulado por 1 hora com **10 sementes** (os mesmos carros e os mesmos pedestres para os três semáforos). Valores: média entre sementes (± desvio padrão). Carros e pedestres que ainda esperavam no fim da hora continuam sendo contados até passar.

## Pico da manhã (07h-08h)

Volume: principal 950 carros/h, lateral 200 carros/h. Pedestres atravessando: principal 180/h, lateral 120/h.

| Métrica | Fixo 40/40 (atual) | Fixo Webster (bem regulado) | Adaptativo (novo) | Novo vs atual | Novo vs Webster |
|---|---|---|---|---|---|
| Espera média (s) | 394.3 ± 33.4 | 18.6 ± 2.1 | 16.5 ± 1.3 | -96% MELHOR | -11% MELHOR |
|   ↳ via principal (s) | 472.7 ± 38.6 | 14.0 ± 1.3 | 15.6 ± 1.3 | -97% MELHOR | +12% PIOR |
|   ↳ via lateral (s) | 18.1 ± 1.6 | 40.6 ± 6.2 | 20.9 ± 2.0 | +15% PIOR | -49% MELHOR |
| Espera p95 (s) | 866.5 ± 66.7 | 55.0 ± 6.5 | 35.4 ± 3.5 | -96% MELHOR | -36% MELHOR |
| Maior espera de um carro (s) | 938.6 ± 73.3 (pior: 1079) | 131.9 ± 28.4 (pior: 175) | 75.4 ± 9.7 (pior: 91) | -92% MELHOR | -43% MELHOR |
| Fila máxima (carros) | 198.8 ± 16.6 | 16.7 ± 2.4 | 15.5 ± 1.9 | -92% MELHOR | -7% MELHOR |
| Pedestres: espera média (s) | 16.3 ± 0.8 | 19.3 ± 1.1 | 16.5 ± 0.6 | +1% igual | -14% MELHOR |
| Pedestres: maior espera (s) | 64.4 ± 3.3 (pior: 68) | 71.9 ± 3.3 (pior: 77) | 71.5 ± 3.6 (pior: 77) | +11% PIOR | -1% igual |
| Pedestres na calçada (máx.) | 7.3 ± 0.9 | 7.5 ± 0.9 | 7.6 ± 1.6 | +4% PIOR | +1% igual |
| Trocas de sinal na hora | 96.2 ± 1.9 | 94.5 ± 0.7 | 122.0 ± 4.2 | — | — |

## Pico da tarde (17h-18h)

Volume: principal 550 carros/h, lateral 800 carros/h. Pedestres atravessando: principal 240/h, lateral 180/h.

| Métrica | Fixo 40/40 (atual) | Fixo Webster (bem regulado) | Adaptativo (novo) | Novo vs atual | Novo vs Webster |
|---|---|---|---|---|---|
| Espera média (s) | 78.2 ± 23.0 | 33.8 ± 1.7 | 26.0 ± 1.6 | -67% MELHOR | -23% MELHOR |
|   ↳ via principal (s) | 26.0 ± 1.7 | 36.7 ± 2.5 | 29.1 ± 1.9 | +12% PIOR | -21% MELHOR |
|   ↳ via lateral (s) | 113.4 ± 38.0 | 31.7 ± 3.1 | 23.8 ± 1.5 | -79% MELHOR | -25% MELHOR |
| Espera p95 (s) | 186.7 ± 70.5 | 70.7 ± 4.3 | 54.9 ± 3.8 | -71% MELHOR | -22% MELHOR |
| Maior espera de um carro (s) | 238.9 ± 75.0 (pior: 405) | 103.9 ± 13.4 (pior: 122) | 86.8 ± 8.1 (pior: 107) | -64% MELHOR | -16% MELHOR |
| Fila máxima (carros) | 52.1 ± 15.5 | 23.9 ± 2.3 | 18.9 ± 2.3 | -64% MELHOR | -21% MELHOR |
| Pedestres: espera média (s) | 17.6 ± 0.8 | 18.3 ± 0.9 | 13.7 ± 0.8 | -22% MELHOR | -25% MELHOR |
| Pedestres: maior espera (s) | 66.8 ± 2.9 (pior: 71) | 74.0 ± 2.9 (pior: 78) | 65.2 ± 5.9 (pior: 72) | -2% MELHOR | -12% MELHOR |
| Pedestres na calçada (máx.) | 9.4 ± 1.1 | 8.7 ± 1.1 | 7.2 ± 1.5 | -23% MELHOR | -17% MELHOR |
| Trocas de sinal na hora | 78.2 ± 2.0 | 67.9 ± 0.7 | 117.9 ± 6.1 | — | — |

## Madrugada (03h-04h)

Volume: principal 25 carros/h, lateral 12 carros/h. Pedestres atravessando: principal 2/h, lateral 1/h.

| Métrica | Fixo 40/40 (atual) | Fixo Webster (bem regulado) | Adaptativo (novo) | Novo vs atual | Novo vs Webster |
|---|---|---|---|---|---|
| Espera média (s) | 16.9 ± 3.0 | 8.6 ± 1.3 | 4.3 ± 1.1 | -75% MELHOR | -50% MELHOR |
|   ↳ via principal (s) | 16.7 ± 3.4 | 6.9 ± 1.7 | 3.5 ± 1.1 | -79% MELHOR | -50% MELHOR |
|   ↳ via lateral (s) | 17.3 ± 4.6 | 11.8 ± 3.1 | 5.9 ± 1.0 | -66% MELHOR | -50% MELHOR |
| Espera p95 (s) | 45.4 ± 3.7 | 23.1 ± 2.9 | 10.9 ± 3.9 | -76% MELHOR | -53% MELHOR |
| Maior espera de um carro (s) | 50.2 ± 2.3 (pior: 52) | 26.0 ± 1.9 (pior: 28) | 16.5 ± 5.5 (pior: 23) | -67% MELHOR | -37% MELHOR |
| Fila máxima (carros) | 2.1 ± 0.3 | 1.8 ± 0.6 | 1.6 ± 0.5 | -24% MELHOR | -11% MELHOR |
| Pedestres: espera média (s) | 14.7 ± 12.9 | 7.5 ± 5.5 | 35.8 ± 26.8 | +144% PIOR | +375% PIOR |
| Pedestres: maior espera (s) | 27.4 ± 16.7 (pior: 47) | 13.7 ± 8.6 (pior: 26) | 49.9 ± 26.4 (pior: 66) | +82% PIOR | +264% PIOR |
| Pedestres na calçada (máx.) | 0.9 ± 0.3 | 0.9 ± 0.3 | 0.8 ± 0.4 | -11% MELHOR | -11% MELHOR |
| Trocas de sinal na hora | 80.0 ± 0.4 | 199.6 ± 0.5 | 16.3 ± 3.6 | — | — |

## Um dia inteiro (00h-24h, semente 1)

| Semáforo | Espera média (s) | Maior espera (s) | Fila máxima | Horas paradas somadas | Pedestres: espera média | Pedestres: maior espera |
|---|---|---|---|---|---|---|
| Fixo 40/40 (atual) | 83.3 | 766 | 168 | 295 h | 15.7 s | 68 s |
| Fixo Webster (bem regulado) | 18.9 | 182 | 45 | 67 h | 12.6 s | 71 s |
| Adaptativo (novo) | 12.7 | 78 | 14 | 45 h | 12.1 s | 77 s |

Espera média por hora de chegada: ver `espera_por_hora.png`.

## Justiça para a faixa menor: com × sem

Mesmo semáforo novo, mesmo tráfego, com e sem a regra de justiça (abre a faixa menor quando o 1º carro dela espera 75 s, desde que a faixa cheia já tenha tido 30 s de verde). "Maior espera" = pior caso entre todas as sementes.

| Horário | Espera média sem → com | Maior espera geral sem → com | Maior espera na principal sem → com | Maior espera na lateral sem → com | Trocas por justiça/h |
|---|---|---|---|---|---|
| Pico da manhã (07h-08h) | 14.3 → 14.4 s | 100 → 84 s | 51 → 53 s | 100 → 84 s | 0.1 |
| Pico da tarde (17h-18h) | 26.2 → 26.3 s | 103 → 102 s | 103 → 102 s | 84 → 85 s | 0.4 |
| Madrugada (03h-04h) | 4.2 → 4.2 s | 22 → 22 s | 22 → 22 s | 22 → 22 s | 0.0 |
| Principal saturada (1320/h × 120/h) | 54.0 → 57.2 s | 222 → 244 s | 222 → 244 s | 144 → 105 s | 3.8 |

## Pedestres: regra secundária da calçada

Os carros continuam sendo a regra principal. O scan da calçada só fecha a via verde se juntar **10 pessoas** para atravessá-la, ou se alguém esperar **60 s**, e sempre depois do verde garantido dos carros (30 s). "Só quantidade" é a mesma regra sem o limite de tempo.

| Horário | Carros: espera média (sem → só quantidade → escolhida) | Pedestres: espera média | Pedestres: maior espera | Pedestres que não atravessaram | Fechamentos pela calçada/h |
|---|---|---|---|---|---|
| Pico da manhã (07h-08h) | 16.2 → 16.2 → 16.5 s | 18.1 → 18.0 → 16.5 s | 1818 → 1818 → 77 s | 0.2 → 0.2 → 0.0 | 12.5 |
| Pico da tarde (17h-18h) | 25.9 → 25.9 → 26.0 s | 13.8 → 13.8 → 13.7 s | 73 → 73 → 72 s | 0.0 → 0.0 → 0.0 | 3.4 |
| Madrugada (03h-04h) | 4.2 → 4.2 → 4.3 s | 183.2 → 183.2 → 35.8 s | 1196 → 1196 → 66 s | 0.0 → 0.0 → 0.0 | 0.9 |

## Onde o semáforo novo foi PIOR

- Pico da manhã (07h-08h): `espera_media_lateral` pior que Fixo 40/40 (atual).
- Pico da manhã (07h-08h): `espera_max_pedestre` pior que Fixo 40/40 (atual).
- Pico da manhã (07h-08h): `espera_media_principal` pior que Fixo Webster (bem regulado).
- Pico da tarde (17h-18h): `espera_media_principal` pior que Fixo 40/40 (atual).
- Madrugada (03h-04h): `espera_media_pedestre` pior que Fixo 40/40 (atual).
- Madrugada (03h-04h): `espera_max_pedestre` pior que Fixo 40/40 (atual).
- Madrugada (03h-04h): `espera_media_pedestre` pior que Fixo Webster (bem regulado).
- Madrugada (03h-04h): `espera_max_pedestre` pior que Fixo Webster (bem regulado).
