"""Procurando o Tesouro: uma pequena aventura 3D feita com PyOpenGL e GLUT."""

import math
import os
import random
import sys

import cv2
import numpy as np
from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *


PASTA = os.path.dirname(os.path.abspath(__file__))
CAMINHO_TEXTURA = os.path.join(PASTA, "texturas", "rocha.png")

LINHAS = 6
COLUNAS = 6
TOTAL_JOGADAS = 36
ESPACO_CASAS = 1.48
TAMANHO_CASA = 1.38
ALTURA_CASA = 0.24

CORES_JOGADORES = [
    (0.18, 0.82, 0.96),
    (1.00, 0.43, 0.25),
    (0.52, 0.91, 0.38),
    (0.83, 0.52, 1.00),
]

LARGURA = 1100
ALTURA = 760
ESTADO = "menu"
NUM_JOGADORES = 2
DISTANCIA_CAMERA = 16.5
AZIMUTE_CAMERA = 35.0

textura_rocha = 0
mina = []
posicoes = []
pontuacoes = []
invisivel_ate = []
tunel_pendente = []
jogadas = 0
ultima_mensagem = "Escolha o numero de jogadores e comece a partida."

ENTRADAS = [(0, 0), (5, 5), (0, 5), (5, 0)]


def criar_mina():
    """Monta uma mina com 36 itens; todos ficam escondidos ate serem encontrados."""
    itens = [{"tipo": "diamante", "quilates": random.randint(1, 10)} for _ in range(30)]
    itens.extend({"tipo": "pista"} for _ in range(2))
    itens.extend({"tipo": "tunel"} for _ in range(2))
    itens.extend({"tipo": "esconderijo"} for _ in range(2))
    random.shuffle(itens)

    casas = []
    indice = 0
    for _ in range(LINHAS):
        linha = []
        for _ in range(COLUNAS):
            item = itens[indice]
            item["revelado"] = False
            item["visitantes"] = []
            linha.append(item)
            indice += 1
        casas.append(linha)
    return casas


def preparar_partida():
    global mina, posicoes, pontuacoes, invisivel_ate, tunel_pendente, jogadas, ultima_mensagem
    mina = criar_mina()
    posicoes = [None] * NUM_JOGADORES
    pontuacoes = [0] * NUM_JOGADORES
    invisivel_ate = [0] * NUM_JOGADORES
    tunel_pendente = [False] * NUM_JOGADORES
    jogadas = 0
    ultima_mensagem = "J1 comeca. Pressione ENTER para entrar na mina."


def iniciar_partida():
    global ESTADO
    preparar_partida()
    ESTADO = "jogo"
    glutPostRedisplay()


def centro_da_casa(linha, coluna):
    x = (coluna - (COLUNAS - 1) / 2.0) * ESPACO_CASAS
    z = (linha - (LINHAS - 1) / 2.0) * ESPACO_CASAS
    return x, z


def revelar_casa(linha, coluna, jogador):
    """Revela a casa e aplica sua pontuacao uma unica vez."""
    global ultima_mensagem
    casa = mina[linha][coluna]
    if jogador not in casa["visitantes"]:
        casa["visitantes"].append(jogador)

    if casa["revelado"]:
        ultima_mensagem = f"J{jogador + 1}: este quadro ja foi explorado."
        return

    casa["revelado"] = True
    tipo = casa["tipo"]
    if tipo == "diamante":
        valor = casa["quilates"]
        pontuacoes[jogador] += valor
        ultima_mensagem = f"J{jogador + 1} encontrou um diamante de {valor} quilates!"
    elif tipo == "pista":
        pontuacoes[jogador] += 3
        ultima_mensagem = f"PISTA: J{jogador + 1} ganhou 3 quilates."
    elif tipo == "tunel":
        tunel_pendente[jogador] = True
        ultima_mensagem = f"TUNEL: J{jogador + 1} perdera ate 10 quilates ao sair."
    else:
        invisivel_ate[jogador] = jogadas + NUM_JOGADORES
        for outro in range(NUM_JOGADORES):
            if outro != jogador:
                pontuacoes[outro] = max(0, pontuacoes[outro] - 5)
        ultima_mensagem = f"ESCONDERIJO: J{jogador + 1} ficou invisivel; rivais perderam 5."


