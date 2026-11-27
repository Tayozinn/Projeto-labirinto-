#!/usr/bin/env pybricks-micropython
# -*- coding: utf-8 -*-
"""
Labirinto EV3 Education (Pybricks / MicroPython)
Sensores: Ultrassônico (paredes) + Sensor de Cor apontado para baixo (fita preta)

Fluxo do projeto:
  1. APRENDER (Botão ESQUERDA):
     - Explora o labirinto inteiro (DFS) para garantir que achou o MENOR caminho.
     - Monitora o chão continuamente para detectar a célula com a FITA PRETA (fim).
     - Evita giros desnecessários (não olha para trás de onde veio e começa na
       direção atual) e se realinha pela distância da parede à frente quando possível.
     - Retorna automaticamente ao INICIO, vira para a direção inicial e salva
       a matriz de adjacência + posição da fita preta em 'labirinto.txt'.

  2. EXECUTAR (Botão DIREITA):
     - Carrega o mapa e a posição da fita preta salvos em 'labirinto.txt'.
     - Calcula o menor caminho exato com DIJKSTRA.
     - Agrupa retas seguidas em um único movimento suave até a fita preta!

  3. CALIBRAR / SENSORES (Botão CIMA / BAIXO):
     - CIMA  : Mostra na tela em tempo real a distância (mm) e a reflexão de luz (%)
               para você calibrar TAMANHO_CELULA, LIMIAR_PAREDE e LIMIAR_PRETO.
     - BAIXO : Teste mecânico: anda 1 célula e gira 360° (4x 90°) para conferir
               TAMANHO_CELULA e EIXO_RODAS (axle_track).
"""

from pybricks.hubs import EV3Brick
from pybricks.ev3devices import Motor, UltrasonicSensor, ColorSensor
from pybricks.parameters import Port, Button, Color, Stop
from pybricks.robotics import DriveBase
from pybricks.tools import wait

# ================================================================== CONFIG ===
# IMPORTANTE SOBRE O TAMANHO DA CÉLULA:
# O chassi do EV3 Education mede cerca de 150 mm x 180 mm.
# Para o robô caber e girar 90° dentro de um quadrado sem bater nas paredes,
# cada quadrado costuma ter entre 250 mm (25 cm) e 300 mm (30 cm).
# (Se "15x15" for 15 cm, o EV3 mal cabe; use o Botão BAIXO para testar 1 célula!)
LINHAS = 4
COLUNAS = 4
TAMANHO_CELULA = 250          # mm por quadrado (ex: 250 = 25cm, 300 = 30cm)

# Distância do Ultrassônico (mm):
# Se há parede na célula atual, o sensor lê ~50 a 120 mm.
# Se a célula à frente está livre, a próxima parede estará > (TAMANHO_CELULA + 50).
# Portanto ~65% de TAMANHO_CELULA separa bem "parede aqui" de "caminho livre".
LIMIAR_PAREDE = int(TAMANHO_CELULA * 0.65)

# Alinhamento automático com parede à frente (0 = desativado).
# Distância ideal (mm) entre o sensor ultrassônico e a parede quando o robô está
# bem no centro da célula. Ajuda a corrigir erro acumulado de avanço!
DIST_CENTRO_PAREDE = 0        # Ex: coloque 80 se no centro da célula o sensor lê 80mm

# Sensor de Cor (apontado para o chão) para detectar a FITA PRETA:
# Piso claro geralmente reflete 40% a 80%; fita isolante/preta reflete < 15%.
LIMIAR_PRETO = 15             # % de reflexão (abaixo disso = achou a fita preta!)

# Coordenada inicial na grade (caso o labirinto permita ir para a esquerda ou para
# trás da largada, você pode mudar INICIO para ex: (LINHAS - 1, 0)).
INICIO = (0, 0)
FIM_PADRAO = (LINHAS - 1, COLUNAS - 1)  # Usado só se não encontrar fita preta
DIRECAO_INICIAL = 1           # 0=Norte(-linha), 1=Leste(+col), 2=Sul(+linha), 3=Oeste(-col)
                              # DICA: Começando em (0,0), olhar Sul(2) ou Leste(1) aponta p/ dentro da grade!

# Medidas físicas do kit LEGO Mindstorms EV3 Education (45544):
DIAMETRO_RODA = 56.0          # Roda EV3 Education padrão = 56 mm
EIXO_RODAS = 114.0            # Distância centro-a-centro entre pneus (ajuste se girar + ou - que 90°)
PORTA_MOTOR_ESQ = Port.B
PORTA_MOTOR_DIR = Port.C

