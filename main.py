"""Procurando o Tesouro: jogo 3D feito com PyOpenGL, GLUT e OpenCV."""

import math
import os
import random
import sys

import cv2
from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *


os.chdir(os.path.dirname(os.path.abspath(__file__)))

LINHAS = 6
COLUNAS = 6
TOTAL_JOGADAS = 36
ESPACO_CASAS = 1.48
TAMANHO_CASA = 1.38
ALTURA_CASA = 0.24

DIFICULDADES = [
    {"nome": "FACIL",   "diamantes": 33, "detector": 1, "desabamento": 1, "aranhas": 1},
    {"nome": "NORMAL",  "diamantes": 30, "detector": 2, "desabamento": 2, "aranhas": 2},
    {"nome": "DIFICIL", "diamantes": 27, "detector": 3, "desabamento": 3, "aranhas": 3},
]
DIFICULDADE_ATUAL = 1

CORES_JOGADORES = [
    (0.18, 0.82, 0.96),
    (1.00, 0.43, 0.25),
    (0.52, 0.91, 0.38),
    (0.83, 0.52, 1.00),
]
CANTOS_CASA = [(-0.42, -0.42), (0.42, 0.42), (-0.42, 0.42), (0.42, -0.42)]

LARGURA = 1100
ALTURA  = 760

ESTADO        = "menu"
NUM_JOGADORES = 2
DISTANCIA_CAMERA = 16.5
AZIMUTE_CAMERA   = 35.0

textura_rocha     = 0
quadric           = None
estrelas_fracas   = []
estrelas_brilhantes = []

nomes         = ["J1", "J2", "J3", "J4"]
campo_ativo   = 0
mina          = []
posicoes      = []
pontuacoes    = []
armadilha_pendente = []
jogadas       = 0
ultima_mensagem = "Escolha o numero de jogadores e comece a partida."

cursor_pos    = (0, 0)
posicao_escolhida = False


# ---------------------------------------------------------------------------
# LOGICA DA MINA
# ---------------------------------------------------------------------------

#logica
def criar_mina():
    config = DIFICULDADES[DIFICULDADE_ATUAL]
    itens = [{"tipo": "diamante", "quilates": random.randint(1, 10)}
             for _ in range(config["diamantes"])]
    itens += [{"tipo": "detector"} for _ in range(config["detector"])]
    itens += [{"tipo": "desabamento"} for _ in range(config["desabamento"])]
    itens += [{"tipo": "aranhas"} for _ in range(config["aranhas"])]
    random.shuffle(itens)

    casas = []
    idx = 0
    for _ in range(LINHAS):
        linha = []
        for _ in range(COLUNAS):
            item = dict(itens[idx])
            item["revelado"]  = False
            item["visitantes"] = []
            linha.append(item)
            idx += 1
        casas.append(linha)
    return casas

#logica individual daquela partida
def preparar_partida():
    global mina, posicoes, pontuacoes, armadilha_pendente, jogadas, ultima_mensagem
    global cursor_pos, posicao_escolhida
    mina              = criar_mina()
    posicoes          = [None] * NUM_JOGADORES
    pontuacoes        = [0]   * NUM_JOGADORES
    armadilha_pendente = [None] * NUM_JOGADORES
    jogadas           = 0
    cursor_pos        = (0, 0)
    posicao_escolhida = False
    ultima_mensagem   = f"{nomes[0]}: use WASD para mover o cursor e ENTER para entrar."


def nome_jogador(idx):
    return nomes[idx] if idx < NUM_JOGADORES else f"J{idx+1}"


def revelar_casa(linha, coluna, jogador):
    """Revela a casa e aplica seu efeito apenas na primeira visita."""
    global ultima_mensagem
    casa = mina[linha][coluna]
    if jogador not in casa["visitantes"]:
        casa["visitantes"].append(jogador)

    if casa["revelado"]:
        ultima_mensagem = f"{nome_jogador(jogador)}: quadro ja explorado."
        return

    casa["revelado"] = True
    tipo = casa["tipo"]
    nome = nome_jogador(jogador)

    if tipo == "diamante":
        v = casa["quilates"]
        pontuacoes[jogador] += v
        ultima_mensagem = f"{nome} encontrou um diamante de {v} quilates!"

    elif tipo == "detector":
        pontuacoes[jogador] += 3
        for outro in range(NUM_JOGADORES):
            if outro != jogador:
                pontuacoes[outro] = max(0, pontuacoes[outro] - 3)
        ultima_mensagem = f"DETECTOR: {nome} +3 quilates; rivais -3."

    elif tipo == "desabamento":
        armadilha_pendente[jogador] = "desabamento"
        ultima_mensagem = f"DESABAMENTO: {nome} perde 7 quilates ao sair!"

    else:  # aranhas
        armadilha_pendente[jogador] = "aranhas"
        ultima_mensagem = f"NINHO DE ARANHAS: {nome} perde 5 quilates ao sair!"