def fazer_jogada(direcao=None):
    """Move o jogador atual uma casa ou o coloca na entrada na primeira jogada."""
    global jogadas, ESTADO, ultima_mensagem
    if ESTADO != "jogo" or jogadas >= TOTAL_JOGADAS:
        return

    jogador = jogadas % NUM_JOGADORES
    posicao = posicoes[jogador]
    saiu_do_tunel = False

    if posicao is None:
        if direcao is not None:
            return
        destino = ENTRADAS[jogador]
    else:
        if direcao is None:
            return
        destino = (posicao[0] + direcao[0], posicao[1] + direcao[1])
        if not (0 <= destino[0] < LINHAS and 0 <= destino[1] < COLUNAS):
            return
        if tunel_pendente[jogador]:
            pontuacoes[jogador] = max(0, pontuacoes[jogador] - 10)
            tunel_pendente[jogador] = False
            saiu_do_tunel = True

    posicoes[jogador] = destino
    revelar_casa(destino[0], destino[1], jogador)
    if saiu_do_tunel:
        ultima_mensagem = f"J{jogador + 1} saiu do tunel (-10). {ultima_mensagem}"
    jogadas += 1

    if jogadas == TOTAL_JOGADAS:
        ESTADO = "fim"
        ultima_mensagem = "As 36 jogadas terminaram. Confira o ranking final!"

    glutPostRedisplay()


def carregar_textura():
    """Carrega a imagem e cria uma textura OpenGL, como no exemplo da Aula 20."""
    global textura_rocha
    imagem = cv2.imread(CAMINHO_TEXTURA, cv2.IMREAD_COLOR)
    if imagem is None:
        dados = np.fromfile(CAMINHO_TEXTURA, dtype=np.uint8)
        imagem = cv2.imdecode(dados, cv2.IMREAD_COLOR)
    if imagem is None:
        raise FileNotFoundError(f"Textura nao encontrada: {CAMINHO_TEXTURA}")

    imagem = cv2.cvtColor(imagem, cv2.COLOR_BGR2RGB)
    imagem = cv2.flip(imagem, 0)
    altura, largura, _ = imagem.shape

    textura_rocha = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, textura_rocha)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexImage2D(
        GL_TEXTURE_2D, 0, GL_RGB, largura, altura, 0,
        GL_RGB, GL_UNSIGNED_BYTE, imagem.tobytes()
    )


def desenhar_chao():
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, textura_rocha)
    glColor3f(0.68, 0.72, 0.78)
    glNormal3f(0.0, 1.0, 0.0)
    glBegin(GL_QUADS)
    glTexCoord2f(0.0, 0.0)
    glVertex3f(-22.0, -0.18, -22.0)
    glTexCoord2f(0.0, 12.0)
    glVertex3f(-22.0, -0.18, 22.0)
    glTexCoord2f(12.0, 12.0)
    glVertex3f(22.0, -0.18, 22.0)
    glTexCoord2f(12.0, 0.0)
    glVertex3f(22.0, -0.18, -22.0)
    glEnd()
    glDisable(GL_TEXTURE_2D)


def desenhar_bloco(x, y, z, sx, sy, sz, cor):
    glPushMatrix()
    glTranslatef(x, y, z)
    glScalef(sx, sy, sz)
    glColor3f(*cor)
    glutSolidCube(1.0)
    glPopMatrix()


def desenhar_tocha(x, z, cor_luz):
    desenhar_bloco(x, 0.65, z, 0.20, 1.30, 0.20, (0.24, 0.19, 0.17))
    glPushMatrix()
    glTranslatef(x, 1.42, z)
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (*cor_luz, 1.0))
    glColor3f(*cor_luz)
    glutSolidSphere(0.25, 16, 12)
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.0, 0.0, 0.0, 1.0))
    glPopMatrix()


def desenhar_cristal(x, z, cor, escala=1.0):
    glPushMatrix()
    glTranslatef(x, 0.0, z)
    glScalef(escala, escala, escala)
    glColor3f(*cor)
    glutSolidCone(0.38, 1.10, 8, 2)
    glPopMatrix()


