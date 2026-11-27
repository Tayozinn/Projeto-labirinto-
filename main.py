#!/usr/bin/env pybricks-micropython
# -*- coding: utf-8 -*-
"""
Percurso Direto do Labirinto — LEGO Mindstorms EV3 Education
Feito sob medida para a pista da mesa (4 curvas em 'S' até o fim do corredor).

Trajeto a partir da posição inicial da foto:
  1. Vai reto até antes da 1ª barreira à frente       -> Vira 90° à DIREITA
  2. Vai reto até alinhar perto da parede da direita  -> Vira 90° à ESQUERDA
  3. Sobe pelo corredor direito até a 2ª barreira     -> Vira 90° à ESQUERDA
  4. Atravessa até alinhar perto da parede esquerda   -> Vira 90° à DIREITA
  5. Sobe pelo corredor final e PARA onde acaba o caminho (ou na fita preta)!

Botões no Bloco EV3 (ajuste na hora sem precisar do PC!):
  CENTRO   -> EXECUTAR GUIADO (usa Ultrassônico nas paredes + limites de segurança)
  ESQUERDA -> EXECUTAR FIXO   (usa só distâncias medidas, caso o sensor falhe)
  DIREITA  -> TESTAR GIRO 90° (faz 1 curva p/ direita p/ conferir se deu 90° certinho)
  CIMA     -> Aumenta ângulo da curva (+2°) direto na tela
  BAIXO    -> Diminui ângulo da curva (-2°) direto na tela
"""

from pybricks.hubs import EV3Brick
from pybricks.ev3devices import Motor, UltrasonicSensor, ColorSensor
from pybricks.parameters import Port, Button, Color
from pybricks.robotics import DriveBase
from pybricks.tools import wait

# ========================================================== CONFIGURAÇÕES ====
DIAMETRO_RODA = 55.5          # Roda padrão EV3 Education (mm)
EIXO_RODAS = 114.0            # Distância entre centros dos pneus (mm)
VELOCIDADE_RETA = 140         # mm/s (suave para não derrapar na mesa plástica)
VELOCIDADE_CURVA = 65         # graus/s (evita patinar nas curvas de 90°)

# Distância do sensor Ultrassônico (mm) até a parede da frente para parar e virar.
# 110 mm (~11 cm na frente do sensor) deixa o eixo das rodas a ~16 cm da parede,
# bem centralizado no corredor de ~30 cm da mesa!
DIST_PARAR_PAREDE = 110       # mm

# Sensor de cor (opcional: se colocar fita preta no fim do caminho, ele para nela)
LIMIAR_PRETO = 15             # % de reflexão

# Medidas de cada reta da pista da foto (em milímetros):
# No modo CENTRO (Guiado), usa (dist_minima, dist_maxima) junto com o Ultrassônico.
# No modo ESQUERDA (Fixo), anda exatamente a distância nominal de cada trecho.
RETA_1_FIXA = 160             # Largada até antes da 1ª barreira (min 40, max 260)
RETA_2_FIXA = 275             # Ida até o corredor da direita    (min 160, max 330)
RETA_3_FIXA = 470             # Subida longa até a 2ª barreira   (min 320, max 620)
RETA_4_FIXA = 290             # Travessia p/ corredor esquerdo   (min 180, max 360)
RETA_5_FINAL = 460            # Reta final até acabar a parede do caminho!

# =============================================================== HARDWARE ====
ev3 = EV3Brick()
motor_esq = Motor(Port.B)
motor_dir = Motor(Port.C)
robo = DriveBase(motor_esq, motor_dir, wheel_diameter=DIAMETRO_RODA, axle_track=EIXO_RODAS)
robo.settings(
    straight_speed=VELOCIDADE_RETA,
    straight_acceleration=110,
    turn_rate=VELOCIDADE_CURVA,
    turn_acceleration=60,
)


def detectar_sensores():
    """Encontra automaticamente em quais portas S1..S4 estão os sensores."""
    portas = [(Port.S1, "S1"), (Port.S2, "S2"), (Port.S3, "S3"), (Port.S4, "S4")]
    ultra, porta_u = None, "-"
    cor, porta_c = None, "-"

    for p, nome in portas:
        if ultra is None:
            try:
                u = UltrasonicSensor(p)
                _ = u.distance()
                ultra, porta_u = u, nome
                continue
            except Exception:
                pass
        if cor is None:
            try:
                c = ColorSensor(p)
                _ = c.reflection()
                cor, porta_c = c, nome
                continue
            except Exception:
                pass

    return ultra, porta_u, cor, porta_c


sensor_ultra, porta_ultra, sensor_cor, porta_cor = detectar_sensores()
angulo_curva = 90             # Ajustável ao vivo pelos botões CIMA / BAIXO!


# ========================================================= FUNÇÕES DE APOIO ==
def frear_firme():
    robo.stop()
    motor_esq.hold()
    motor_dir.hold()
    wait(120)


def viu_fita_preta():
    if sensor_cor is None:
        return False
    if sensor_cor.reflection() <= LIMIAR_PRETO:
        wait(20)
        return sensor_cor.reflection() <= LIMIAR_PRETO or sensor_cor.color() == Color.BLACK
    return False


