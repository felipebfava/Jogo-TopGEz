
# Bibliotecas usadas
# Mesmas da aula
import random
import glfw
from OpenGL.GL import *

# Para as texturas
from PIL import Image

# Para a escrita
from OpenGL.GLU import *
from OpenGL.GLUT import *

# Para controle dos sons
import pygame
import os


# Variáveis para a música
musica_jogo = None
musica_tocando = False

# Variáveis de Controle das Telas
ESTADO_MENU = 0
ESTADO_INSTRUCOES = 1
ESTADO_JOGO = 2
ESTADO_FIM = 3

# Estado em que o jogo iniciará
estado_atual = ESTADO_MENU

# Vazia, pois a mensagem final pode Game Over ou Você Venceu!
mensagem_final = ""

largura_janela = 800
altura_janela = 600

# As variáveis de textura começam como None porque o OpenGL só consegue criar
# texturas depois que a janela e o contexto gráfico já existem.
textura_jogador = None
textura_coracao = None
textura_inimigo1 = None
textura_inimigo2 = None
textura_cone = None
textura_barreira = None
textura_pista = None
textura_linha_chegada = None

# delta time - Mesmo usado em aula.
# Usamos isso para o jogo rodar em velocidade
# parecida mesmo em computadores diferentes.
dt = 0

# Enquanto jogo_ativo for True, o laço principal continua rodando.
# jogo_ativo = True

# Essa flag evita imprimir "FIM DA CORRIDA" mais de uma vez.
fim_corrida_impresso = False

# Posição em x e y do jogador
pos_x_jogador = -0.15 # mudei de 0.0
pos_y_jogador = -0.75

# O jogador pode bater cinco vezes. Cada vida será desenhada como um coração.
vidas_jogador = 5

# Velocidades principais do jogador e da pista.
velocidade_lateral = 0.7
velocidade_jogador = 0.5
velocidade_base = 1.0
velocidade_maxima = 2.0
velocidade_minima = 0.1
aceleracao = 0.7
desaceleracao = 0.9

# tempo_colisao cria um pequeno intervalo entre batidas para não perder vários corações no mesmo contato.
tempo_colisao = 0

# Medidas usadas para desenhar e calcular a colisão e posição livre dos carros.
largura_carro = 0.12
altura_carro = 0.20
margem_colisao = 0.015

# Dados do movimento visual da pista.
velocidade_pista = 0.8
velocidade_troca_faixa = 0.5
offset_faixa = 0
fase_grama = 0.0

# Quatro pistas para carros e obstáculos. Cada valor reflete a posição no centro de uma pista.
faixas = [
    -0.45,
    -0.15,
     0.15,
     0.45
]

# Três linhas que separam as quatro pistas.
divisorias_faixa = [
    -0.30,
     0.00,
     0.30
]

# Dados sobre a corrida.
distancia_percorrida = 0
comprimento_corrida = 20
distancia_visivel_chegada = 2.0
mostrar_chegada = False
largura_linha_chegada = 1.2
altura_linha_chegada = 0.16

# Listas de entidades/estruturas no jogo.
inimigos = []
qtd_inimigos = 2
ultrapassagens = 0
obstaculos = []
qtd_obstaculos = 5


def init():
    # Cor de fundo caso alguma parte da tela não seja preenchida pela pista.
    glClearColor(0.4, 0.7, 1.0, 1.0)

    # Ativa transparência para PNGs com fundo transparente.
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)


# Mesma função usada em aula
def carregar_textura(caminho):
    # Abre a imagem usando Pillow.
    imagem = Image.open(caminho)

    # OpenGL e imagens comuns contam o eixo Y de formas diferentes;
    # Por isso viramos a imagem para a textura aparecer na orientação certa.
    imagem = imagem.transpose(Image.FLIP_TOP_BOTTOM)

    # Convertemos para RGBA para manter transparência quando existir.
    imgData = imagem.convert("RGBA").tobytes()

    # glGenTextures cria um id para a textura.
    texId = glGenTextures(1)

    # Qual textura usarei passando o id dela
    glBindTexture(GL_TEXTURE_2D, texId)

    # GL_REPEAT permite repetir a textura
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)

    # GL_LINEAR suaviza a textura quando ela é ampliada ou reduzida
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

    # Envia os pixels da imagem para a memória da placa de vídeo
    glTexImage2D(
        GL_TEXTURE_2D,
        0,
        GL_RGBA,
        imagem.width,
        imagem.height,
        0,
        GL_RGBA,
        GL_UNSIGNED_BYTE,
        imgData
    )

    # Desliga a textura atual para evitar afetar desenhos seguintes sem querer.
    glBindTexture(GL_TEXTURE_2D, 0)

    return texId


# Função que retora a área de colisão da estrutura (cone ou barreira)
# Coloquei menor que o tamanho visual do objeto pois estava tendo
# problema da barreira ocupar todas as posições livres da pista
def dimensoes_obstaculo(tipo):
    # Esta função devolve a AREA DE COLISAO, não o tamanho visual
    # A hitbox é menor que a imagem para ignorar partes transparentes.
    if tipo == 0:
        return 0.08, 0.11

    # A barreira precisa ser menor para não bloquear as quatro faixas durante o
    # sorteio de novas posições.
    return 0.15, 0.08


# Função desativada, mas que serve para separar melhor a lógica do código
# comentei também onde ela está sendo usada, a modificação fica simples
# def dimensoes_visuais_obstaculo(tipo):
    # Esta funcao devolve o tamanho que sera desenhado na tela.
    # Ele pode ser maior que a colisao porque a textura tem desenho e bordas.
    # if tipo == 0:
    #     return 0.32, 0.36 # cone esse tamanho está bom

    # return 0.80, 0.56 # barreira esse tamanho está bom