def jogador_atual():
    return jogadas % NUM_JOGADORES


def _aplicar_armadilha_pendente(jogador):
    global ultima_mensagem
    arm = armadilha_pendente[jogador]
    if arm == "desabamento":
        pontuacoes[jogador] = max(0, pontuacoes[jogador] - 7)
        armadilha_pendente[jogador] = None
        ultima_mensagem = f"{nome_jogador(jogador)} saiu do desabamento (-7). " + ultima_mensagem
    elif arm == "aranhas":
        pontuacoes[jogador] = max(0, pontuacoes[jogador] - 5)
        armadilha_pendente[jogador] = None
        ultima_mensagem = f"{nome_jogador(jogador)} escapou das aranhas (-5). " + ultima_mensagem


def fazer_jogada(direcao):
    """Move o jogador atual numa direcao (linha, coluna)."""
    global jogadas, ESTADO, ultima_mensagem
    if ESTADO != "jogo" or jogadas >= TOTAL_JOGADAS:
        return

    jog = jogador_atual()
    pos = posicoes[jog]
    if pos is None:
        return   # nao deveria chegar aqui depois da escolha de posicao

    destino = (pos[0] + direcao[0], pos[1] + direcao[1])
    if not (0 <= destino[0] < LINHAS and 0 <= destino[1] < COLUNAS):
        return

    # aplica armadilha pendente ao sair da casa
    if armadilha_pendente[jog]:
        _aplicar_armadilha_pendente(jog)

    posicoes[jog] = destino
    revelar_casa(destino[0], destino[1], jog)
    jogadas += 1

    if jogadas == TOTAL_JOGADAS:
        ESTADO = "fim"
        ultima_mensagem = "Fim das jogadas! Confira o ranking."
    glutPostRedisplay()


def confirmar_posicao_inicial():
    """Confirma a posicao escolhida pelo jogador atual antes do inicio."""
    global ESTADO, jogadas, ultima_mensagem, cursor_pos, posicao_escolhida

    jog = jogador_atual()
    linha, coluna = cursor_pos

    # Verifica se a casa ja foi escolhida por outro jogador
    for outro in range(NUM_JOGADORES):
        if outro != jog and posicoes[outro] == (linha, coluna):
            ultima_mensagem = "Essa casa ja esta ocupada. Escolha outra."
            glutPostRedisplay()
            return

    posicoes[jog] = (linha, coluna)
    revelar_casa(linha, coluna, jog)
    jogadas += 1

    # Verifica se todos os jogadores ja escolheram
    if all(p is not None for p in posicoes[:NUM_JOGADORES]):
        ESTADO = "jogo"
        ultima_mensagem = f"{nome_jogador(jogador_atual())}: use WASD para mover."
    else:
        # Proximo jogador escolhe
        prox = jogador_atual()
        cursor_pos = (0, 0)
        ultima_mensagem = f"{nome_jogador(prox)}: escolha sua casa inicial (WASD + ENTER)."

    glutPostRedisplay()


# ---------------------------------------------------------------------------
# TEXTURA E CENARIO
# ---------------------------------------------------------------------------

def carregar_textura():
    """Carrega a textura de rocha com OpenCV e envia para o OpenGL (Aula 20)."""
    global textura_rocha
    imagem = cv2.imread("texturas/rocha.png")
    imagem = cv2.cvtColor(imagem, cv2.COLOR_BGR2RGB)
    imagem = cv2.flip(imagem, 0)
    h, w, _ = imagem.shape
    textura_rocha = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, textura_rocha)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, w, h, 0, GL_RGB, GL_UNSIGNED_BYTE, imagem.tobytes())


# joga aleatoriamente
def gerar_estrelas():
    rng = random.Random(7)
    for i in range(900):
        raio  = rng.uniform(32.0, 72.0)
        theta = rng.uniform(0.0, 2.0 * math.pi)
        ze    = rng.uniform(-1.0, 1.0)
        xy    = math.sqrt(max(0.0, 1.0 - ze * ze))
        p = (raio * xy * math.cos(theta), raio * ze, raio * xy * math.sin(theta))
        (estrelas_brilhantes if i % 5 == 0 else estrelas_fracas).append(p)

#desenha a estrelinha
def desenhar_estrelas():
    glDisable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)
    glPointSize(1.5)
    glColor3f(0.75, 0.80, 0.92)
    glBegin(GL_POINTS)
    for x, y, z in estrelas_fracas:
        glVertex3f(x, y, z)
    glEnd()
    glPointSize(2.6)
    glBegin(GL_POINTS)
    for i, (x, y, z) in enumerate(estrelas_brilhantes):
        if i % 3 == 0:   glColor3f(0.72, 0.86, 1.0)
        elif i % 3 == 1: glColor3f(1.0, 0.94, 0.76)
        else:             glColor3f(1.0, 1.0, 1.0)
        glVertex3f(x, y, z)
    glEnd()
    glEnable(GL_LIGHTING)