ARQUIVO = "labirinto.txt"
INF = 9999
DIRECOES = [(-1, 0), (0, 1), (1, 0), (0, -1)]  # 0=N, 1=L, 2=S, 3=O
NOMES_DIR = ["Norte", "Leste", "Sul", "Oeste"]


# =============================================== INICIALIZAÇÃO DE HARDWARE ===
ev3 = EV3Brick()


def detectar_sensores():
    """Detecta automaticamente em quais portas S1..S4 estão o Ultrassônico e o de Cor."""
    portas = [Port.S1, Port.S2, Port.S3, Port.S4]
    nomes = ["S1", "S2", "S3", "S4"]
    ultra = None
    cor = None
    porta_u, porta_c = "?", "?"

    for p, nome in zip(portas, nomes):
        if ultra is None:
            try:
                ultra = UltrasonicSensor(p)
                _ = ultra.distance()
                porta_u = nome
                continue
            except Exception:
                ultra = None
        if cor is None:
            try:
                cor = ColorSensor(p)
                _ = cor.reflection()
                porta_c = nome
                continue
            except Exception:
                cor = None

    return ultra, porta_u, cor, porta_c


motor_esq = Motor(PORTA_MOTOR_ESQ)
motor_dir = Motor(PORTA_MOTOR_DIR)
robo = DriveBase(motor_esq, motor_dir, wheel_diameter=DIAMETRO_RODA, axle_track=EIXO_RODAS)
# Velocidades suaves evitam patinar a roda e reduzem erro de giro sem giroscópio
robo.settings(straight_speed=140, straight_acceleration=120, turn_rate=75, turn_acceleration=75)

sensor_ultra, nome_porta_ultra, sensor_cor, nome_porta_cor = detectar_sensores()

# Estado global de navegação
pos = [INICIO[0], INICIO[1]]
direcao = [DIRECAO_INICIAL]
destino_encontrado = [None]   # Guardará (linha, coluna) onde a fita preta foi vista


# =================================================== MATRIZ DE ADJACÊNCIA ====
def indice(l, c):
    return l * COLUNAS + c


def posicao(i):
    return i // COLUNAS, i % COLUNAS


def criar_matriz():
    n = LINHAS * COLUNAS
    matriz = [[INF] * n for _ in range(n)]
    for i in range(n):
        matriz[i][i] = 0
    return matriz


def conectar(matriz, a, b, peso=1):
    matriz[a][b] = peso
    matriz[b][a] = peso


def conectados(matriz, a, b):
    return matriz[a][b] < INF


# ===================================================== ARQUIVO (MEMÓRIA) =====
def salvar(matriz, fim):
    fl, fc = fim if fim is not None else (-1, -1)
    with open(ARQUIVO, "w") as f:
        f.write("{} {} {} {}\n".format(LINHAS, COLUNAS, fl, fc))
        for linha in matriz:
            f.write(" ".join(str(v) for v in linha) + "\n")


def carregar():
    with open(ARQUIVO, "r") as f:
        linhas = [x.strip() for x in f.read().split("\n") if x.strip()]
    cabecalho = [int(v) for v in linhas[0].split()]
    if cabecalho[0] != LINHAS or cabecalho[1] != COLUNAS:
        raise ValueError("Dimensoes diferentes do configurado")
    fim = None
    if len(cabecalho) >= 4 and cabecalho[2] >= 0 and cabecalho[3] >= 0:
        fim = (cabecalho[2], cabecalho[3])
    matriz = [[int(v) for v in x.split()] for x in linhas[1:]]
    return matriz, fim


# ================================================= LEITURA DE SENSORES =======
def ler_distancia_mm():
    """Lê 3 amostras e retorna a MEDIANA (ignora picos falsos de 2550 mm ou ruído)."""
    if sensor_ultra is None:
        return 9999
    leituras = []
    for _ in range(3):
        wait(40)
        leituras.append(sensor_ultra.distance())
    leituras.sort()
    return leituras[1]


def livre_a_frente():
    dist = ler_distancia_mm()
    # Nota: no EV3, quando o ultrassônico encosta a <30mm da parede, ele pode ler 2550mm.
    # Se DIST_CENTRO_PAREDE estiver ajustado, evitamos encostar na parede.
    return dist > LIMIAR_PAREDE