def colisaoQuadradoQuadrado(x1, y1, largura1, altura1, x2, y2, largura2, altura2):
    # Mesma colisão explicada em aula Quadrado X Quadrado usando AABB
    # AABB - Caixa delimitadora (hitbox)
    # A diferença é que nossos objetos guardam a posição pelo CENTRO.
    # Por isso, primeiro transformamos o centro no canto inferior esquerdo.

    # Canto inferior esquerdo do primeiro quadrado.
    esquerda1 = x1 - largura1 / 2
    baixo1 = y1 - altura1 / 2

    # Canto inferior esquerdo do segundo quadrado.
    esquerda2 = x2 - largura2 / 2
    baixo2 = y2 - altura2 / 2

    # x < outro_x + tamanho e x + tamanho > outro_x
    return (
        esquerda1 < esquerda2 + largura2 and
        esquerda1 + largura1 > esquerda2 and
        baixo1 < baixo2 + altura2 and
        baixo1 + altura1 > baixo2
    )


# Função usada para separar melhor a lógica do código
def colide_com_jogador(x, y, largura, altura):
    # Reaproveita a colisão quadrado x quadrado comparando qualquer objeto com
    # o carro controlado pelo jogador.
    return colisaoQuadradoQuadrado(
        x,
        y,
        largura,
        altura,
        pos_x_jogador,
        pos_y_jogador,
        largura_carro + margem_colisao,
        altura_carro + margem_colisao
    )


# Verifica se qualquer posição em x,y está livre (True) ou não (False) indicando colisão
def posicaoLivre(
    x,
    y,
    largura=largura_carro,
    altura=altura_carro,
    ignorar_inimigo=None,
    ignorar_obstaculo=None,
    verificar_jogador=False
):
    # Aqui se verifica a posição livre do jogador com ele mesmo, para não causar bugs
    # Se eu estou verificando o jogador e o colide_com_jogador for True então não verifica
    if verificar_jogador and colide_com_jogador(x, y, largura, altura):
        return False

    # Testa a posicao contra todos os inimigos.
    for inimigo in inimigos:
        # ignorar_inimigo permite testar a proxima posicao de um inimigo sem ele
        # colidir consigo mesmo.

        # Se o inimigo for o mesmo inimigo (na memória) que está sendo avaliado então continue
        # Evita que eu cause colisão de um objeto com ele mesmo (bug)
        if inimigo is ignorar_inimigo:
            continue
        
        # Se for compravado a colisão dos objetos então não temos uma posição livre
        if colisaoQuadradoQuadrado(
            x,
            y,
            largura,
            altura,
            inimigo[0],
            inimigo[1],
            largura_carro + margem_colisao,
            altura_carro + margem_colisao
        ):
            return False

    # Testa a posicao contra todos os obstaculos.
    for obstaculo in obstaculos:
        # ignorar_obstaculo tem o mesmo papel do ignorar_inimigo
        # se o ignorar_obstaculo for o mesmo objeto na memória que o obstaculo da lista de obstaculos
        # então ignore e continue para o próximo obstaculo
        if obstaculo is ignorar_obstaculo:
            continue
        
        # obstaculo[2] pega o tipo de obstáculo entre cone e barreira
        largura_obstaculo, altura_obstaculo = dimensoes_obstaculo(obstaculo[2])
        
        # Se a colisão entre os obstáculos retornar True não tem posição livre
        if colisaoQuadradoQuadrado(
            x,
            y,
            largura,
            altura,
            obstaculo[0],
            obstaculo[1],
            largura_obstaculo + margem_colisao,
            altura_obstaculo + margem_colisao
        ):
            return False

    # Se chegou aqui - Não houve colisão com jogador, inimigos ou obstáculos. Logo a posição está livre
    return True


def sortearPosicaoLivre(y_minimo, y_maximo, tentativas=120):
    # Tenta varias posicoes aleatorias ate encontrar uma pista e uma altura
    # livres para criar inimigo ou obstaculo.
    for _ in range(tentativas):
        x = random.choice(faixas)
        y = random.uniform(y_minimo, y_maximo)

        if posicaoLivre(x, y):
            return x, y

    # Se a tela estiver cheia, colocamos o objeto mais longe para reduzir a
    # chance de nascer sobre outro objeto.
    return random.choice(faixas), y_maximo + 0.8


# Função que calcula qual a faixa mais próxima do objeto analisado
def indice_faixa_mais_proxima(x):
    # Começamos assumindo que a primeira faixa é a mais perto.
    melhor_indice = 0
    menor_distancia = abs(x - faixas[0])

    # Comparamos com as outras faixas uma por uma
    for indice in range(1, len(faixas)):
        distancia = abs(x - faixas[indice])

        if distancia < menor_distancia:
            menor_distancia = distancia
            melhor_indice = indice

    # retorna o índice da lista faixas que representa a faixa mais próxima
    return melhor_indice