def avancar_ate_parede(dist_min, dist_max, dist_parede=DIST_PARAR_PAREDE):
    """Avança reto até o Ultrassônico detectar a parede à frente (com confirmação
    dupla contra ruído), respeitando dist_min e dist_max de segurança."""
    if sensor_ultra is None:
        robo.straight((dist_min + dist_max) // 2)
        wait(100)
        return

    robo.reset()
    robo.drive(VELOCIDADE_RETA, 0)
    confirmacoes = 0

    while abs(robo.distance()) < dist_max:
        percorrido = abs(robo.distance())
        if percorrido >= dist_min:
            d = sensor_ultra.distance()
            # Ignora 2550 mm (sem eco / encostado) e confirma 2 leituras seguidas
            if 30 <= d <= dist_parede:
                confirmacoes += 1
                if confirmacoes >= 2:
                    break
            else:
                confirmacoes = 0
        wait(15)

    frear_firme()


def avancar_reta_final(distancia_mm):
    """Percorre o corredor final e para exatamente onde acaba o caminho
    (ou antes, caso encontre uma fita preta no chão)."""
    robo.reset()
    robo.drive(VELOCIDADE_RETA, 0)

    while abs(robo.distance()) < distancia_mm:
        if abs(robo.distance()) > 120 and viu_fita_preta():
            break
        wait(15)

    frear_firme()


def virar_direita():
    robo.turn(angulo_curva)
    wait(120)


def virar_esquerda():
    robo.turn(-angulo_curva)
    wait(120)


# ===================================================== EXECUÇÃO DO CAMINHO ===
def executar_percurso(usar_ultrassonico=True):
    ev3.light.on(Color.ORANGE)
    ev3.screen.clear()
    modo_txt = "GUIADO (Sensor)" if usar_ultrassonico else "FIXO (Medidas)"
    ev3.screen.print(modo_txt)
    ev3.speaker.beep(880, 150)
    wait(500)  # Tempo para tirar o dedo do botão sem balançar o robô

    # 1) Sobe da largada até antes da 1ª barreira e vira à DIREITA
    ev3.screen.print("1/5 Barreira 1...")
    if usar_ultrassonico:
        avancar_ate_parede(dist_min=40, dist_max=260)
    else:
        robo.straight(RETA_1_FIXA)
        wait(100)
    virar_direita()

    # 2) Vai para a direita até alinhar no corredor direito e vira à ESQUERDA
    ev3.screen.print("2/5 Corredor Dir.")
    if usar_ultrassonico:
        avancar_ate_parede(dist_min=160, dist_max=330)
    else:
        robo.straight(RETA_2_FIXA)
        wait(100)
    virar_esquerda()

    # 3) Sobe pelo corredor direito até antes da 2ª barreira e vira à ESQUERDA
    ev3.screen.print("3/5 Subindo Dir..")
    if usar_ultrassonico:
        avancar_ate_parede(dist_min=320, dist_max=620)
    else:
        robo.straight(RETA_3_FIXA)
        wait(100)
    virar_esquerda()

    # 4) Atravessa para a esquerda até o corredor final e vira à DIREITA
    ev3.screen.print("4/5 Corredor Esq.")
    if usar_ultrassonico:
        avancar_ate_parede(dist_min=180, dist_max=360)
    else:
        robo.straight(RETA_4_FIXA)
        wait(100)
    virar_direita()

    # 5) Reta final até onde acaba a parede do caminho -> PARA!
    ev3.screen.print("5/5 Reta Final!")
    avancar_reta_final(RETA_5_FINAL)

    # Vitória!
    ev3.light.on(Color.GREEN)
    ev3.speaker.beep(1000, 140)
    wait(60)
    ev3.speaker.beep(1400, 140)
    wait(60)
    ev3.speaker.beep(1800, 350)
    ev3.screen.print("FIM DO CAMINHO!")
    wait(2000)


# ============================================================ MENU NA TELA ===
def mostrar_menu():
    dist_atual = sensor_ultra.distance() if sensor_ultra else -1
    ev3.light.on(Color.GREEN)
    ev3.screen.clear()
    ev3.screen.print("U:{}({}) C:{}".format(porta_ultra, dist_atual, porta_cor))
    ev3.screen.print("Curva 90g = {}g".format(angulo_curva))
    ev3.screen.print("CENTRO: Ir Sensor")
    ev3.screen.print("ESQ   : Ir Fixo")
    ev3.screen.print("DIR:Giro C/B:Ang")


ev3.speaker.beep(1000, 120)
mostrar_menu()

while True:
    botoes = ev3.buttons.pressed()

    if Button.CENTER in botoes:
        wait(300)
        executar_percurso(usar_ultrassonico=True)
        mostrar_menu()

    elif Button.LEFT in botoes:
        wait(300)
        executar_percurso(usar_ultrassonico=False)
        mostrar_menu()

    elif Button.RIGHT in botoes:
        # Faz 1 curva de 90° para a direita para testar e calibrar na mesa!
        wait(400)
        virar_direita()
        ev3.speaker.beep(1200, 100)
        mostrar_menu()

    elif Button.UP in botoes:
        angulo_curva += 2
        ev3.speaker.beep(1100, 60)
        mostrar_menu()
        wait(250)

    elif Button.DOWN in botoes:
        angulo_curva = max(60, angulo_curva - 2)
        ev3.speaker.beep(700, 60)
        mostrar_menu()
        wait(250)

    wait(40)