def desenhar_espaco():
    desenhar_estrelas()

    # Sol
    glPushMatrix()
    glTranslatef(-11.0, -3.2, -13.0)
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.68, 0.35, 0.05, 1.0))
    glColor3f(1.0, 0.72, 0.22)
    glutSolidSphere(1.45, 24, 18)
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.0, 0.0, 0.0, 1.0))
    glPopMatrix()

    # Planeta com aneis
    glPushMatrix()
    glTranslatef(5.0, -4.0, -14.5)
    glColor3f(0.86, 0.70, 0.45)
    glutSolidSphere(1.15, 24, 18)
    glRotatef(68.0, 1.0, 0.25, 0.0)
    glScalef(1.0, 1.0, 0.14)
    glColor3f(0.74, 0.64, 0.48)
    glutSolidTorus(0.18, 1.85, 10, 32)
    glPopMatrix()

    # Planetoide rochoso texturizado
    glPushMatrix()
    glTranslatef(-10.5, -4.5, 4.5)
    glRotatef(90.0, 0.0, 1.0, 0.0)
    glRotatef(15.0, 1.0, 0.0, 0.0)
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, textura_rocha)
    glColor3f(0.78, 0.80, 0.86)
    gluSphere(quadric, 1.20, 24, 18)
    glDisable(GL_TEXTURE_2D)
    glPopMatrix()

    # Planeta azul com lua
    glPushMatrix()
    glTranslatef(6.0, -4.5, 14.0)
    glColor3f(0.28, 0.56, 0.90)
    glutSolidSphere(1.05, 24, 18)
    glTranslatef(1.85, 0.35, 0.40)
    glColor3f(0.78, 0.80, 0.84)
    glutSolidSphere(0.28, 16, 12)
    glPopMatrix()

    # Asteroides
    glColor3f(0.42, 0.44, 0.50)
    for x, y, z, e in [(-6.8,-0.6,2.2,0.34),(6.8,-0.5,-2.0,0.30),(-2.5,-0.8,-8.2,0.36),(5.5,-0.7,4.5,0.28)]:
        glPushMatrix()
        glTranslatef(x, y, z)
        glRotatef(x * 25.0, 0.3, 1.0, 0.2)
        glScalef(e, e * 0.8, e * 1.1)
        glutSolidIcosahedron()
        glPopMatrix()


# ---------------------------------------------------------------------------
# TABULEIRO E ITENS
# ---------------------------------------------------------------------------

def centro_da_casa(linha, coluna):
    x = (coluna - (COLUNAS - 1) / 2.0) * ESPACO_CASAS
    z = (linha  - (LINHAS  - 1) / 2.0) * ESPACO_CASAS
    return x, z


def desenhar_tabuleiro():
    glDisable(GL_TEXTURE_2D)
    glColor3f(0.11, 0.12, 0.17)
    glPushMatrix()
    glTranslatef(0.0, -0.02, 0.0)
    glScalef(9.35, 0.34, 9.35)
    glutSolidCube(1.0)
    glPopMatrix()

    for linha in range(LINHAS):
        for coluna in range(COLUNAS):
            x, z = centro_da_casa(linha, coluna)
            par  = (linha + coluna) % 2 == 0

            glPushMatrix()
            glTranslatef(x, 0.10, z)
            glScalef(TAMANHO_CASA, ALTURA_CASA, TAMANHO_CASA)
            glColor3f(0.32 if par else 0.24, 0.36 if par else 0.27, 0.44 if par else 0.35)
            glutSolidCube(1.0)
            glPopMatrix()

            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, textura_rocha)
            glColor3f(0.76 if par else 0.58, 0.80 if par else 0.62, 0.88 if par else 0.70)
            y = 0.10 + ALTURA_CASA * 0.5 + 0.006
            m = TAMANHO_CASA * 0.48
            glNormal3f(0.0, 1.0, 0.0)
            glBegin(GL_QUADS)
            glTexCoord2f(0.0, 0.0); glVertex3f(x-m, y, z-m)
            glTexCoord2f(0.0, 1.0); glVertex3f(x-m, y, z+m)
            glTexCoord2f(1.0, 1.0); glVertex3f(x+m, y, z+m)
            glTexCoord2f(1.0, 0.0); glVertex3f(x+m, y, z-m)
            glEnd()
            glDisable(GL_TEXTURE_2D)


#destaca a borda da casa selecionada
def desenhar_cursor_selecao():
    linha, coluna = cursor_pos
    x, z = centro_da_casa(linha, coluna)
    y    = 0.10 + ALTURA_CASA * 0.5 + 0.012
    m    = TAMANHO_CASA * 0.49

    glDisable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)
    glLineWidth(2.5)

    jog = jogador_atual()
    glColor3f(*CORES_JOGADORES[jog])
    glBegin(GL_LINE_LOOP)
    glVertex3f(x-m, y, z-m)
    glVertex3f(x+m, y, z-m)
    glVertex3f(x+m, y, z+m)
    glVertex3f(x-m, y, z+m)
    glEnd()
    glLineWidth(1.0)
    glEnable(GL_LIGHTING)