# Função que verifica quais são as faixas vizinhas livres
def faixas_vizinhas_livres(x, y, largura, altura, ignorar_inimigo=None):
    # Primeiro descobrimos em qual faixa o objeto está
    indice_atual = indice_faixa_mais_proxima(x)

    # Depois criamos uma lista com as faixas vizinhas possiveis.
    candidatos = []

    if indice_atual > 0:
        candidatos.append(faixas[indice_atual - 1])

    if indice_atual < len(faixas) - 1:
        candidatos.append(faixas[indice_atual + 1])

    # Embaralhar evita que todos os inimigos sempre prefiram o mesmo lado.
    random.shuffle(candidatos)

    # A primeira faixa vizinha livre vira a faixa escolhida.
    for faixa in candidatos:
        if posicaoLivre(
            faixa,
            y,
            largura,
            altura,
            ignorar_inimigo=ignorar_inimigo,
            verificar_jogador=True
        ):
            return faixa

    # None significa que não existe desvio livre neste momento.
    return None


def criarInimigo():
    # Inimigos nascem em posições livres
    # A posição livre é sorteada para um objeto não bugar e entrar dentro de outro.
    x, y = sortearPosicaoLivre(1.2, 4.0)

    # Cada inimigo tem uma pequena variação de velocidade.
    velocidade = random.uniform(velocidade_pista * 0.7, velocidade_pista * 1.3)

    # tempo_decisao controla de quanto em quanto tempo ele pensa em trocar de faixa.
    tempo_decisao = random.uniform(2, 6)

    # tipo_textura alterna entre o carro vermelho e o carro policial
    tipo_textura = random.randint(0, 1)

    inimigos.append([
        x,               # 0 - posicao X
        y,               # 1 - posicao Y
        False,           # 2 - se vai mudar de faixa ou não
        x,               # 3 - destino X da troca de faixa
        tempo_decisao,   # 4 - tempo até decidir de novo
        velocidade,      # 5 - sua velocidade
        tipo_textura     # 6 - qual textura irá usar
    ])


def criarObstaculo():
    # Obstáculos também nascem em posições livres
    x, y = sortearPosicaoLivre(1.2, 4.0)

    # tipo 0 é o cone, tipo 1 é a barreira
    tipo = random.randint(0, 1)

    obstaculos.append([
        x,               # 0 - posicao X
        y,               # 1 - posicao Y
        tipo             # 2 - tipo da textura e do hitbox
    ])


# Funções desativadas, mas que servem para separar melhor a lógica do código
# comentei também onde elas estão sendo usadas, a modificação fica simples
# def preparar_textura(textura):
#     # Liga o uso de textura para o proximo desenho.
#     glEnable(GL_TEXTURE_2D)

#     # Escolhe qual textura sera usada.
#     glBindTexture(GL_TEXTURE_2D, textura)

#     # Branco preserva as cores originais da imagem.
#     glColor3f(1, 1, 1)


# def finalizar_textura():
#     # Desvincula a textura atual
#     glBindTexture(GL_TEXTURE_2D, 0)

#     # Desliga / Desabilita a textura
#     glDisable(GL_TEXTURE_2D)


# Função que desenhar quadrados com ou sem textura
def desenhar_quad_texturizado(x, y, largura, altura, textura, cor_fallback):
    # Move temporariamente a origem para o centro do objeto.
    glPushMatrix()
    glTranslatef(x, y, 0)

    # Verifica o parâmetro textura
    # se tiver textura
    if textura:
        # preparar_textura(textura)

        # Liga o uso de textura para o desenho.
        glEnable(GL_TEXTURE_2D)

        # Escolhe qual textura será usada.
        glBindTexture(GL_TEXTURE_2D, textura)

        # Branco preserva as cores originais da imagem.
        glColor3f(1, 1, 1)
        
    else:
        # Se não tiver textura desabilita o uso e pega as cores do objeto que foram passadas
        glDisable(GL_TEXTURE_2D)
        glColor3f(cor_fallback[0], cor_fallback[1], cor_fallback[2])

    # Desenha o quadrado aplicando a textura nos vértices
    glBegin(GL_QUADS)
    glTexCoord2f(0, 0)
    glVertex2f(-largura / 2, -altura / 2)
    glTexCoord2f(1, 0)
    glVertex2f( largura / 2, -altura / 2)
    glTexCoord2f(1, 1)
    glVertex2f( largura / 2,  altura / 2)
    glTexCoord2f(0, 1)
    glVertex2f(-largura / 2,  altura / 2)
    glEnd()

    # se tiver textura sendo usada
    if textura:
        # finalizar_textura()

        # Desvincula a textura atual
        glBindTexture(GL_TEXTURE_2D, 0)

        # Desliga / Desabilita a textura
        glDisable(GL_TEXTURE_2D)

    # Volta a origem para onde estava antes do glTranslatef.
    glPopMatrix()


# Função que desenha um retângulo
def desenhar_retangulo_texturizado(x1, y1, x2, y2, textura, tex_y_inicio=0, tex_y_fim=1):
    # Esta funcao desenha usando coordenadas absolutas, boa para pista e chegada.
    
    if textura:
        # preparar_textura(textura)

        # Liga o uso de textura para o proximo desenho.
        glEnable(GL_TEXTURE_2D)

        # Escolhe qual textura sera usada.
        glBindTexture(GL_TEXTURE_2D, textura)

    # Branco preserva as cores originais da imagem.
    glColor3f(1, 1, 1)

    glBegin(GL_QUADS)
    glTexCoord2f(0, tex_y_inicio)
    glVertex2f(x1, y1)
    glTexCoord2f(1, tex_y_inicio)
    glVertex2f(x2, y1)
    glTexCoord2f(1, tex_y_fim)
    glVertex2f(x2, y2)
    glTexCoord2f(0, tex_y_fim)
    glVertex2f(x1, y2)
    glEnd()

    if textura:
        # finalizar_textura()

        # Desvincula a textura atual
        glBindTexture(GL_TEXTURE_2D, 0)

        # Desliga / Desabilita a textura
        glDisable(GL_TEXTURE_2D)