def desenhar_caverna():
    desenhar_chao()

    cor_parede = (0.22, 0.24, 0.31)
    desenhar_bloco(-9.8, 2.6, 0.0, 0.65, 5.2, 21.0, cor_parede)
    desenhar_bloco(9.8, 2.6, 0.0, 0.65, 5.2, 21.0, cor_parede)
    desenhar_bloco(0.0, 2.6, -9.8, 21.0, 5.2, 0.65, (0.19, 0.21, 0.28))
    desenhar_bloco(0.0, 2.6, 9.8, 21.0, 5.2, 0.65, (0.19, 0.21, 0.28))

    desenhar_tocha(-7.2, -1.0, (1.0, 0.40, 0.10))
    desenhar_tocha(7.2, 1.0, (0.30, 0.62, 1.0))
    desenhar_cristal(-7.2, -5.9, (0.12, 0.72, 0.90), 1.1)
    desenhar_cristal(7.0, -5.8, (0.72, 0.28, 0.92), 0.9)
    desenhar_cristal(-7.0, 5.9, (0.92, 0.48, 0.17), 0.85)
    desenhar_cristal(7.1, 5.8, (0.22, 0.78, 0.55), 1.0)

    # Pontas de rocha no teto ajudam a dar profundidade sem fechar a vista da camera.
    for x, z in [(-7.6, -4.8), (-6.2, 6.1), (7.1, -5.8), (7.8, 4.5)]:
        glPushMatrix()
        glTranslatef(x, 5.15, z)
        glRotatef(180.0, 1.0, 0.0, 0.0)
        glColor3f(0.19, 0.21, 0.27)
        glutSolidCone(0.46, 1.1, 9, 2)
        glPopMatrix()


def desenhar_tabuleiro():
    glDisable(GL_TEXTURE_2D)
    glColor3f(0.12, 0.13, 0.17)
    glPushMatrix()
    glTranslatef(0.0, -0.02, 0.0)
    glScalef(9.35, 0.34, 9.35)
    glutSolidCube(1.0)
    glPopMatrix()

    for linha in range(LINHAS):
        for coluna in range(COLUNAS):
            x, z = centro_da_casa(linha, coluna)
            glPushMatrix()
            glTranslatef(x, 0.10, z)
            glScalef(TAMANHO_CASA, ALTURA_CASA, TAMANHO_CASA)
            if (linha + coluna) % 2 == 0:
                glColor3f(0.31, 0.34, 0.40)
            else:
                glColor3f(0.26, 0.29, 0.36)
            glutSolidCube(1.0)
            glPopMatrix()

            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, textura_rocha)
            glColor3f(0.72, 0.76, 0.82)
            y = 0.10 + ALTURA_CASA * 0.5 + 0.006
            meia = TAMANHO_CASA * 0.48
            glNormal3f(0.0, 1.0, 0.0)
            glBegin(GL_QUADS)
            glTexCoord2f(0.0, 0.0)
            glVertex3f(x - meia, y, z - meia)
            glTexCoord2f(0.0, 1.0)
            glVertex3f(x - meia, y, z + meia)
            glTexCoord2f(1.0, 1.0)
            glVertex3f(x + meia, y, z + meia)
            glTexCoord2f(1.0, 0.0)
            glVertex3f(x + meia, y, z - meia)
            glEnd()
            glDisable(GL_TEXTURE_2D)


def texto_no_mundo(x, y, z, texto, cor=(1.0, 1.0, 1.0)):
    glDisable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)
    glColor3f(*cor)
    glRasterPos3f(x, y, z)
    for caractere in texto.encode("ascii", "replace"):
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, caractere)
    glEnable(GL_LIGHTING)


def desenhar_item(casa, x, z):
    tipo = casa["tipo"]
    x_item = x + 0.24
    z_item = z - 0.18
    glPushMatrix()
    glTranslatef(x_item, 0.42, z_item)

    if tipo == "diamante":
        glRotatef(25.0, 0.0, 1.0, 0.0)
        glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.04, 0.24, 0.30, 1.0))
        glColor3f(0.14, 0.83, 1.0)
        glutSolidOctahedron()
        glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.0, 0.0, 0.0, 1.0))
        rotulo = f"+{casa['quilates']}"
        cor_rotulo = (0.48, 0.92, 1.0)
    elif tipo == "pista":
        glColor3f(1.0, 0.76, 0.20)
        glutSolidTetrahedron()
        rotulo = "+3"
        cor_rotulo = (1.0, 0.84, 0.32)
    elif tipo == "tunel":
        glColor3f(0.90, 0.28, 0.13)
        glRotatef(90.0, 1.0, 0.0, 0.0)
        glutSolidTorus(0.08, 0.28, 12, 20)
        rotulo = "-10"
        cor_rotulo = (1.0, 0.56, 0.30)
    else:
        glRotatef(18.0, 0.0, 1.0, 0.0)
        glColor3f(0.72, 0.34, 0.96)
        glutSolidDodecahedron()
        rotulo = "-5"
        cor_rotulo = (0.88, 0.64, 1.0)

    glPopMatrix()
    texto_no_mundo(x_item - 0.18, 0.91, z_item + 0.13, rotulo, cor_rotulo)