#texto escreve no cenario
def texto_no_mundo(x, y, z, texto, cor=(1.0, 1.0, 1.0)):
    glDisable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)
    glColor3f(*cor)
    glRasterPos3f(x, y, z)
    for c in texto:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, ord(c))
    glEnable(GL_LIGHTING)


def desenhar_item(casa, x, z):
    tipo = casa["tipo"]
    glPushMatrix()

    if tipo == "diamante":
        glTranslatef(x, 0.48, z)
        glRotatef(25.0, 0.0, 1.0, 0.0)
        glScalef(0.18, 0.24, 0.18)
        glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.04, 0.22, 0.28, 1.0))
        glColor3f(0.18, 0.86, 1.0)
        glutSolidOctahedron()
        glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.0, 0.0, 0.0, 1.0))
        rotulo = f"+{casa['quilates']}"
        cor_r  = (0.48, 0.92, 1.0)

    elif tipo == "detector":
        glTranslatef(x, 0.42, z)
        glScalef(0.22, 0.22, 0.22)
        glColor3f(1.0, 0.78, 0.20)
        glutSolidTetrahedron()
        rotulo = "+3/-3"
        cor_r  = (1.0, 0.84, 0.32)

    elif tipo == "desabamento":
        glTranslatef(x, 0.30, z)
        glScalef(0.19, 0.12, 0.19)
        glColor3f(0.72, 0.56, 0.38)
        glutSolidCube(1.0)
        rotulo = "-7"
        cor_r  = (1.0, 0.60, 0.20)

    else:  # aranhas
        glTranslatef(x, 0.43, z)
        glRotatef(18.0, 0.0, 1.0, 0.0)
        glScalef(0.11, 0.11, 0.11)
        glColor3f(0.72, 0.18, 0.18)
        glutSolidDodecahedron()
        rotulo = "-5"
        cor_r  = (1.0, 0.36, 0.36)

    glPopMatrix()
    texto_no_mundo(x - 0.11, 0.78, z, rotulo, cor_r)

#tag de casa visitada
def desenhar_marcadores(casa, x, z):
    visitantes = casa["visitantes"]
    if not visitantes:
        return
    centro = (len(visitantes) - 1) / 2.0
    for i, jog in enumerate(visitantes):
        glPushMatrix()
        glTranslatef(x + (i - centro) * 0.14, 0.27, z + 0.58)
        glColor3f(*CORES_JOGADORES[jog])
        glutSolidSphere(0.06, 10, 8)
        glPopMatrix()

#bonequinho
def desenhar_jogador(jog, pos):
    if pos is None:
        return
    linha, coluna = pos
    x, z = centro_da_casa(linha, coluna)
    dx, dz = CANTOS_CASA[jog]
    x += dx; z += dz
    cor = CORES_JOGADORES[jog]

    glPushMatrix()
    glTranslatef(x, 0.20, z)
    glPushMatrix(); glTranslatef(0.0, 0.28, 0.0); glScalef(0.32, 0.42, 0.26)
    glColor3f(*cor); glutSolidSphere(0.55, 16, 12); glPopMatrix()
    glPushMatrix(); glTranslatef(0.0, 0.63, 0.0)
    glColor3f(0.92, 0.94, 0.98); glutSolidSphere(0.15, 14, 12); glPopMatrix()
    glPushMatrix(); glTranslatef(0.0, 0.28, -0.17); glScalef(0.24, 0.26, 0.14)
    glColor3f(0.38, 0.42, 0.48); glutSolidCube(1.0); glPopMatrix()
    glPopMatrix()


#junta tudo
def desenhar_cena():
    desenhar_espaco()
    desenhar_tabuleiro()

    if ESTADO == "posicao":
        desenhar_cursor_selecao()

    if mina:
        for linha in range(LINHAS):
            for coluna in range(COLUNAS):
                casa = mina[linha][coluna]
                if casa["revelado"]:
                    x, z = centro_da_casa(linha, coluna)
                    desenhar_item(casa, x, z)
                    desenhar_marcadores(casa, x, z)

    for jog, pos in enumerate(posicoes):
        desenhar_jogador(jog, pos)


# ---------------------------------------------------------------------------
# INTERFACE 2D
# ---------------------------------------------------------------------------

def iniciar_2d():
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
    gluOrtho2D(0, LARGURA, 0, ALTURA)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    glDisable(GL_DEPTH_TEST); glDisable(GL_LIGHTING); glDisable(GL_TEXTURE_2D)
    glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)