def desenharEstradaBase():
    # A base continua existindo para mostrar a ideia geometrica original:
    # primeiro desenhamos grama, asfalto e faixas com primitivas simples.
    altura_grama = 0.20
    inicio = -1.0 - (fase_grama % altura_grama)

    for i in range(12):
        if i % 2 == 0:
            glColor3f(0.08, 0.48, 0.08)
        else:
            glColor3f(0.18, 0.70, 0.16)

        y1 = inicio + i * altura_grama
        y2 = y1 + altura_grama

        glBegin(GL_QUADS)
        glVertex2f(-1, y1)
        glVertex2f(1, y1)
        glVertex2f(1, y2)
        glVertex2f(-1, y2)
        glEnd()

    glColor3f(0.2, 0.2, 0.2)

    glBegin(GL_QUADS)
    glVertex2f(-0.6, -1)
    glVertex2f( 0.6, -1)
    glVertex2f( 0.6,  1)
    glVertex2f(-0.6,  1)
    glEnd()

    glColor3f(1, 1, 1)

    for x in divisorias_faixa:
        y = -1 + offset_faixa

        while y < 1:
            glBegin(GL_QUADS)
            glVertex2f(x - 0.015, y)
            glVertex2f(x + 0.015, y)
            glVertex2f(x + 0.015, y + 0.12)
            glVertex2f(x - 0.015, y + 0.12)
            glEnd()

            y += 0.25


def desenharEstradaTexturizada():
    # A textura da pista cobre a tela inteira.
    # Ela já os elementos como gramas laterais, asfalto e as faixas
    # Seguindo o mesmo padrão da estrada base desenhada.

    # Verifica sem estamos usando textura
    if not textura_pista:
        return

    # O offset vertical muda com a pista para dar sensação de movimento.
    tex_y_inicio = fase_grama
    tex_y_fim = fase_grama + 1

    # A textura repete verticalmente por causa do GL_REPEAT configurado no load.
    desenhar_retangulo_texturizado(
        -1,
        -1,
        1,
        1,
        textura_pista,
        tex_y_inicio,
        tex_y_fim
    )


def desenharEstrada():
    # Mantemos a base e colocamos a textura por cima. Assim a lógica original
    # continua visível no código, mas o resultado final fica mais bonito
    desenharEstradaBase()
    desenharEstradaTexturizada()


def atualizarEstrada():
    global offset_faixa

    # A pista se move mais rápido quando o jogador acelera
    # Logo, as faixas da pista passam de pressa dando uma sensação de velocidade
    offset_faixa -= velocidade_pista * velocidade_jogador * dt

    if offset_faixa < -0.25:
        offset_faixa += 0.25


def atualizarCorrida():
    global distancia_percorrida, mostrar_chegada
    global jogo_ativo, fim_corrida_impresso
    global estado_atual
    global mensagem_final

    # A distância cresce conforme a velocidade atual do jogador.
    distancia_percorrida += velocidade_jogador * dt

    # A linha de chegada só aparece quando o jogador estiver perto o bastante dela
    if distancia_percorrida >= comprimento_corrida - distancia_visivel_chegada:
        mostrar_chegada = True

    # A corrida termina apenas depois que a faixa passa pelo jogador.
    if distancia_percorrida >= comprimento_corrida + 0.35 and not fim_corrida_impresso:
        print("FIM DA CORRIDA")
        fim_corrida_impresso = True
        # jogo_ativo = False
        # Se o jogador passou pela linha de chegada sem morrer, ele venceu
        mensagem_final = "Você Venceu!"
        # altera para a tela de Fim de Jogo
        estado_atual = ESTADO_FIM
            

# Função que calcula a posição da linha de chegada a partir do seu valor em y
# Pois, a linha de chegada é gerada e vem ao encontro do jogador
# quando ele percorre toda a distância da pista
def calcular_y_linha_chegada():
    # Quanto ainda falta para chegar no ponto final da corrida
    distancia_ate_chegada = comprimento_corrida - distancia_percorrida

    # Quando falta distancia_visivel_chegada, a faixa aparece no topo.
    # Quando falta 0, ela está na altura do jogador.
    proporcao_do_caminho = distancia_ate_chegada / distancia_visivel_chegada

    # Limitamos a proporção para não jogar a faixa longe demais na tela
    if proporcao_do_caminho < -0.3:
        proporcao_do_caminho = -0.3

    if proporcao_do_caminho > 1:
        proporcao_do_caminho = 1

    # Interpolação simples entre o jogador e o topo da tela.
    y_no_topo = 1.0
    y_no_jogador = pos_y_jogador
    distancia_visual = y_no_topo - y_no_jogador

    return y_no_jogador + proporcao_do_caminho * distancia_visual

# Função que desenha o retângulo da linha de chegada
def desenharLinhaChegadaBase(y_centro):
    # Linha de Chegada antiga, mantida para caso não queira usar a textura da linha de chegada
    colunas = 10
    linhas = 2
    largura_quadrado = largura_linha_chegada / colunas
    altura_quadrado = altura_linha_chegada / linhas
    y_inicial = y_centro - altura_linha_chegada / 2

    # meio ineficiente gerar a linha de chegada. Em notação Big O
    for linha in range(linhas):
        for coluna in range(colunas):
            if (linha + coluna) % 2 == 0:
                glColor3f(1, 1, 1)
            else:
                glColor3f(0, 0, 0)

            x1 = -0.6 + coluna * largura_quadrado
            x2 = x1 + largura_quadrado
            y1 = y_inicial + linha * altura_quadrado
            y2 = y1 + altura_quadrado

            glBegin(GL_QUADS)
            glVertex2f(x1, y1)
            glVertex2f(x2, y1)
            glVertex2f(x2, y2)
            glVertex2f(x1, y2)
            glEnd()


