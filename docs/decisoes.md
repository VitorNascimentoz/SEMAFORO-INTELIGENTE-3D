# Decisões do projeto

## 1. Como entendi o problema e o que decidi não resolver

A prefeitura quer saber se um semáforo que **observa as filas** reduz o tempo que as pessoas ficam **paradas**, sem abrir mão da segurança. Para cada carro, medi a **espera desde que chega à fila até cruzar a linha de parada**, incluindo a arrancada. Para cada pedestre, medi o tempo na calçada até poder começar a atravessar.

A comparação só é justa se todos os semáforos enfrentarem o mesmo tráfego. Por isso, carros e pedestres são gerados a partir de uma semente, e todos os semáforos recebem exatamente os mesmos.

**Fora do escopo:**
- conversões;
- vários cruzamentos coordenados;
- veículos de emergência;
- falhas de sensor;
- a física da fila na simulação (sai 1 carro a cada 2 s, após 2 s de arrancada);
- transbordo para o cruzamento anterior;
- semáforo próprio para pedestres (eles seguem o verde da via paralela).

## 2. Caminhos considerados e escolhas

| Caminho | Decisão | Por quê |
|---|---|---|
| **Fixo bem regulado (Webster)** | 2ª comparação | É o que se faria sem sensores. Separa o ganho de "ajustar o tempo" do ganho de observar as filas. |
| **Aprendizado por reforço** (Aula 14) | Não escolhido | Exige treino, é difícil provar a segurança e de explicar ao público. A regra escolhida já supera o Webster. |
| **"Abrir sempre a faixa mais cheia"** | Medido e **descartado** | Troca demais, e cada troca perde ~7 s. No pico da tarde ficou pior que o fixo: **481 s × 104 s**. |
| **Regra de pressão com folga** | **Escolhido** | Pressão = carros na fila + espera do 1º ÷ 10. Troca quando a outra faixa passa do **dobro + 4**, ou quando a faixa verde esvazia. |
| **Justiça para a faixa menor** | **Escolhido, após 3 versões** | Sem ela, a lateral chegou a esperar 144 s com a principal saturada. V1 (qualquer faixa, 45 s) virou pingue-pongue: pico da tarde de 26 s para **546 s**. V2 (só a faixa menor): 364 s. V3 acrescenta **30 s de verde garantido** para a faixa cheia. A grade de testes apontou **75 s / 30 s**. |
| **Calçada: regra secundária para pedestres** | **Escolhido** | Os carros continuam mandando. O scan também conta quem espera para atravessar a via verde: com **10 pessoas, ou alguém há 60 s**, ela fecha, sempre depois do verde garantido. Sem a regra, o novo segurava o verde quando não havia carro do outro lado, e um pedestre esperou **1818 s**. A versão **só por quantidade** não resolve: de madrugada nunca juntam 10 pessoas (1196 s de espera). |
| **Tempo de travessia** | **Escolhido** | A travessia leva **12 s** (10 m a 0,8 m/s, ritmo de idosos e crianças). Enquanto há alguém na faixa, o cruzamento **não deixa terminar o verde paralelo**. Quando a troca já foi pedida, vale o **"não inicie a travessia"**. Com carro esperando, a travessia precisa caber antes do verde máximo, que pode atrasar no máximo 12 s. |
| **Segurança por construção** | **Escolhido** | O controlador só *sugere*. Quem acende as luzes é o cruzamento, que obriga amarelo (3 s), vermelho geral (2 s), verde de 10 a 60 s e a trava da travessia. Nem um controlador com defeito acende dois verdes ou pega um pedestre no meio da rua. |
| **Chat por regras** × modelo de linguagem | Regras, no terminal | Roda offline e de graça, os números saem direto da simulação e é testável. Sem Telegram, para não depender de conta, internet ou token. |
| **Animação web 3D** (Three.js, offline) | Escolhida | Mais clara para uma reunião pública. É uma maquete em cores pastel com ciclo do dia, com o scan, a decisão e a comparação com o fixo ao vivo. Os carros são clássicos low-poly e os pedestres são bonecos estilo vinil, modelos **originais**, sem copiar personagens ou carros de marcas. O gestor ajusta na tela as regras (scan, justiça, calçada) e o layout do HUD. Há uma versão 2D de reserva. |

