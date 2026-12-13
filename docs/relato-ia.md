# Relato do uso de IA

Usei um assistente de IA (Claude, no VS Code) como par de programação. Minha regra: nenhuma afirmação da IA valia sem medição ou teste.

**Onde ajudou**
- Propôs separar o *controlador*, que só sugere, do *cruzamento*, que impõe a segurança. Isso permitiu provar por teste que nem um controlador defeituoso acende dois verdes.
- Sugeriu comparar também com um fixo bem regulado (Webster) e listar automaticamente onde o semáforo novo é pior.
- Mediu as minhas ideias antes de aplicá-las. Na regra dos pedestres, eu pensei em fechar o sinal "quando juntar muita gente". A medição mostrou que de madrugada nunca junta gente e um pedestre esperaria 1196 s, então a regra ganhou também um limite de tempo (60 s).
- Acelerou a animação 3D, o chat e os testes. Eu dirigi o visual e o comportamento. Quando pedi bonecos iguais a um personagem de outra marca, ela propôs bonecos originais no mesmo estilo.

**Onde errou**
1. **Executou "abrir sempre a faixa mais cheia" ao pé da letra**, sem pesar o custo de cada troca (~7 s). Ficou pior que o semáforo fixo no pico da tarde: 481 s × 104 s.
2. **A primeira regra de justiça piorou tudo:** abrir qualquer faixa com espera acima de 45 s gerou pingue-pongue, de 26 s para 546 s. Foram precisas mais duas versões.
3. **Testes com a conta errada:** um teste de justiça disparava a regra normal de troca e falhou duas vezes até os números ficarem certos.
4. **Erros visuais só vistos nas capturas de tela:** uma constante duplicada impedia a página de abrir, um prédio ficou preto, e os primeiros pedestres apareciam amontoados e de costas.

**Lição:** a IA escreve com a mesma confiança quando acerta e quando erra. O que separou uma coisa da outra foram os números e os testes.