def desenharLinhaChegada():
    if not mostrar_chegada:
        return

    # Calcula a altura atual da faixa de chegada.
    y_centro = calcular_y_linha_chegada()

    # Se ela já saiu para baixo da tela, não precisa desenhar.
    if y_centro < -1.2:
        return

    # Primeiro desenhamos
    desenharLinhaChegadaBase(y_centro)

    # Se tiver a textura da linha de chegada
    # colocamos a textura por cima, no mesmo retângulo.
    if textura_linha_chegada:
        desenhar_retangulo_texturizado(
            -0.6,
            y_centro - altura_linha_chegada / 2,
            0.6,
            y_centro + altura_linha_chegada / 2,
            textura_linha_chegada
        )


# Funç]ao que é usada para alterar a fase (cor) da grama ao decorrer do jogo
def atualizarGrama():
    global fase_grama

    # A mesma fase que animava a grama agora também anima a textura da pista.
    fase_grama += velocidade_jogador * dt * 0.9


# Função que aplica a lógica de colisão ao carro do jogador
def aplicarColisao():
    global velocidade_jogador, tempo_colisao
    global vidas_jogador, jogo_ativo
    global estado_atual
    global mensagem_final

    # Se ainda estamos no intervalo de proteção, ignoramos nova colisão.
    if tempo_colisao > 0:
        return

    # A batida reduz a velocidade pela metade.
    velocidade_jogador = max(velocidade_minima, velocidade_jogador / 2)

    # Cada batida remove um coração
    vidas_jogador -= 1

    # O cooldown impede perder várias vidas no mesmo contato
    tempo_colisao = 1.0

    if vidas_jogador <= 0:
        mensagem_final = "Game Over"
        estado_atual = ESTADO_FIM

# Função que calcula o tempo em que o carro do jogador está em colisão
# Fazendo com que ele perca corações
def atualizar_tempo_colisao():
    global tempo_colisao

    # O cooldown/tempo de espera diminui com o tempo até chegar a zero.
    if tempo_colisao > 0:
        tempo_colisao -= dt


# Função criada para resolver bug da barreira do jogador contra outros obstáculos e inimigos
def resolver_barreira_jogador(x, y, largura, altura):
    # Se um objeto bate no jogador, ele para antes de atravessar o carro.
    if colide_com_jogador(x, y, largura, altura):
        aplicarColisao()
        y = pos_y_jogador + (altura + altura_carro) / 2 + margem_colisao

    return y


def atualizarInimigos():
    global ultrapassagens

    for inimigo in inimigos:
        x = inimigo[0]
        y = inimigo[1]
        mudando = inimigo[2]
        destino = inimigo[3]
        tempo_decisao = inimigo[4]
        velocidade = inimigo[5]

        # Reduz o tempo até a próxima decisão de troca de faixa.
        tempo_decisao -= dt

        if not mudando and tempo_decisao <= 0:
            tempo_decisao = random.uniform(2, 6)

            # Como random.random gera números entre 0.0 e 1.0
            # Tem 20% de chance de trocar de faixa
            if random.random() < 0.20:
                faixa_livre = faixas_vizinhas_livres(
                    x,
                    y,
                    largura_carro,
                    altura_carro,
                    ignorar_inimigo=inimigo
                )

                if faixa_livre is not None:
                    destino = faixa_livre
                    mudando = True

        # Começa com a nova posicão igual a atual.
        novo_x = x

        # Se estiver mudando de faixa, aproximamos o X do destino aos poucos.
        if mudando:
            if destino > x:
                novo_x = min(destino, x + velocidade_troca_faixa * dt)
            elif destino < x:
                novo_x = max(destino, x - velocidade_troca_faixa * dt)

            # se a diferença do destino com o novo_x calculado for pequena, então não mude de faixa
            if abs(destino - novo_x) < 0.02:
                novo_x = destino
                mudando = False

        # Movimento vertical - inimigos descem em direção ao jogador
        novo_y = y - velocidade * velocidade_jogador * dt

        # Se bater no jogador, para antes de atravessar.
        novo_y = resolver_barreira_jogador(
            novo_x,
            novo_y,
            largura_carro,
            altura_carro
        )

        # Antes de aceitar a nova posição precisa verificar se ela realmente está livre
        if not posicaoLivre(
            novo_x,
            novo_y,
            largura_carro,
            altura_carro,
            ignorar_inimigo=inimigo,
            verificar_jogador=True
        ):
            faixa_livre = faixas_vizinhas_livres(
                # Posição nos eixos
                x,
                y,
                # dimensões do carro
                largura_carro,
                altura_carro,
                ignorar_inimigo=inimigo
            )

            if faixa_livre is not None:
                destino = faixa_livre
                mudando = True

            # Se não existe caminho livre neste frame, o inimigo fica na mesma posição / faixa
            novo_x = x
            novo_y = y

        # Quando sai da tela em -y, o inimigo volta para cima +y em posição livre
        if novo_y < -1.3:
            ultrapassagens += 1
            # A nova posição que o carro vai estar precisa estar livre
            novo_x, novo_y = sortearPosicaoLivre(1.5, 4.0)
            mudando = False
            # Destino recebe a nova posição, que pode levar a trocar de faixa ou não
            destino = novo_x
            # Tempo é um número float aleatório entre 2 e 6
            tempo_decisao = random.uniform(2, 6)
            # Velocidade é aleatória baseada na velocidade que a pista estiver
            velocidade = random.uniform(
                velocidade_pista * 0.7,
                velocidade_pista * 1.3
            )

            # Para randomizar o tipo de textura que irá usar (carro vermelho ou policial) 
            inimigo[6] = random.randint(0, 1)

        # Nova posição
        inimigo[0] = novo_x
        inimigo[1] = novo_y
        # Se está mudando de faixa ou não
        inimigo[2] = mudando
        # Qual a faixa de destino
        inimigo[3] = destino
        # Tempo para decidir mudar de faixa
        inimigo[4] = tempo_decisao
        # Guarda sua velocidade
        inimigo[5] = velocidade