## 3. Como medi se funciona

- **Experimento** (`python -m semaforo.experimento`): 3 horários × 10 sementes e um dia inteiro, com carros e pedestres. Inclui também a comparação com e sem a regra da calçada. O relatório lista **automaticamente onde o novo é pior**.
- **Justiça e caminhos descartados:** medidos só com carros, num cenário saturado (`python -m semaforo.alternativas`), sempre com as mesmas sementes.
- **162 testes automáticos:**
  - nunca dois verdes, verde mínimo e máximo e transições corretas, inclusive com controladores defeituosos;
  - ninguém pego no meio da faixa;
  - nenhuma via e nenhum pedestre esperando para sempre;
  - medição da espera;
  - justiça e calçada;
  - alternativas descartadas continuam piores;
  - chat.

Espera média em segundos (10 sementes; o dia usa a semente 1), com pedestres e travessia de 12 s:

| | Fixo 40/40 | Webster | **Novo** | Pedestres: média novo × fixo | Pedestres: maior espera novo × fixo |
|---|---|---|---|---|---|
| Pico da manhã | 394,3 | 18,6 | **16,5** (−96%) | 16,5 × 16,3 | 77 × 68 |
| Pico da tarde | 78,2 | 33,8 | **26,0** (−67%) | 13,7 × 17,6 | 72 × 71 |
| Madrugada | 16,9 | 8,6 | **4,3** (−75%) | 35,8 × 14,7 | 66 × 47 |
| Dia inteiro | 83,3 | 18,9 | **12,7** (−85%) | 12,1 × 15,7 | 77 × 68 |

No dia inteiro, o tempo parado somado dos motoristas cai de **295 h para 45 h**.

**Onde o novo é pior:**
- **Por via:** a lateral espera +15% no pico da manhã e a principal +12% no pico da tarde, em relação ao fixo 40/40. O novo tira tempo da via vazia para esvaziar a cheia, e no total de cada horário ele ganha.
- **Pedestres:** a maior espera de um pedestre é um pouco maior no novo (77 s × 68 s no pico da manhã). De madrugada, a espera média deles é bem maior (36 s × 15 s), porque o fixo abre a cada 40 s de qualquer jeito.

**Custo das regras:**
- **Justiça e calçada:** quase nenhum para os carros nos horários normais.
- **Tempo de travessia:** é o que mais pesa. No pico da manhã, a espera média dos carros no novo passou de 14,4 s para 16,5 s, porque às vezes o verde espera alguém terminar de atravessar.

**Cenário saturado:** a justiça derruba a pior espera da lateral de 144 s para 105 s. Em troca, a média sobe de 54 s para 57 s.

## 4. Limites e o que faria com mais tempo

- **Limites:**
  - um único cruzamento, com tráfego sintético e sensores perfeitos;
  - fila "pontual";
  - parâmetros (dobro + 4, 75 s / 30 s, 10 pessoas / 60 s, 12 s de travessia) ajustados nos mesmos cenários em que foram avaliados, o que dá risco de sobreajuste;
  - a animação usa uma cópia da regra em JavaScript (`web/motor.js`), ou seja, lógica duplicada.
- **Pedestres num projeto real.** Já resolvido aqui: ninguém fica esquecido (de 1818 s para no máximo 77 s) e ninguém é pego no meio da faixa. O que ainda falta para um cruzamento de verdade:
  - **tolerância:** o padrão de 60 s prioriza os carros, como decidido, mas pedestres reais costumam atravessar no vermelho após ~30–40 s. O valor é ajustável na tela;
  - **detecção:** o scan da calçada é perfeito na simulação; na rua exigiria câmera ou botoeira, que podem falhar;
  - **espera por pessoa:** medimos carros e pedestres separadamente; um ônibus com 40 passageiros ainda conta como 1 carro.
- **Com mais tempo:**
  - validar os parâmetros em cenários separados;
  - semáforo próprio para pedestres, com contagem regressiva;
  - aprendizado por reforço atrás da mesma trava de segurança;
  - modo de segurança para falha de sensor (voltar ao fixo);
  - coordenação entre cruzamentos;
  - gerar a lógica da animação a partir do Python.
