// Motor da simulação compartilhado pelas páginas 2D (index.html) e 3D (mundo3d.html).
// Mesmas regras de semaforo/config.py.
// ---------------- Regras (iguais a semaforo/config.py) ----------------
const C = { AMARELO: 3, VERMELHO_GERAL: 2, ARRANQUE: 2, SAIDA: 2,
            VERDE_MIN: 10, VERDE_MAX: 60, FIXO: 40, SCAN_CADA: 10,
            TRAVESSIA: 12 };   // pedestre: 10 m a 0,8 m/s (idosos, crianças)
const VIAS = ["principal", "lateral"];
const outra = v => v === "principal" ? "lateral" : "principal";
const NOME = { principal: "Principal", lateral: "Lateral" };

// Regras do semáforo inteligente que o usuário pode ajustar (a página passa o próprio objeto,
// então mudar um valor vale na hora). Valores padrão = os usados no relatório.
//   scanCada       - de quantos em quantos segundos de verde o semáforo escaneia as faixas
//   justica        - liga/desliga a regra de justiça
//   esperaMax      - JUSTIÇA: se o 1º carro da faixa MENOR espera isso (s), ela abre,
//                    mesmo que a faixa maior continue cheia
//   verdeGarantido - ...mas só depois de a faixa cheia ter tido esse tempo de verde (s).
//                    Sem isso, no pico as duas faixas "passam do limite" e o sinal vira
//                    pingue-pongue de 10 s, perdendo ~7 s a cada troca (medido: piora tudo).
//   pesoEspera     - quanto cada segundo de espera vale na pontuação (0,1 = 10 s valem 1 carro)
//   pedestres          - liga a regra SECUNDÁRIA da calçada (os carros continuam mandando)
//   limitePedestres    - fecha a via verde se juntar essa quantidade de gente para atravessá-la
//   esperaMaxPedestre  - ...ou se o 1º pedestre esperar isso (s) — de madrugada nunca junta gente
const REGRAS_PADRAO = { scanCada: C.SCAN_CADA, justica: true, esperaMax: 75, verdeGarantido: 30, pesoEspera: 0.1,
                        pedestres: true, limitePedestres: 10, esperaMaxPedestre: 60 };   // = semaforo/controladores.py