def finalizar_2d():
    glDisable(GL_BLEND); glEnable(GL_DEPTH_TEST); glEnable(GL_LIGHTING)
    glMatrixMode(GL_MODELVIEW); glPopMatrix()
    glMatrixMode(GL_PROJECTION); glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def ret(x, y, larg, alt, cor):
    yb = ALTURA - y - alt
    glColor4f(*cor)
    glBegin(GL_QUADS)
    glVertex2f(x, yb); glVertex2f(x+larg, yb)
    glVertex2f(x+larg, yb+alt); glVertex2f(x, yb+alt)
    glEnd()


def txt(x, y, texto, fonte=GLUT_BITMAP_9_BY_15, cor=(0.92, 0.94, 1.0)):
    glColor3f(*cor)
    glRasterPos2f(x, ALTURA - y)
    for c in texto:
        glutBitmapCharacter(fonte, ord(c))


def borda(x, y, larg, alt, cor):
    yb = ALTURA - y - alt
    glColor3f(*cor)
    glLineWidth(2.0)
    glBegin(GL_LINE_LOOP)
    glVertex2f(x, yb); glVertex2f(x+larg, yb)
    glVertex2f(x+larg, yb+alt); glVertex2f(x, yb+alt)
    glEnd()


# ---------------------------------------------------------------------------
# TELAS
# ---------------------------------------------------------------------------

def _geometria_menu():
    pw, ph = 640, 460
    px = (LARGURA - pw) // 2
    py = (ALTURA  - ph) // 2
    lb, eb = 130, 16
    bx0 = (LARGURA - (3*lb + 2*eb)) // 2
    botoes = [(bx0 + i*(lb+eb), py+165, lb, 48) for i in range(3)]
    ld, ed = 180, 12
    dx0 = (LARGURA - (3*ld + 2*ed)) // 2
    botoes_dificuldade = [(dx0 + i*(ld+ed), py+236, ld, 96) for i in range(3)]
    iniciar = (px+150, py+ph-116, pw-300, 54)
    return px, py, pw, ph, botoes, botoes_dificuldade, iniciar


def desenhar_menu():
    iniciar_2d()
    px, py, pw, ph, botoes, botoes_dificuldade, btn_ini = _geometria_menu()
    ret(px, py, pw, ph, (0.025, 0.035, 0.075, 0.94))
    borda(px, py, pw, ph, (0.24, 0.80, 0.96))

    txt(px+70, py+54, "PROCURANDO O TESOURO", GLUT_BITMAP_HELVETICA_18, (0.50, 0.91, 1.0))
    txt(px+70, py+88, "Uma mina espacial, 36 quadros e tesouros em cada partida.")
    txt(px+70, py+132, "ESCOLHA OS JOGADORES", GLUT_BITMAP_HELVETICA_18, (1.0, 0.81, 0.36))

    for i, (bx, by, bw, bh) in enumerate(botoes):
        sel = NUM_JOGADORES == i+2
        ret(bx, by, bw, bh, (0.08,0.43,0.58,0.96) if sel else (0.12,0.15,0.23,0.96))
        txt(bx+15, by+30, f"{i+2} JOGADORES", cor=(1.0,1.0,1.0) if sel else (0.74,0.78,0.88))

    txt(px+70, py+226, "ESCOLHA A DIFICULDADE", GLUT_BITMAP_HELVETICA_18, (1.0, 0.81, 0.36))
    for i, (bx, by, bw, bh) in enumerate(botoes_dificuldade):
        sel = DIFICULDADE_ATUAL == i
        config = DIFICULDADES[i]
        ret(bx, by, bw, bh, (0.08,0.43,0.58,0.96) if sel else (0.12,0.15,0.23,0.96))
        linhas = [
            config["nome"],
            f'Diamantes: {config["diamantes"]}',
            f'Detector: {config["detector"]}',
            f'Desabamento: {config["desabamento"]}',
            f'Ninho de aranhas: {config["aranhas"]}',
        ]
        for j, linha in enumerate(linhas):
            txt(bx+(bw-len(linha)*9)//2, by+19+j*17, linha,
                cor=(1.0,1.0,1.0) if sel else (0.74,0.78,0.88))

    bx, by, bw, bh = btn_ini
    ret(bx, by, bw, bh, (0.10, 0.58, 0.49, 0.98))
    txt(bx+92, by+33, "INICIAR PARTIDA", GLUT_BITMAP_HELVETICA_18)

    txt(px+70, py+410, "F/N/D: dificuldade   Setas: girar camera   I/K: zoom",
        cor=(0.67, 0.83, 0.92))
    txt(px+70, py+434,  "No jogo: WASD move o jogador. ESC sai.")
    finalizar_2d()