def sobre_fita_preta():
    """Verifica se o Sensor de Cor está lendo a fita preta no chão."""
    if sensor_cor is None:
        return False
    reflexao = sensor_cor.reflection()
    if reflexao <= LIMIAR_PRETO:
        # Confirma com segunda leitura rápida para evitar falso positivo em sombra/rejunte
        wait(30)
        return sensor_cor.reflection() <= LIMIAR_PRETO or sensor_cor.color() == Color.BLACK
    return False


# ===================================================== MOVIMENTAÇÃO ==========
def virar_para(d):
    giro = (d - direcao[0]) % 4
    if giro == 0:
        return
    elif giro == 1:
        robo.turn(90)
    elif giro == 2:
        robo.turn(180)
    elif giro == 3:
        robo.turn(-90)
    wait(80)  # Pequena pausa para estabilizar o chassi após a curva
    direcao[0] = d


def ajustar_distancia_parede():
    """Opcional: se houver uma parede logo à frente e DIST_CENTRO_PAREDE > 0,
    corrige pequenos erros de distância para manter o robô centralizado na célula."""
    if DIST_CENTRO_PAREDE <= 0 or sensor_ultra is None:
        return
    dist = ler_distancia_mm()
    if 35 < dist < LIMIAR_PAREDE:
        erro = dist - DIST_CENTRO_PAREDE
        if abs(erro) > 8 and abs(erro) < 60:
            robo.straight(erro)
            wait(50)


def avancar_uma_celula(monitorar_fita=True):
    """Avança exatamente 1 célula monitorando o sensor de cor durante todo o trajeto!
    Assim, mesmo que a fita preta seja fina (ex: fita isolante no meio ou na entrada
    da célula), o robô detecta ao passar por cima dela."""
    dl, dc = DIRECOES[direcao[0]]
    nl, nc = pos[0] + dl, pos[1] + dc

    if not monitorar_fita or sensor_cor is None:
        robo.straight(TAMANHO_CELULA)
    else:
        robo.reset()
        robo.drive(130, 0)
        achou_no_caminho = False
        metade = TAMANHO_CELULA * 0.45
        while abs(robo.distance()) < TAMANHO_CELULA:
            # Se passou de 45% do movimento, já entrou na nova célula (nl, nc)
            if abs(robo.distance()) >= metade and sobre_fita_preta():
                achou_no_caminho = True
            wait(10)
        robo.stop()
        # Garante freio ativo dos motores
        motor_esq.hold()
        motor_dir.hold()
        wait(60)

        if achou_no_caminho or sobre_fita_preta():
            registrar_fita_preta(nl, nc)

    pos[0], pos[1] = nl, nc
    ajustar_distancia_parede()


def registrar_fita_preta(l, c):
    if (l, c) == INICIO:
        return  # Ignora caso haja marcação na largada
    if destino_encontrado[0] != (l, c):
        destino_encontrado[0] = (l, c)
        ev3.light.on(Color.GREEN)
        ev3.speaker.beep(1200, 150)
        wait(50)
        ev3.speaker.beep(1600, 150)
        ev3.screen.print("Fita em: ({},{})".format(l, c))


# ========================================== MODO 1: APRENDER (DFS OTIMIZADO) =
def explorar(l, c, matriz, visitado, inspecionado):
    visitado[l][c] = True

    # Checa também parado no centro da célula se está em cima da fita preta
    if sobre_fita_preta():
        registrar_fita_preta(l, c)

    livres = []
    atual_idx = indice(l, c)

    # Ordem inteligente de direções: começa pela direção em que o robô JÁ ESTÁ olhando!
    # Isso economiza dezenas de giros de 90°/180° ao longo do labirinto.
    ordem = [(direcao[0] + k) % 4 for k in (0, 1, 3, 2)]

    for d in ordem:
        dl, dc = DIRECOES[d]
        nl, nc = l + dl, c + dc
        if not (0 <= nl < LINHAS and 0 <= nc < COLUNAS):
            continue  # Fora das bordas da grade

        viz_idx = indice(nl, nc)

        # Se a relação entre (l,c) e (nl,nc) JÁ foi verificada antes (ex: viemos de lá
        # ou já olhamos pelo outro lado), não precisamos girar o robô para medir de novo!
        if inspecionado[atual_idx][viz_idx]:
            if conectados(matriz, atual_idx, viz_idx):
                livres.append(d)
            continue

        virar_para(d)
        inspecionado[atual_idx][viz_idx] = True
        inspecionado[viz_idx][atual_idx] = True

        if livre_a_frente():
            conectar(matriz, atual_idx, viz_idx)
            livres.append(d)
        else:
            ajustar_distancia_parede()

    # Visita recursivamente todos os vizinhos livres ainda não visitados
    # (Explora o labirinto completo para garantir o MENOR caminho global no Dijkstra!)
    for d in livres:
        dl, dc = DIRECOES[d]
        nl, nc = l + dl, c + dc
        if not visitado[nl][nc]:
            virar_para(d)
            avancar_uma_celula(monitorar_fita=True)
            explorar(nl, nc, matriz, visitado, inspecionado)
            # Backtracking: volta para a célula (l, c)
            virar_para((d + 2) % 4)
            avancar_uma_celula(monitorar_fita=False)