// Gerador aleatório com semente: os dois semáforos recebem o MESMO tráfego.
function mulberry32(a) {
  return function () {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
function poisson(lambda, rnd) {
  const L = Math.exp(-lambda); let k = 0, p = 1;
  do { k++; p *= rnd(); } while (p > L);
  return k - 1;
}

// ---------------- Motor da simulação (1 passo = 1 segundo) ----------------
class Motor {
  constructor(tipo, regras = { ...REGRAS_PADRAO }) {
    this.tipo = tipo;                       // "scan" ou "fixo"
    this.regras = regras;
    this.t = 0;
    this.fila = { principal: [], lateral: [] };
    // Começa tudo em vermelho; o primeiro scan escolhe qual faixa abre primeiro.
    this.fase = "vermelho"; this.via = null; this.proxima = null; this.tFase = 0;
    this.proxSaida = 0;
    this.esperas = []; this.maiorEspera = 0; this.maiorFila = 0; this.trocas = 0;
    this.pedidoScan = false;
    // calçadas: pedestres esperando para ATRAVESSAR cada via
    this.calcadas = { principal: [], lateral: [] };
    this.travessiaAte = 0; this.viaTravessia = null;   // há pedestre na faixa até este instante
    this.fechando = false; this.pendente = null;         // troca pedida esperando a travessia acabar
    this.esperasPed = []; this.maiorEsperaPed = 0; this.trocasCalcada = 0;
  }
  esperaPrimeiro(via) { const f = this.fila[via]; return f.length ? this.t - f[0].chegada : 0; }
  esperaPedestre(via) { const c = this.calcadas[via]; return c.length ? this.t - c[0].chegada : 0; }
  // pedestre só atravessa a via que está fechada, enquanto a outra está verde
  // Só começa a atravessar com a via fechada e a outra verde, se a troca ainda não foi pedida
  // ("não inicie"); com carro esperando na via atravessada, precisa caber antes do verde máximo.
  pedestrePodeAtravessar(via) {
    if (!(this.fase === "verde" && this.via === outra(via) && !this.fechando)) return false;
    return this.fila[via].length === 0 || this.tFase + C.TRAVESSIA <= C.VERDE_MAX;
  }
  pedestreNaFaixa() { return this.t < this.travessiaAte; }
  pontuacao(via) { return this.fila[via].length + this.esperaPrimeiro(via) * this.regras.pesoEspera; }
  leitura() {
    const l = {};
    for (const via of VIAS) l[via] = { fila: this.fila[via].length, espera: this.esperaPrimeiro(via), pont: this.pontuacao(via),
                                       pedestres: this.calcadas[via].length, esperaPed: this.esperaPedestre(via) };
    return l;
  }
  luz(via) {
    if (this.fase === "vermelho") return "vermelho";
    if (via !== this.via) return "vermelho";
    return this.fase; // verde ou amarelo
  }

  // Decide MANTER/TROCAR. As travas de segurança (mínimo/máximo) valem para todos.
  decidir() {
    const v = this.via, o = outra(v);
    const filaO = this.fila[o].length;
    if (this.tFase < C.VERDE_MIN) return { trocar: false };                       // verde mínimo
    if (this.tFase >= C.VERDE_MAX && filaO > 0) return { trocar: true, forcado: true }; // ninguém espera p/ sempre
    if (this.tipo === "fixo") return { trocar: this.tFase >= C.FIXO };

    // CALÇADA (regra secundária): muita gente — ou alguém há muito tempo — esperando para
    // atravessar a via verde. Os carros mandam: só depois do verde garantido deles.
    const r = this.regras, nPed = this.calcadas[v].length;
    if (r.pedestres && nPed > 0 && (nPed >= r.limitePedestres || this.esperaPedestre(v) >= r.esperaMaxPedestre) &&
        this.tFase >= r.verdeGarantido) {
      return { trocar: true, scan: { leitura: this.leitura(), verde: v, abre: o, trocar: true, motivo: "calcada" } };
    }

    // JUSTIÇA: o 1º carro da faixa menor já esperou demais -> abre para ele.
    // Vigiado a cada segundo (é só um cronômetro), não só nos scans.
    if (r.justica && filaO > 0 && this.esperaPrimeiro(o) >= r.esperaMax &&
        this.pontuacao(o) <= this.pontuacao(v) && this.tFase >= r.verdeGarantido) {
      return { trocar: true, scan: { leitura: this.leitura(), verde: v, abre: o, trocar: true, motivo: "justica" } };
    }

    // Semáforo novo: escaneia as faixas e abre a mais cheia.
    if (filaO === 0) return { trocar: false };
    const verdeVazia = this.fila[v].length === 0;
    const hora = (this.tFase - C.VERDE_MIN) % Math.max(1, Math.round(this.regras.scanCada)) === 0;
    if (!verdeVazia && !hora && !this.pedidoScan) return { trocar: false };
    this.pedidoScan = false;
    const leitura = this.leitura();
    // Abre a outra faixa se a verde esvaziou ou se a outra está CLARAMENTE mais cheia
    // (mais que o dobro + 4). A folga evita trocar à toa: cada troca perde ~7 s.
    const trocar = verdeVazia || leitura[o].pont > 2 * leitura[v].pont + 4;
    return { trocar, scan: { leitura, verde: v, abre: trocar ? o : v, trocar, motivo: verdeVazia ? "vazia" : "scan" } };
  }

  passo(chegadas, pedestres = []) {
    const ev = { saidas: [], pedSaidas: [], scan: null, forcado: false };
    for (const c of chegadas) this.fila[c.via].push({ ...c, chegada: this.t });
    // pedestres chegam à calçada; quem pode, atravessa (igual a semaforo/cruzamento.py)
    for (const p of pedestres) this.calcadas[p.via].push({ ...p, chegada: this.t });
    for (const via of VIAS) {
      if (!this.pedestrePodeAtravessar(via) || !this.calcadas[via].length) continue;
      this.travessiaAte = Math.max(this.travessiaAte, this.t + C.TRAVESSIA); this.viaTravessia = via;
      while (this.calcadas[via].length) {
        const p = this.calcadas[via].shift(), w = this.t - p.chegada;
        this.esperasPed.push(w); this.maiorEsperaPed = Math.max(this.maiorEsperaPed, w);
        ev.pedSaidas.push(p);
      }
    }

    if (this.via === null && !this.proxima) {          // primeira decisão do dia
      if (this.tipo === "fixo") this.proxima = "principal";
      else {
        const leitura = this.leitura();
        this.proxima = leitura.lateral.pont > leitura.principal.pont ? "lateral" : "principal";
        ev.scan = { leitura, verde: null, abre: this.proxima, trocar: true, motivo: "inicio" };
      }
    }

    if (this.fase === "verde") {
      const d = this.fechando ? this.pendente : this.decidir();
      if (!this.fechando && d.scan) ev.scan = d.scan;
      if (d.trocar) {
        if (this.t + 1 < this.travessiaAte) {          // tem pedestre na faixa: segura o verde
          if (!this.fechando) ev.aguardandoTravessia = true;
          this.fechando = true; this.pendente = d;
        } else {
          this.fase = "amarelo"; this.tFase = 0; this.trocas++; ev.forcado = !!d.forcado;
          this.fechando = false; this.pendente = null;
          if (d.scan && d.scan.motivo === "justica") this.trocasJustica = (this.trocasJustica || 0) + 1;
          if (d.scan && d.scan.motivo === "calcada") this.trocasCalcada++;
        }
      }
    }
    if (this.fase === "verde" && this.tFase >= C.ARRANQUE && this.t >= this.proxSaida) {
      const f = this.fila[this.via];
      if (f.length) {
        const car = f.shift(); car.saida = this.t;
        const w = this.t - car.chegada;
        this.esperas.push(w);
        this.maiorEspera = Math.max(this.maiorEspera, w);
        ev.saidas.push(car);
        this.proxSaida = this.t + C.SAIDA;
      }
    }
    for (const via of VIAS) {
      this.maiorFila = Math.max(this.maiorFila, this.fila[via].length);
      this.maiorEspera = Math.max(this.maiorEspera, this.esperaPrimeiro(via));
      this.maiorEsperaPed = Math.max(this.maiorEsperaPed, this.esperaPedestre(via));
    }

    this.tFase++;
    if (this.fase === "amarelo" && this.tFase >= C.AMARELO) { this.fase = "vermelho"; this.tFase = 0; }
    else if (this.fase === "vermelho" && this.tFase >= C.VERMELHO_GERAL) {
      this.fase = "verde"; this.via = this.proxima || outra(this.via); this.proxima = null;
      this.tFase = 0; this.proxSaida = 0;
    }
    this.t++;
    return ev;
  }
  esperaMediaPed() {
    let soma = 0, n = 0;
    for (const w of this.esperasPed) { soma += w; n++; }
    for (const via of VIAS) for (const p of this.calcadas[via]) { soma += this.t - p.chegada; n++; }
    return n ? soma / n : 0;
  }
  // Espera média contando também quem ainda está na fila (comparação honesta).
  esperaMedia() {
    let soma = 0, n = 0;
    for (const w of this.esperas) { soma += w; n++; }
    for (const via of VIAS) for (const c of this.fila[via]) { soma += this.t - c.chegada; n++; }
    return n ? soma / n : 0;
  }
  atendidos() { return this.esperas.length; }
}

