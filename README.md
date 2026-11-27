# Projeto Labirinto — LEGO Mindstorms EV3 Education

Robô autônomo em **Pybricks / MicroPython** que explora um labirinto em grade (**DFS**), detecta o destino marcado com **fita preta no chão** usando o Sensor de Cor, retorna ao início, salva o mapa em `labirinto.txt` e depois percorre diretamente o **menor caminho ótimo (Dijkstra)**.

---

## Ligações de Hardware

- **Motor Esquerdo:** `Port.B`
- **Motor Direito:** `Port.C`
- **Sensor Ultrassônico (apontado para a frente):** Qualquer porta (`S1` a `S4`) — **detectado automaticamente!**
- **Sensor de Cor (apontado para baixo, ~0.5 a 1.5 cm do chão):** Qualquer porta (`S1` a `S4`) — **detectado automaticamente!**

Logo ao abrir o programa, a primeira linha da tela do EV3 mostra as portas encontradas, por exemplo: `U:S4 C:S1 Cel:250`.

---

## Botões no Bloco EV3

| Botão | Função |
|---|---|
| **CIMA** | **Monitor de Sensores ao vivo:** Mostra a distância em `mm` e a reflexão de luz em `%` para calibrar a fita preta e as paredes. (`CENTRO` volta ao menu) |
| **BAIXO** | **Teste Mecânico (1 célula + Giro 360°):** Anda `TAMANHO_CELULA` para frente, volta e faz 4 curvas de 90° seguidas para conferir se o giro está exato. |
| **ESQUERDA** | **Modo APRENDER:** Explora o labirinto completo, grava onde está a fita preta, volta sozinho para o início e salva `labirinto.txt`. |
| **DIREITA** | **Modo EXECUTAR:** Lê `labirinto.txt`, calcula o menor caminho via **Dijkstra** e vai direto do início até parar em cima da fita preta! |

---

## Como Calibrar em 2 Minutos na Pista Real

Abra o arquivo `main.py` e ajuste apenas o topo (`CONFIG`) se necessário:

1. **Tamanho do quadrado (`TAMANHO_CELULA`) e tamanho da grade (`LINHAS`, `COLUNAS`):**
   - Meça com régua/trena a largura de 1 quadrado do labirinto em milímetros (ex: 25 cm = `250`, 30 cm = `300`, 15 cm = `150`).
   - Aperte o botão **BAIXO**: o robô deve avançar exatamente do centro de um quadrado até o centro do quadrado da frente.
2. **Giro de 90° (`EIXO_RODAS`):**
   - No mesmo teste do botão **BAIXO**, o robô fará 4 giros de 90° (uma volta completa de 360°).
   - Se ele girar **menos** que 360° (faltou virar), **aumente** `EIXO_RODAS` (ex: de `114.0` para `118.0`).
   - Se ele girar **mais** que 360° (passou do ponto), **diminua** `EIXO_RODAS` (ex: de `114.0` para `110.0`).
3. **Fita Preta (`LIMIAR_PRETO`):**
   - Aperte o botão **CIMA** e coloque o robô sobre o piso normal (costuma dar `40%` a `80%`) e depois sobre a fita preta (costuma dar `3%` a `12%`).
   - Ajuste `LIMIAR_PRETO` para um valor entre os dois (padrão: `15`).
4. **Direção Inicial (`DIRECAO_INICIAL`):**
   - Se você coloca o robô no canto `(0, 0)` olhando para a direita da matriz (coluna aumentando), use `1` (Leste). Se coloca olhando para baixo na matriz (linha aumentando), use `2` (Sul).
   - **Atenção:** No código antigo, `DIRECAO_INICIAL` era `0` (Norte = linha `-1`), o que fazia o robô começar olhando para **fora** do labirinto! Agora o padrão é `1` (Leste, para dentro da grade).