def modo_aprender():
    if sensor_ultra is None:
        ev3.speaker.beep(200, 600)
        ev3.screen.clear()
        ev3.screen.print("ERRO: Sem sensor")
        ev3.screen.print("Ultrassonico!")
        wait(2500)
        return

    pos[0], pos[1] = INICIO[0], INICIO[1]
    direcao[0] = DIRECAO_INICIAL
    destino_encontrado[0] = None

    n = LINHAS * COLUNAS
    matriz = criar_matriz()
    visitado = [[False] * COLUNAS for _ in range(LINHAS)]
    inspecionado = [[False] * n for _ in range(n)]

    ev3.light.on(Color.ORANGE)
    ev3.screen.clear()
    ev3.screen.print("Explorando...")
    ev3.screen.print("Inicio: {}".format(INICIO))

    # Ao terminar explorar(), o backtracking da DFS já traz o robô de volta ao INICIO!
    explorar(INICIO[0], INICIO[1], matriz, visitado, inspecionado)
    virar_para(DIRECAO_INICIAL)

    fim_salvo = destino_encontrado[0] if destino_encontrado[0] is not None else FIM_PADRAO
    salvar(matriz, destino_encontrado[0])

    ev3.screen.clear()
    if destino_encontrado[0] is not None:
        ev3.light.on(Color.GREEN)
        ev3.speaker.beep(1000, 200)
        wait(80)
        ev3.speaker.beep(1500, 300)
        ev3.screen.print("Mapa salvo!")
        ev3.screen.print("Fita: {}".format(destino_encontrado[0]))
    else:
        ev3.light.on(Color.YELLOW)
        ev3.speaker.beep(400, 400)
        ev3.screen.print("Mapa salvo, MAS")
        ev3.screen.print("fita nao achada!")
        ev3.screen.print("Usando {}".format(fim_salvo))

    ev3.screen.print("Aperte DIR p/ ir!")
    wait(1500)


# ================================================= DIJKSTRA O(V^2) ===========
def dijkstra(matriz, origem, destino):
    n = len(matriz)
    dist = [INF] * n
    anterior = [None] * n
    visitado = [False] * n
    dist[origem] = 0

    for _ in range(n):
        u, menor = -1, INF
        for i in range(n):
            if not visitado[i] and dist[i] < menor:
                menor, u = dist[i], i
        if u == -1 or u == destino:
            break
        visitado[u] = True
        for v in range(n):
            peso = matriz[u][v]
            if v != u and peso < INF and not visitado[v]:
                if dist[u] + peso < dist[v]:
                    dist[v] = dist[u] + peso
                    anterior[v] = u

    if dist[destino] >= INF:
        return None

    caminho = []
    atual = destino
    while atual is not None:
        caminho.append(atual)
        atual = anterior[atual]
    caminho.reverse()
    return caminho


# ========================================== MODO 2: EXECUTAR MELHOR CAMINHO ==
def comprimir_passos(caminho):
    """Agrupa células seguidas na mesma direção em um único comando (direcao, qtd_celulas).
    Exemplo: 3 células para Leste viram [(1, 3)] em vez de parar 3 vezes!"""
    segmentos = []
    for a, b in zip(caminho, caminho[1:]):
        la, ca = posicao(a)
        lb, cb = posicao(b)
        d = DIRECOES.index((lb - la, cb - ca))
        if segmentos and segmentos[-1][0] == d:
            segmentos[-1] = (d, segmentos[-1][1] + 1)
        else:
            segmentos.append((d, 1))
    return segmentos