def atualizarObstaculos():
    for obstaculo in obstaculos:
        largura, altura = dimensoes_obstaculo(obstaculo[2])

        # Obstaculos descem conforme a velocidade do jogador.
        novo_y = obstaculo[1] - velocidade_jogador * dt

        # Obstaculo tambem nao atravessa o jogador.
        novo_y = resolver_barreira_jogador(obstaculo[0], novo_y, largura, altura)

        if posicaoLivre(
            obstaculo[0],
            novo_y,
            largura,
            altura,
            ignorar_obstaculo=obstaculo,
            verificar_jogador=True
        ):
            obstaculo[1] = novo_y

        # Saiu da tela: volta para cima.
        if obstaculo[1] < -2.0:
            x, y = sortearPosicaoLivre(1.2, 4.0)
            obstaculo[0] = x
            obstaculo[1] = y
            obstaculo[2] = random.randint(0, 1)


# Função que controla o teclado
def entrada(window):
    global pos_x_jogador, velocidade_jogador

    if glfw.get_key(window, glfw.KEY_UP) == glfw.PRESS:
        velocidade_jogador += aceleracao * dt
    else:
        if velocidade_jogador > velocidade_base:
            velocidade_jogador -= desaceleracao * dt
        else: #if velocidade_jogador < velocidade_base:
            velocidade_jogador += (desaceleracao * 0.35) * dt

    # Controle da velocidade
    if velocidade_jogador < velocidade_minima:
        velocidade_jogador = velocidade_minima

    if velocidade_jogador > velocidade_maxima:
        velocidade_jogador = velocidade_maxima

    novo_x = pos_x_jogador

    if glfw.get_key(window, glfw.KEY_LEFT) == glfw.PRESS:
        novo_x -= velocidade_lateral * dt

    if glfw.get_key(window, glfw.KEY_RIGHT) == glfw.PRESS:
        novo_x += velocidade_lateral * dt

    # Limites laterais da pista
    if novo_x < -0.50:
        novo_x = -0.50

    if novo_x > 0.52:
        novo_x = 0.52

    # O jogador só muda para a nova posição se ela não estiver ocupada.
    if posicaoLivre(
        novo_x,
        pos_y_jogador,
        largura_carro,
        altura_carro,
        verificar_jogador=False
    ):
        pos_x_jogador = novo_x

    # Se a nova posição do jogador menos a posição atual for menor que 0.001
    # quer dizer que está próximo demais do objeto e aplica a colisão
    elif abs(novo_x - pos_x_jogador) > 0.001:
        aplicarColisao()


# Função que pega o clique do mouse na tela
def clique_mouse(window, botao, acao, mods):

    global estado_atual

    if botao == glfw.MOUSE_BUTTON_LEFT and acao == glfw.PRESS:
        
        x, y = glfw.get_cursor_pos(window)

        # conversor de coordenadas, pixels 800x600 para -1 a 1 do OpenGL
        # Porém o Y normalmente começa no topo e cresce para baixo, sendo necessário inverter ele
        # mesmo usado em aula
        x = (x / largura_janela) * 2 - 1
        y = -((y / altura_janela) * 2 - 1)

        # Controle dos Estados - Telas
        # Verifica conforme a área definida no desenho dos botões
        if estado_atual == ESTADO_MENU:

            if -0.20 <= x <= 0.20 and 0.05 <= y <= 0.20:
                estado_atual = ESTADO_INSTRUCOES

            elif -0.20 <= x <= 0.20 and -0.20 <= y <= -0.05:
                glfw.set_window_should_close(window, True)

        elif estado_atual == ESTADO_INSTRUCOES:

            if -0.20 <= x <= 0.20 and -0.70 <= y <= -0.55:

                reiniciar_jogo()

                estado_atual = ESTADO_JOGO

        elif estado_atual == ESTADO_FIM:

            if -0.30 <= x <= 0.30 and -0.35 <= y <= -0.20:

                estado_atual = ESTADO_MENU


# Função responsável por detectar colisão do jogador com os objetos
def verificarColisoesJogador():
    # Confere se algum inimigo ficou encostado no jogador.
    for inimigo in inimigos:
        if colide_com_jogador(
            inimigo[0],
            inimigo[1],
            largura_carro,
            altura_carro
        ):
            aplicarColisao()
            inimigo[1] = pos_y_jogador + altura_carro + margem_colisao
            return

    # Confere se algum obstáculo ficou encostado no jogador.
    for obstaculo in obstaculos:
        largura, altura = dimensoes_obstaculo(obstaculo[2])

        if colide_com_jogador(obstaculo[0], obstaculo[1], largura, altura):
            aplicarColisao()
            obstaculo[1] = pos_y_jogador + (altura + altura_carro) / 2 + margem_colisao
            return