def desenhar_tela_nomes():
    """Tela para digitar o nome de cada jogador."""
    iniciar_2d()
    pw, ph = 560, 80 + NUM_JOGADORES * 68 + 80
    px = (LARGURA - pw) // 2
    py = (ALTURA  - ph) // 2
    ret(px, py, pw, ph, (0.025, 0.035, 0.075, 0.95))
    borda(px, py, pw, ph, (0.24, 0.80, 0.96))

    txt(px+40, py+48, "NOMES DOS JOGADORES", GLUT_BITMAP_HELVETICA_18, (0.50, 0.91, 1.0))

    for i in range(NUM_JOGADORES):
        fy = py + 90 + i * 68
        txt(px+40, fy, f"Jogador {i+1}:", cor=CORES_JOGADORES[i])
        # campo de texto
        cx, cw, ch = px+40, pw-80, 36
        ativo = campo_ativo == i
        ret(cx, fy+14, cw, ch, (0.08,0.42,0.58,0.96) if ativo else (0.10,0.13,0.22,0.96))
        borda(cx, fy+14, cw, ch,
              CORES_JOGADORES[i] if ativo else (0.28, 0.32, 0.42))
        cursor = "_" if ativo else ""
        txt(cx+10, fy+38, nomes[i] + cursor)

    fy_btn = py + ph - 60
    bw = 180
    bx_btn = (LARGURA - bw) // 2
    ret(bx_btn, fy_btn, bw, 44, (0.10, 0.58, 0.49, 0.98))
    txt(bx_btn+28, fy_btn+28, "CONTINUAR  (Enter)", GLUT_BITMAP_HELVETICA_18)
    finalizar_2d()


def desenhar_tela_posicao():
    """Instrucao durante a escolha de casa inicial."""
    iniciar_2d()
    jog  = jogador_atual()
    nome = nome_jogador(jog)
    msg  = f"{nome}: use WASD para mover o cursor e ENTER para confirmar."
    fw   = len(msg) * 9 + 32
    fx   = (LARGURA - fw) // 2
    ret(fx, ALTURA - 52, fw, 36, (0.025, 0.035, 0.075, 0.90))
    txt(fx+16, ALTURA - 26, msg, cor=CORES_JOGADORES[jog])
    finalizar_2d()


def ranking():
    return sorted(range(NUM_JOGADORES), key=lambda j: (-pontuacoes[j], j))


def desenhar_placar():
    iniciar_2d()
    ph = 65 + NUM_JOGADORES * 28
    ret(18, 18, 268, ph, (0.025, 0.035, 0.075, 0.86))
    txt(32, 42, "RANKING DA MINA", GLUT_BITMAP_HELVETICA_18, (0.50, 0.91, 1.0))
    txt(32, 65, f"Jogada {min(jogadas+1, TOTAL_JOGADAS)} de {TOTAL_JOGADAS}",
        cor=(0.74, 0.79, 0.90))

    y = 92
    for pos, jog in enumerate(ranking(), 1):
        glColor3f(*CORES_JOGADORES[jog])
        glBegin(GL_QUADS)
        glVertex2f(32, ALTURA-y-10); glVertex2f(43, ALTURA-y-10)
        glVertex2f(43, ALTURA-y+1);  glVertex2f(32, ALTURA-y+1)
        glEnd()
        ativo = "  <" if ESTADO == "jogo" and jogador_atual() == jog else ""
        txt(52, y, f"{pos}. {nome_jogador(jog)}  {pontuacoes[jog]} qu.{ativo}")
        y += 26

    # painel de controles
    rx = LARGURA - 258
    ret(rx, 18, 240, 165, (0.025, 0.035, 0.075, 0.86))
    txt(rx+14, 42, "CONTROLES", GLUT_BITMAP_HELVETICA_18, (1.0, 0.81, 0.36))
    txt(rx+14,  68, "WASD: mover jogador")
    txt(rx+14,  92, "Setas esq/dir: girar")
    txt(rx+14, 116, "I / K: zoom")
    txt(rx+14, 140, "M: menu    ESC: sair")

    fw = 740
    fx = (LARGURA - fw) // 2
    ret(fx, ALTURA-62, fw, 44, (0.025, 0.035, 0.075, 0.90))
    txt(fx+16, ALTURA-34, ultima_mensagem, cor=(0.90, 0.93, 1.0))
    finalizar_2d()