def desenhar_marcadores(casa, x, z):
    visitantes = casa["visitantes"]
    if not visitantes:
        return
    inicio = (len(visitantes) - 1) * 0.13
    for indice, jogador in enumerate(visitantes):
        glPushMatrix()
        glTranslatef(x - 0.42 + indice * 0.13 - inicio, 0.28, z + 0.43)
        glColor3f(*CORES_JOGADORES[jogador])
        glutSolidSphere(0.075, 10, 8)
        glPopMatrix()


def desenhar_jogador(jogador, posicao):
    if posicao is None or jogadas < invisivel_ate[jogador]:
        return

    linha, coluna = posicao
    x, z = centro_da_casa(linha, coluna)
    x -= 0.27
    z += 0.20
    cor = CORES_JOGADORES[jogador]

    glPushMatrix()
    glTranslatef(x, 0.20, z)

    glPushMatrix()
    glTranslatef(0.0, 0.32, 0.0)
    glScalef(0.38, 0.48, 0.30)
    glColor3f(*cor)
    glutSolidSphere(0.55, 16, 12)
    glPopMatrix()

    glPushMatrix()
    glTranslatef(0.0, 0.72, 0.0)
    glColor3f(0.91, 0.73, 0.55)
    glutSolidSphere(0.17, 14, 12)
    glTranslatef(0.0, 0.14, 0.0)
    glColor3f(0.35, 0.24, 0.16)
    glutSolidCone(0.22, 0.16, 12, 2)
    glPopMatrix()

    glPushMatrix()
    glTranslatef(0.0, 0.30, -0.20)
    glScalef(0.28, 0.30, 0.15)
    glColor3f(0.34, 0.23, 0.13)
    glutSolidCube(1.0)
    glPopMatrix()

    glPopMatrix()


def desenhar_mina():
    desenhar_caverna()
    desenhar_tabuleiro()

    if mina:
        for linha in range(LINHAS):
            for coluna in range(COLUNAS):
                casa = mina[linha][coluna]
                if casa["revelado"]:
                    x, z = centro_da_casa(linha, coluna)
                    desenhar_item(casa, x, z)
                    desenhar_marcadores(casa, x, z)

    for jogador, posicao in enumerate(posicoes):
        desenhar_jogador(jogador, posicao)


def desenhar_retangulo(x, y, largura, altura, cor):
    y_base = ALTURA - y - altura
    glColor4f(*cor)
    glBegin(GL_QUADS)
    glVertex2f(x, y_base)
    glVertex2f(x + largura, y_base)
    glVertex2f(x + largura, y_base + altura)
    glVertex2f(x, y_base + altura)
    glEnd()


def desenhar_texto(x, y, texto, fonte=GLUT_BITMAP_9_BY_15, cor=(0.92, 0.94, 1.0)):
    glColor3f(*cor)
    glRasterPos2f(x, ALTURA - y)
    for caractere in texto.encode("ascii", "replace"):
        glutBitmapCharacter(fonte, caractere)


def iniciar_interface_2d():
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, LARGURA, 0, ALTURA)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glDisable(GL_DEPTH_TEST)
    glDisable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)