# Função que desenha o carro do jogador
def desenharCarro(x, y, textura, cor_fallback):
    desenhar_quad_texturizado(
        x,
        y,
        largura_carro,
        altura_carro,
        textura,
        cor_fallback
    )


def desenharObstaculo(x, y, tipo):
    # largura, altura = dimensoes_visuais_obstaculo(tipo)

    # Tipo traz consigo um número aleatório de 0 (cone) ou 1 (bareira)
    # Tamanho de cada obstáculo
    if tipo == 0:
        largura, altura =  0.32, 0.36 # cone esse tamanho está bom
    else:
        largura, altura =  0.80, 0.56 # barreira esse tamanho está bom
    
    # Textura de cada obstáculo
    if tipo == 0:
        textura = textura_cone
    else:
        textura = textura_barreira
    
    # Os obstáculos são desenhados como quadrados
    desenhar_quad_texturizado(
        # posição x,y
        x,
        y,
        # tamanhos
        largura,
        altura,
        # qual textura irá usar 0 = cone, 1 = barreira
        textura,
        (1.0, 0.86, 0.05) # para a cor fallback sem utilizar textura
    )


def desenharVidas():
    # Os corações ficam no canto superior esquerdo como limite de batidas.
    for i in range(vidas_jogador):
        # os corações são desenhados como quadrados
        desenhar_quad_texturizado(
            # posição x,y
            -0.92 + i * 0.09,
            0.90,
            # tamanhos
            0.07,
            0.07,
            # chama a textura do objeto
            textura_coracao,
            # passa uma cor
            (0, 0, 1)
        )


def render():
    # Primeiro desenha o cenário
    desenharEstrada()
    desenharLinhaChegada()

    # Depois os obstáculos, inimigos, o carro do jogador e os corações.
    for obstaculo in obstaculos:
        desenharObstaculo(obstaculo[0], obstaculo[1], obstaculo[2])

    for inimigo in inimigos:
        if inimigo[6] == 0: # a sexta posição de inimigo é o tipo que define a textura
            textura = textura_inimigo1
        else:
            textura = textura_inimigo2
        
        desenharCarro(inimigo[0], inimigo[1], textura, (1, 0, 0))

    desenharCarro(pos_x_jogador, pos_y_jogador, textura_jogador, (0, 0, 1))
    desenharVidas()

# Função de carregar as texturas para não ficar tudo na main
def carregar_texturas():
    global textura_jogador, textura_coracao
    global textura_inimigo1, textura_inimigo2
    global textura_cone, textura_barreira
    global textura_pista, textura_linha_chegada

    # carregamento das texturas como na aula
    textura_jogador = carregar_textura("texturas/carroVerde1.png")
    textura_coracao = carregar_textura("texturas/coracaoCheio.png")
    textura_inimigo1 = carregar_textura("texturas/carroVermelho1.png")
    textura_inimigo2 = carregar_textura("texturas/carroPolicia1.png")
    textura_barreira = carregar_textura("texturas/barreiraAmarela.png")
    textura_cone = carregar_textura("texturas/cone.png")
    textura_linha_chegada = carregar_textura("texturas/linhaChegada.jpg")

    # A pista pode ter textura de grama ou deserto
    if random.randint(0, 1) == 0:
        textura_pista = carregar_textura("texturas/asfalto_com_grama_4_pistas.png")
    else:
        textura_pista = carregar_textura("texturas/asfalto_deserto_4_pistas.png")


# Função de Desenhar Texto usando GLUT, passando uma fonte padrão do GLUT
def desenharTexto(x, y, texto, fonte=GLUT_BITMAP_HELVETICA_18):

    glColor3f(1, 1, 1)

    # Define onde o primeiro caractere da palavra será desenhado
    glRasterPos2f(x, y)

    # Percorre cada caractere
    for letra in texto:
        # Desenha a letra a partir do código ASCII
        glutBitmapCharacter(fonte, ord(letra))


# Desenho dos botões na Tela Inicial
def desenharBotao(x, y, largura, altura, texto):

    glColor3f(0.15, 0.15, 0.15)

    # Desenha o botão a partir de um quadrado
    glBegin(GL_QUADS)
    glVertex2f(x, y)
    glVertex2f(x + largura, y)
    glVertex2f(x + largura, y + altura)
    glVertex2f(x, y + altura)
    glEnd()

    glColor3f(1, 1, 1)

    # Faz as bordas do botão usando linhas
    glBegin(GL_LINE_LOOP)
    glVertex2f(x, y)
    glVertex2f(x + largura, y)
    glVertex2f(x + largura, y + altura)
    glVertex2f(x, y + altura)
    glEnd()

    # Desenha e Posiciona o texto no botão
    desenharTexto(
        x + largura * 0.30,
        y + altura * 0.45,
        texto
    )


# Tela do Menu - Inicial
def render_menu():

    glClearColor(0.05, 0.05, 0.08, 1)
    glClear(GL_COLOR_BUFFER_BIT)

    # Chama função de desenhar texto para escrever o nome do jogo
    desenharTexto(
        -0.22,
        0.45,
        "TOPGEZ GAME",
        GLUT_BITMAP_TIMES_ROMAN_24
    )

    # Chama função de desenhar o botão que terá a legenda Iniciar
    desenharBotao(
        -0.20,
        0.05,
        0.40,
        0.15,
        "Iniciar"
    )

    # O mesmo porém com legenda de Sair
    desenharBotao(
        -0.20,
        -0.20,
        0.40,
        0.15,
        "Sair"
    )