def desenhar_resultado():
    iniciar_2d()
    pw, ph = 590, 80 + NUM_JOGADORES * 36 + 180
    px = (LARGURA - pw) // 2
    py = (ALTURA  - ph) // 2
    ret(px, py, pw, ph, (0.025, 0.035, 0.075, 0.95))

    txt(px+54, py+54, "FIM DA EXPLORACAO", GLUT_BITMAP_HELVETICA_18, (0.50, 0.91, 1.0))

    melhor = max(pontuacoes)
    venc   = [j for j, p in enumerate(pontuacoes) if p == melhor]
    if len(venc) == 1:
        resumo = f"{nome_jogador(venc[0])} venceu com {melhor} quilates!"
    else:
        empate = " e ".join(nome_jogador(j) for j in venc)
        resumo = f"Empate: {empate} com {melhor} quilates."
    txt(px+54, py+91, resumo, GLUT_BITMAP_HELVETICA_18, (1.0, 0.82, 0.37))
    txt(px+54, py+130, "RANKING FINAL", GLUT_BITMAP_HELVETICA_18)

    ly = py + 165
    for pos, jog in enumerate(ranking(), 1):
        txt(px+66, ly, f"{pos}. {nome_jogador(jog)} - {pontuacoes[jog]} quilates",
            GLUT_BITMAP_HELVETICA_18, CORES_JOGADORES[jog])
        ly += 36

    txt(px+54, py+ph-90, "R: jogar novamente    M: menu",
        GLUT_BITMAP_HELVETICA_18, (0.78, 0.86, 0.95))
    txt(px+54, py+ph-56, "ESC: sair")
    finalizar_2d()


# ---------------------------------------------------------------------------
# LOOP PRINCIPAL
# ---------------------------------------------------------------------------

# desenha a cena 3D e a interface 2D
def exibir():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glMatrixMode(GL_MODELVIEW); glLoadIdentity()

    el  = math.radians(48.0)
    az  = math.radians(AZIMUTE_CAMERA)
    xc  = DISTANCIA_CAMERA * math.cos(el) * math.sin(az)
    yc  = DISTANCIA_CAMERA * math.sin(el)
    zc  = DISTANCIA_CAMERA * math.cos(el) * math.cos(az)
    gluLookAt(xc, yc, zc, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)

    glLightfv(GL_LIGHT0, GL_POSITION, (-0.65, 0.75, -0.55, 0.0))
    glLightfv(GL_LIGHT1, GL_POSITION, ( 0.60, 0.70,  0.80, 0.0))

    desenhar_cena()

    if   ESTADO == "menu":    desenhar_menu()
    elif ESTADO == "nomes":   desenhar_tela_nomes()
    elif ESTADO == "posicao": desenhar_tela_posicao()
    elif ESTADO == "jogo":    desenhar_placar()
    else:                     desenhar_resultado()

    glutSwapBuffers()


def redimensionar(larg, alt):
    global LARGURA, ALTURA
    if alt == 0: alt = 1
    LARGURA, ALTURA = larg, alt
    glViewport(0, 0, LARGURA, ALTURA)
    glMatrixMode(GL_PROJECTION); glLoadIdentity()
    gluPerspective(46.0, LARGURA / float(ALTURA), 0.1, 160.0)
    glMatrixMode(GL_MODELVIEW)


#muda pra cada tela
def teclado(tecla, mx, my):
    global NUM_JOGADORES, DIFICULDADE_ATUAL, ESTADO, DISTANCIA_CAMERA, campo_ativo
    global nomes, cursor_pos

    tecla_low = tecla.lower()

    # ESC e Q fecham sempre
    if tecla_low in (b"\x1b", b"q"):
        glutLeaveMainLoop()
        return

    # --- MENU ---
    if ESTADO == "menu":
        if tecla_low in (b"2", b"3", b"4"):
            NUM_JOGADORES = int(tecla_low.decode())
        elif tecla_low in (b"f", b"n", b"d"):
            DIFICULDADE_ATUAL = {b"f": 0, b"n": 1, b"d": 2}[tecla_low]
        elif tecla_low == b"\r":
            # avanca para digitar nomes
            ESTADO = "nomes"
            campo_ativo = 0
        glutPostRedisplay()
        return

    # --- NOMES ---
    if ESTADO == "nomes":
        if tecla == b"\r":
            # avanca campo ou inicia jogo
            if campo_ativo < NUM_JOGADORES - 1:
                campo_ativo += 1
            else:
                # garante nomes nao vazios
                for i in range(NUM_JOGADORES):
                    if not nomes[i].strip():
                        nomes[i] = f"J{i+1}"
                ESTADO = "posicao"
                preparar_partida()
        elif tecla == b"\x08":           # backspace
            if nomes[campo_ativo]:
                nomes[campo_ativo] = nomes[campo_ativo][:-1]
        elif tecla == b"\t":             # Tab muda campo
            campo_ativo = (campo_ativo + 1) % NUM_JOGADORES
        else:
            c = tecla.decode("latin-1", errors="replace")
            if c.isprintable() and len(nomes[campo_ativo]) < 12:
                nomes[campo_ativo] += c
        glutPostRedisplay()
        return

    # --- ESCOLHA DE POSICAO ---
    if ESTADO == "posicao":
        linha, coluna = cursor_pos
        if tecla_low == b"w":
            cursor_pos = (max(0, linha-1), coluna)
        elif tecla_low == b"s":
            cursor_pos = (min(LINHAS-1, linha+1), coluna)
        elif tecla_low == b"a":
            cursor_pos = (linha, max(0, coluna-1))
        elif tecla_low == b"d":
            cursor_pos = (linha, min(COLUNAS-1, coluna+1))
        elif tecla_low == b"\r":
            confirmar_posicao_inicial()
        glutPostRedisplay()
        return

    # --- FIM ---
    if ESTADO == "fim":
        if tecla_low == b"r":
            # reseta nomes para a proxima partida ser configurada do menu
            ESTADO = "menu"
            nomes[:] = ["J1", "J2", "J3", "J4"]
        elif tecla_low == b"m":
            ESTADO = "menu"
            nomes[:] = ["J1", "J2", "J3", "J4"]
        glutPostRedisplay()
        return

    # --- JOGO ---
    if tecla_low == b"m":
        ESTADO = "menu"; nomes[:] = ["J1","J2","J3","J4"]
    elif tecla_low == b"i":
        DISTANCIA_CAMERA = max(11.5, DISTANCIA_CAMERA - 1.0)
    elif tecla_low == b"k":
        DISTANCIA_CAMERA = min(25.0, DISTANCIA_CAMERA + 1.0)
    elif tecla_low == b"w":
        fazer_jogada((-1, 0))
    elif tecla_low == b"s":
        fazer_jogada(( 1, 0))
    elif tecla_low == b"a":
        fazer_jogada((0, -1))
    elif tecla_low == b"d":
        fazer_jogada((0,  1))
    glutPostRedisplay()