def modo_executar():
    try:
        matriz, fim_arquivo = carregar()
    except (OSError, ValueError):
        ev3.speaker.beep(200, 500)
        ev3.screen.clear()
        ev3.screen.print("Sem mapa salvo!")
        ev3.screen.print("Use ESQ primeiro")
        wait(2000)
        return

    alvo = fim_arquivo if fim_arquivo is not None else FIM_PADRAO
    caminho = dijkstra(matriz, indice(*INICIO), indice(*alvo))

    if caminho is None:
        ev3.speaker.beep(200, 500)
        ev3.screen.clear()
        ev3.screen.print("Sem caminho ate")
        ev3.screen.print(str(alvo))
        wait(2000)
        return

    pos[0], pos[1] = INICIO[0], INICIO[1]
    direcao[0] = DIRECAO_INICIAL

    ev3.light.on(Color.GREEN)
    ev3.screen.clear()
    ev3.screen.print("Indo p/ {}".format(alvo))
    ev3.screen.print("Passos: {}".format(len(caminho) - 1))

    segmentos = comprimir_passos(caminho)
    for idx_seg, (d, qtd) in enumerate(segmentos):
        virar_para(d)
        ultimo_segmento = (idx_seg == len(segmentos) - 1)
        dist_total = qtd * TAMANHO_CELULA

        # No último trecho reto, para imediatamente ao pisar na fita preta (ou ao completar a célula)
        if ultimo_segmento and sensor_cor is not None:
            robo.reset()
            robo.drive(150, 0)
            min_dist = (qtd - 1) * TAMANHO_CELULA + (TAMANHO_CELULA * 0.4)
            while abs(robo.distance()) < dist_total:
                if abs(robo.distance()) >= min_dist and sobre_fita_preta():
                    break
                wait(10)
            robo.stop()
            motor_esq.hold()
            motor_dir.hold()
        else:
            robo.straight(dist_total)

        dl, dc = DIRECOES[d]
        pos[0] += dl * qtd
        pos[1] += dc * qtd

    ev3.speaker.beep(1200, 150)
    wait(60)
    ev3.speaker.beep(1600, 150)
    wait(60)
    ev3.speaker.beep(2000, 350)
    ev3.screen.print("CHEGOU NA FITA!")
    wait(2000)


# ========================================== MODO 3: CALIBRAÇÃO NA TELA =======
def modo_monitor_sensores():
    """Mostra leituras ao vivo na tela do EV3 para descobrir valores ideais.
    Aperte CENTRO para voltar ao menu."""
    while Button.CENTER not in ev3.buttons.pressed():
        dist = sensor_ultra.distance() if sensor_ultra else -1
        refl = sensor_cor.reflection() if sensor_cor else -1
        preto = "SIM" if sobre_fita_preta() else "NAO"

        ev3.screen.clear()
        ev3.screen.print("=== SENSORES ===")
        ev3.screen.print("Ultra({}): {}mm".format(nome_porta_ultra, dist))
        ev3.screen.print("Cor({}): {}%".format(nome_porta_cor, refl))
        ev3.screen.print("Fita preta: {}".format(preto))
        ev3.screen.print("CENTRO: voltar")
        wait(200)
    wait(400)


def modo_teste_mecanico():
    """Anda 1 célula para frente, espera 1s, volta 1 célula e gira 4x 90° (360°).
    Ideal para medir se TAMANHO_CELULA e EIXO_RODAS estão certos na pista real!"""
    ev3.screen.clear()
    ev3.screen.print("Teste 1 celula:")
    ev3.screen.print("{} mm...".format(TAMANHO_CELULA))
    robo.straight(TAMANHO_CELULA)
    ev3.speaker.beep(1000, 200)
    wait(1200)
    robo.straight(-TAMANHO_CELULA)
    wait(600)

    ev3.screen.print("Teste giro 4x90")
    for _ in range(4):
        robo.turn(90)
        wait(250)
    ev3.speaker.beep(1400, 250)
    wait(1000)


def desenhar_menu():
    ev3.screen.clear()
    ev3.screen.print("U:{} C:{} Cel:{}".format(nome_porta_ultra, nome_porta_cor, TAMANHO_CELULA))
    ev3.screen.print("ESQ : Aprender")
    ev3.screen.print("DIR : Ir p/ Fita")
    ev3.screen.print("CIMA: Ver Sensor")
    ev3.screen.print("BAIX: Testar Giro")


# ==================================================================== MAIN ===
ev3.speaker.beep(880, 150)
desenhar_menu()

while True:
    botoes = ev3.buttons.pressed()

    if Button.LEFT in botoes:
        wait(400)
        modo_aprender()
        desenhar_menu()

    elif Button.RIGHT in botoes:
        wait(400)
        modo_executar()
        desenhar_menu()

    elif Button.UP in botoes:
        wait(400)
        modo_monitor_sensores()
        desenhar_menu()

    elif Button.DOWN in botoes:
        wait(400)
        modo_teste_mecanico()
        desenhar_menu()

    wait(50)