# Tela de Instruções - Após clicar no botão Iniciar da Tela Menu
# Irá exibir as Instruções Principais, falando dos comandos e objetivo
def render_instrucoes():

    glClearColor(0.05, 0.05, 0.08, 1)
    glClear(GL_COLOR_BUFFER_BIT)

    # Chama função de desenhar texto com a legenda Controles e fonte diferente
    desenharTexto(
        -0.22,
        0.70,
        "CONTROLES",
        GLUT_BITMAP_TIMES_ROMAN_24
    )

    # Chama o desenhar texto informando os controles e objetivo
    desenharTexto(-0.55, 0.40, "Seta Cima: Acelera")
    desenharTexto(-0.55, 0.25, "Seta Baixo: Desacelera")
    desenharTexto(-0.55, 0.10, "Seta Esquerda: Move para esquerda")
    desenharTexto(-0.55, -0.05, "Seta Direita: Move para direita")
    desenharTexto(-0.55, -0.35, "Objetivo: Passe da linha de chegada sem morrer")
    desenharBotao(-0.20, -0.70, 0.40, 0.15, "Comecar")


# Tela final que irá aparecer após o jogador terminar o jogo
def render_fim_jogo():

    glClearColor(0.05, 0.05, 0.08, 1)
    glClear(GL_COLOR_BUFFER_BIT)

    # Chama função de desenhar texto com legenda e fonte diferente
    desenharTexto(
        -0.25,
        0.30,
        "FIM DE JOGO",
        GLUT_BITMAP_TIMES_ROMAN_24
    )

    # Exibe a mensagem_final, que pode ser Game Over ou Você Venceu!
    desenharTexto(
        -0.20,
        0.05,
        mensagem_final
    )

    # Desenha o botão para voltar a tela inicial de menu, criando um loop
    desenharBotao(
        -0.30,
        -0.35,
        0.60,
        0.15,
        "Voltar ao Menu"
    )


# Função que reinicia o jogo
def reiniciar_jogo():

    global vidas_jogador
    global velocidade_jogador
    global distancia_percorrida
    global mostrar_chegada
    global jogo_ativo
    global fim_corrida_impresso
    global ultrapassagens
    global pos_x_jogador

    # Atualiza as variáveis globais novamente
    vidas_jogador = 5

    velocidade_jogador = velocidade_base

    distancia_percorrida = 0

    mostrar_chegada = False

    jogo_ativo = True

    fim_corrida_impresso = False

    ultrapassagens = 0

    pos_x_jogador = -0.15

    inimigos.clear()
    obstaculos.clear()

    for _ in range(qtd_inimigos):
        criarInimigo()

    for _ in range(qtd_obstaculos):
        criarObstaculo()


# Função de inicialização do áudio do jogo - música tema
def init_audio():
    global musica_jogo

    # Usando a biblioteca pygame
    pygame.mixer.init()

    caminho_musica = os.path.join("sons", "musicaTema.mp3")

    pygame.mixer.music.load(caminho_musica)
    pygame.mixer.music.set_volume(0.5)  # 0.0 a 1.0


# Função que deixa a música tocando em loop
def tocar_musica_jogo():
    global musica_tocando

    if not musica_tocando:
        pygame.mixer.music.play(-1)  # loop infinito
        musica_tocando = True

# Função que faz a música parar mesmo se estiver em loop
def parar_musica():
    global musica_tocando

    pygame.mixer.music.stop()
    musica_tocando = False


def main():
    global dt

    # inicia o glfw
    if not glfw.init():
        return

    window = glfw.create_window(800, 600, "TopGEz", None, None)


    if not window:
        glfw.terminate()
        return

    glfw.make_context_current(window)

    # inicia o glut
    glutInit()

    # inicia o áudio com pygame
    init_audio()
    
    glfw.set_mouse_button_callback(window, clique_mouse)

    init()
    carregar_texturas()

    # Carregas os inimigos e obstáculos respeitando suas quantidades
    for _ in range(qtd_inimigos):
        criarInimigo()

    for _ in range(qtd_obstaculos):
        criarObstaculo()

    tempo_anterior = glfw.get_time()

    print("\nPara jogar Utilize as Setas do seu Teclado")
    print("Movimento horizontal: Seta para Direita, Seta para Esquerda")
    print("Aceleração: Seta para Cima, Desaceleração: Seta para Baixo\n")

    # enquanto a janela não for fechada
    while not glfw.window_should_close(window):
        
        glClear(GL_COLOR_BUFFER_BIT)

        # Cálculo do Delta Time igual ao usado em aulas
        tempo_atual = glfw.get_time()
        dt = tempo_atual - tempo_anterior
        tempo_anterior = tempo_atual

        glfw.poll_events()

        # Controle de Estados por causa das Telas de Menu - Instruções - Jogo - Fim 
        if estado_atual == ESTADO_MENU:

            render_menu()

            # Chama a função para começar a música quando o jogo estiver na tela de Menu
            tocar_musica_jogo()

        elif estado_atual == ESTADO_INSTRUCOES:

            render_instrucoes()

        elif estado_atual == ESTADO_JOGO:

            parar_musica()

            entrada(window)

            atualizar_tempo_colisao()

            atualizarEstrada()

            atualizarGrama()

            atualizarCorrida()

            atualizarObstaculos()

            atualizarInimigos()

            verificarColisoesJogador()

            render()

        elif estado_atual == ESTADO_FIM:

            render_fim_jogo()

        glfw.swap_buffers(window)

    glfw.terminate()


if __name__ == "__main__":
    main()