#mouse p mudar o pov
def teclado_especial(tecla, mx, my):
    global AZIMUTE_CAMERA, cursor_pos, ESTADO

    # Setas esq/dir: girar camera (em qualquer estado 3D)
    if tecla == GLUT_KEY_LEFT:
        AZIMUTE_CAMERA -= 6.0
    elif tecla == GLUT_KEY_RIGHT:
        AZIMUTE_CAMERA += 6.0
    elif tecla == GLUT_KEY_UP:
        pass   # reservado
    elif tecla == GLUT_KEY_DOWN:
        pass   # reservado
    glutPostRedisplay()


def mouse(botao, estado, mx, my):
    global NUM_JOGADORES, DIFICULDADE_ATUAL, ESTADO
    if botao != GLUT_LEFT_BUTTON or estado != GLUT_DOWN:
        return

    if ESTADO == "menu":
        px, py, pw, ph, botoes, botoes_dificuldade, btn_ini = _geometria_menu()
        for i, (bx, by, bw, bh) in enumerate(botoes):
            if bx <= mx <= bx+bw and by <= my <= by+bh:
                NUM_JOGADORES = i + 2
                glutPostRedisplay()
                return
        for i, (bx, by, bw, bh) in enumerate(botoes_dificuldade):
            if bx <= mx <= bx+bw and by <= my <= by+bh:
                DIFICULDADE_ATUAL = i
                glutPostRedisplay()
                return
        bx, by, bw, bh = btn_ini
        if bx <= mx <= bx+bw and by <= my <= by+bh:
            global campo_ativo
            ESTADO = "nomes"
            campo_ativo = 0
            glutPostRedisplay()


#puxa as funções e inicializa o jogo
def inicializar():
    global ESTADO, quadric
    glClearColor(0.008, 0.012, 0.032, 1.0)
    glEnable(GL_DEPTH_TEST); glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0);     glEnable(GL_LIGHT1)
    glEnable(GL_NORMALIZE);  glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glShadeModel(GL_SMOOTH)

    glLightfv(GL_LIGHT0, GL_AMBIENT,  (0.24, 0.26, 0.34, 1.0))
    glLightfv(GL_LIGHT0, GL_DIFFUSE,  (1.0,  0.96, 0.88, 1.0))
    glLightfv(GL_LIGHT0, GL_SPECULAR, (0.90, 0.88, 0.80, 1.0))
    glLightfv(GL_LIGHT1, GL_AMBIENT,  (0.0,  0.0,  0.0,  1.0))
    glLightfv(GL_LIGHT1, GL_DIFFUSE,  (0.26, 0.34, 0.52, 1.0))
    glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, (0.35, 0.35, 0.42, 1.0))
    glMaterialf (GL_FRONT_AND_BACK, GL_SHININESS, 28.0)

    quadric = gluNewQuadric()
    gluQuadricDrawStyle(quadric, GLU_FILL)
    gluQuadricNormals(quadric, GLU_SMOOTH)
    gluQuadricTexture(quadric, GL_TRUE)

    glTexEnvf(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
    carregar_textura()
    gerar_estrelas()
    ESTADO = "menu"


def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(LARGURA, ALTURA)
    glutInitWindowPosition(80, 50)
    glutCreateWindow(b"Procurando o Tesouro - TP2")
    inicializar()
    glutDisplayFunc(exibir)
    glutReshapeFunc(redimensionar)
    glutKeyboardFunc(teclado)
    glutSpecialFunc(teclado_especial)
    glutMouseFunc(mouse)
    glutMainLoop()


if __name__ == "__main__":
    main()