def finalizar_interface_2d():
    glDisable(GL_BLEND)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)
    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def geometria_menu():
    largura_painel = min(680, LARGURA - 40)
    altura_painel = min(470, ALTURA - 40)
    x = (LARGURA - largura_painel) // 2
    y = (ALTURA - altura_painel) // 2
    botoes = []
    largura_botao = min(130, (largura_painel - 100) // 3)
    espacamento = 16
    inicio = (LARGURA - (3 * largura_botao + 2 * espacamento)) // 2
    for indice in range(3):
        botoes.append((inicio + indice * (largura_botao + espacamento), y + 170, largura_botao, 48))
    iniciar = (x + 150, y + altura_painel - 185, largura_painel - 300, 56)
    return x, y, largura_painel, altura_painel, botoes, iniciar


def desenhar_menu():
    iniciar_interface_2d()
    x, y, largura, altura, botoes, botao_iniciar = geometria_menu()
    desenhar_retangulo(x, y, largura, altura, (0.025, 0.035, 0.075, 0.94))

    glColor3f(0.24, 0.80, 0.96)
    glLineWidth(2.0)
    glBegin(GL_LINE_LOOP)
    glVertex2f(x, ALTURA - y - altura)
    glVertex2f(x + largura, ALTURA - y - altura)
    glVertex2f(x + largura, ALTURA - y)
    glVertex2f(x, ALTURA - y)
    glEnd()

    desenhar_texto(x + 78, y + 58, "PROCURANDO O TESOURO", GLUT_BITMAP_HELVETICA_18, (0.50, 0.91, 1.0))
    desenhar_texto(x + 80, y + 94, "Uma mina, 36 quadros e um tesouro diferente em cada partida.")
    desenhar_texto(x + 80, y + 139, "ESCOLHA OS JOGADORES", GLUT_BITMAP_HELVETICA_18, (1.0, 0.81, 0.36))

    for indice, geometria in enumerate(botoes):
        bx, by, bw, bh = geometria
        selecionado = NUM_JOGADORES == indice + 2
        cor = (0.08, 0.43, 0.58, 0.96) if selecionado else (0.12, 0.15, 0.23, 0.96)
        desenhar_retangulo(bx, by, bw, bh, cor)
        desenhar_texto(bx + bw // 2 - 50, by + 30, f"{indice + 2} JOGADORES", GLUT_BITMAP_9_BY_15,
                       (1.0, 1.0, 1.0) if selecionado else (0.74, 0.78, 0.88))

    bx, by, bw, bh = botao_iniciar
    desenhar_retangulo(bx, by, bw, bh, (0.10, 0.58, 0.49, 0.98))
    desenhar_texto(bx + bw // 2 - 49, by + 35, "INICIAR PARTIDA", GLUT_BITMAP_HELVETICA_18)
    desenhar_texto(x + 80, y + altura - 105, "No primeiro turno, ENTER coloca cada jogador em sua entrada.")
    desenhar_texto(x + 80, y + altura - 78, "Depois, use WASD ou as setas para andar uma casa por turno.")
    desenhar_texto(x + 80, y + altura - 48, "J/L gira a camera; I/K aproxima ou afasta. ENTER tambem inicia.",
                   GLUT_BITMAP_9_BY_15, (0.67, 0.83, 0.92))
    finalizar_interface_2d()


def ranking():
    return sorted(range(NUM_JOGADORES), key=lambda j: (-pontuacoes[j], j))


def desenhar_placar():
    iniciar_interface_2d()
    altura_painel = 65 + NUM_JOGADORES * 28
    desenhar_retangulo(18, 18, 250, altura_painel, (0.025, 0.035, 0.075, 0.86))
    desenhar_texto(32, 42, "RANKING DA MINA", GLUT_BITMAP_HELVETICA_18, (0.50, 0.91, 1.0))
    desenhar_texto(32, 65, f"Jogada {min(jogadas + 1, TOTAL_JOGADAS)} de {TOTAL_JOGADAS}",
                   GLUT_BITMAP_9_BY_15, (0.74, 0.79, 0.90))

    y = 92
    for colocacao, jogador in enumerate(ranking(), 1):
        glColor3f(*CORES_JOGADORES[jogador])
        glBegin(GL_QUADS)
        glVertex2f(32, ALTURA - y - 10)
        glVertex2f(43, ALTURA - y - 10)
        glVertex2f(43, ALTURA - y + 1)
        glVertex2f(32, ALTURA - y + 1)
        glEnd()
        ativo = "  <" if ESTADO == "jogo" and (jogadas % NUM_JOGADORES) == jogador else ""
        desenhar_texto(52, y, f"{colocacao}. J{jogador + 1}   {pontuacoes[jogador]} quilates{ativo}")
        y += 26

    largura_painel = 238
    x = LARGURA - largura_painel - 18
    desenhar_retangulo(x, 18, largura_painel, 151, (0.025, 0.035, 0.075, 0.86))
    desenhar_texto(x + 14, 42, "CONTROLES", GLUT_BITMAP_HELVETICA_18, (1.0, 0.81, 0.36))
    desenhar_texto(x + 14, 68, "WASD / setas: mover")
    desenhar_texto(x + 14, 92, "J / L: girar a camera")
    desenhar_texto(x + 14, 116, "I / K: zoom")
    desenhar_texto(x + 14, 142, "M: menu    ESC: sair")

    faixa_largura = min(700, LARGURA - 36)
    faixa_x = (LARGURA - faixa_largura) // 2
    desenhar_retangulo(faixa_x, ALTURA - 62, faixa_largura, 44, (0.025, 0.035, 0.075, 0.90))
    desenhar_texto(faixa_x + 16, ALTURA - 34, ultima_mensagem, GLUT_BITMAP_9_BY_15, (0.90, 0.93, 1.0))
    finalizar_interface_2d()


def desenhar_resultado():
    iniciar_interface_2d()
    largura = min(590, LARGURA - 40)
    altura = min(460, ALTURA - 40)
    x = (LARGURA - largura) // 2
    y = (ALTURA - altura) // 2
    desenhar_retangulo(x, y, largura, altura, (0.025, 0.035, 0.075, 0.95))
    desenhar_texto(x + 54, y + 54, "FIM DA EXPLORACAO", GLUT_BITMAP_HELVETICA_18, (0.50, 0.91, 1.0))

    melhor = max(pontuacoes)
    vencedores = [j + 1 for j, pontos in enumerate(pontuacoes) if pontos == melhor]
    if len(vencedores) == 1:
        resumo = f"J{vencedores[0]} venceu com {melhor} quilates!"
    else:
        empate = " e ".join(f"J{j}" for j in vencedores)
        resumo = f"Empate entre {empate}, com {melhor} quilates."
    desenhar_texto(x + 54, y + 91, resumo, GLUT_BITMAP_HELVETICA_18, (1.0, 0.82, 0.37))
    desenhar_texto(x + 54, y + 134, "RANKING FINAL", GLUT_BITMAP_HELVETICA_18)

    linha_y = y + 170
    for colocacao, jogador in enumerate(ranking(), 1):
        desenhar_texto(x + 66, linha_y, f"{colocacao}. J{jogador + 1} - {pontuacoes[jogador]} quilates",
                       GLUT_BITMAP_HELVETICA_18, CORES_JOGADORES[jogador])
        linha_y += 36

    desenhar_texto(x + 54, y + altura - 104, "R: jogar novamente    M: voltar ao menu",
                   GLUT_BITMAP_HELVETICA_18, (0.78, 0.86, 0.95))
    desenhar_texto(x + 54, y + altura - 70, "ESC: sair")
    finalizar_interface_2d()


def exibir():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    elevacao = math.radians(48.0)
    azimute = math.radians(AZIMUTE_CAMERA)
    x_camera = DISTANCIA_CAMERA * math.cos(elevacao) * math.sin(azimute)
    y_camera = DISTANCIA_CAMERA * math.sin(elevacao)
    z_camera = DISTANCIA_CAMERA * math.cos(elevacao) * math.cos(azimute)
    gluLookAt(x_camera, y_camera, z_camera, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)

    glLightfv(GL_LIGHT0, GL_POSITION, (0.0, 10.0, 6.0, 1.0))
    glLightfv(GL_LIGHT1, GL_POSITION, (-7.2, 2.2, -1.0, 1.0))
    glLightfv(GL_LIGHT2, GL_POSITION, (7.2, 2.2, 1.0, 1.0))

    desenhar_mina()

    if ESTADO == "menu":
        desenhar_menu()
    elif ESTADO == "jogo":
        desenhar_placar()
    else:
        desenhar_resultado()

    glutSwapBuffers()


def redimensionar(largura, altura):
    global LARGURA, ALTURA
    LARGURA = max(largura, 1)
    ALTURA = max(altura, 1)
    glViewport(0, 0, LARGURA, ALTURA)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(46.0, LARGURA / float(ALTURA), 0.1, 70.0)
    glMatrixMode(GL_MODELVIEW)


def teclado(tecla, x, y):
    global NUM_JOGADORES, ESTADO, AZIMUTE_CAMERA, DISTANCIA_CAMERA
    if tecla in (b"\x1b", b"q", b"Q"):
        glutLeaveMainLoop()
        return

    if ESTADO == "menu":
        if tecla in (b"2", b"3", b"4"):
            NUM_JOGADORES = int(tecla.decode("ascii"))
        elif tecla in (b"\r", b"\n", b" "):
            iniciar_partida()
        glutPostRedisplay()
        return

    if ESTADO == "fim":
        if tecla in (b"r", b"R"):
            iniciar_partida()
        elif tecla in (b"m", b"M"):
            ESTADO = "menu"
        glutPostRedisplay()
        return

    if tecla in (b"m", b"M"):
        ESTADO = "menu"
    elif tecla in (b"j", b"J"):
        AZIMUTE_CAMERA -= 6.0
    elif tecla in (b"l", b"L"):
        AZIMUTE_CAMERA += 6.0
    elif tecla in (b"i", b"I"):
        DISTANCIA_CAMERA = max(11.5, DISTANCIA_CAMERA - 1.0)
    elif tecla in (b"k", b"K"):
        DISTANCIA_CAMERA = min(25.0, DISTANCIA_CAMERA + 1.0)
    elif tecla in (b"\r", b"\n", b" "):
        fazer_jogada()
    elif tecla in (b"w", b"W"):
        fazer_jogada((-1, 0))
    elif tecla in (b"s", b"S"):
        fazer_jogada((1, 0))
    elif tecla in (b"a", b"A"):
        fazer_jogada((0, -1))
    elif tecla in (b"d", b"D"):
        fazer_jogada((0, 1))
    glutPostRedisplay()


def teclado_especial(tecla, x, y):
    if ESTADO != "jogo":
        return
    if tecla == GLUT_KEY_UP:
        fazer_jogada((-1, 0))
    elif tecla == GLUT_KEY_DOWN:
        fazer_jogada((1, 0))
    elif tecla == GLUT_KEY_LEFT:
        fazer_jogada((0, -1))
    elif tecla == GLUT_KEY_RIGHT:
        fazer_jogada((0, 1))


def mouse(botao, estado, x, y):
    global NUM_JOGADORES
    if ESTADO != "menu" or botao != GLUT_LEFT_BUTTON or estado != GLUT_DOWN:
        return

    _, _, _, _, botoes, botao_iniciar = geometria_menu()
    for indice, (bx, by, bw, bh) in enumerate(botoes):
        if bx <= x <= bx + bw and by <= y <= by + bh:
            NUM_JOGADORES = indice + 2
            glutPostRedisplay()
            return

    bx, by, bw, bh = botao_iniciar
    if bx <= x <= bx + bw and by <= y <= by + bh:
        iniciar_partida()


def inicializar():
    global ESTADO
    glClearColor(0.012, 0.018, 0.045, 1.0)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glEnable(GL_LIGHT1)
    glEnable(GL_LIGHT2)
    glEnable(GL_NORMALIZE)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glShadeModel(GL_SMOOTH)

    glLightfv(GL_LIGHT0, GL_AMBIENT, (0.20, 0.21, 0.28, 1.0))
    glLightfv(GL_LIGHT0, GL_DIFFUSE, (0.88, 0.90, 1.0, 1.0))
    glLightfv(GL_LIGHT0, GL_SPECULAR, (0.70, 0.74, 0.85, 1.0))
    glLightfv(GL_LIGHT1, GL_AMBIENT, (0.035, 0.018, 0.006, 1.0))
    glLightfv(GL_LIGHT1, GL_DIFFUSE, (0.92, 0.42, 0.12, 1.0))
    glLightfv(GL_LIGHT2, GL_AMBIENT, (0.008, 0.018, 0.04, 1.0))
    glLightfv(GL_LIGHT2, GL_DIFFUSE, (0.18, 0.42, 0.92, 1.0))
    glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, (0.42, 0.42, 0.48, 1.0))
    glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, 28.0)

    glEnable(GL_TEXTURE_2D)
    glTexEnvf(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
    carregar_textura()
    preparar_partida()
    # A partida so comeca quando o jogador escolhe "Iniciar" no menu.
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
