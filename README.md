# Percurso Labirinto EV3 — Pista da Mesa

Código direto e calibrado especificamente para o robô **LEGO Mindstorms EV3 Education** percorrer o caminho em **"S"** da pista da foto, saindo exatamente de onde está posicionado e parando no final do corredor (ou na fita preta, se houver).

## Sequência do Percurso

1. **Reta 1:** Sai da posição inicial até ~11 cm antes da **1ª barreira** → **Vira 90° à Direita**
2. **Reta 2:** Vai até alinhar no meio do **corredor da direita** → **Vira 90° à Esquerda**
3. **Reta 3:** Sobe pelo corredor direito até ~11 cm antes da **2ª barreira** → **Vira 90° à Esquerda**
4. **Reta 4:** Atravessa até alinhar no meio do **corredor da esquerda** → **Vira 90° à Direita**
5. **Reta 5:** Sobe `46 cm` até onde acabam as paredes do caminho (ou até ver fita preta) e **PARA travando as rodas**!

---

## Como Usar na Mesa (Sem precisar mexer no PC!)

| Botão no EV3 | O que faz |
|---|---|
| **CENTRO** *(Recomendado)* | **Modo Guiado pelo Sensor Ultrassônico:** Usa as paredes à frente de cada curva para alinhar sozinho + limites de distância de segurança. |
| **ESQUERDA** *(Plano B)* | **Modo 100% Fixo por Distância:** Faz o mesmo caminho só pelas medidas em milímetros da mesa (caso o sensor ultrassônico falhe). |
| **DIREITA** | **Testar Giro de 90°:** Faz 1 curva de 90° na hora para você ver se virou certinho na mesa. |
| **CIMA / BAIXO** | **Ajusta o ângulo da curva (`+2°` / `-2°`)** direto na tela do EV3! Se o robô virar um pouco menos que 90°, aperte **CIMA**; se virar demais, aperte **BAIXO**. |
