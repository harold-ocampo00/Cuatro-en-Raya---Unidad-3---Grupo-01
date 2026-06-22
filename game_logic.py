"""
game_logic.py
--------------------------------------------------------
Logica del juego Conecta 4 (4 en raya) y algoritmos de
busqueda entre adversarios: Minimax y Minimax con Poda Alfa-Beta.

Marco teorico (Unidad 3 - Busqueda en juegos):
- El juego se modela como un ARBOL DE JUEGO donde cada nivel
  alterna entre el jugador MAX (la IA, busca maximizar su utilidad)
  y el jugador MIN (el humano, desde el punto de vista de la IA,
  se asume que intenta minimizar la utilidad de la IA).
- Como Conecta 4 tiene un espacio de estados gigantesco
  (~4.5 x 10^12 posiciones posibles en un tablero 7x6), NO es
  viable explorar el arbol completo hasta los nodos terminales
  como se podria hacer en Tres en Raya. Por eso se usa:
    1) BUSQUEDA CON PROFUNDIDAD LIMITADA (depth-limited search)
    2) Una FUNCION DE EVALUACION HEURISTICA que estima que tan
       buena es una posicion intermedia (no solo +1/-1/0 al final)
    3) PODA ALFA-BETA para descartar ramas que no pueden mejorar
       la decision ya encontrada, sin perder optimalidad respecto
       al mismo Minimax con la misma profundidad y heuristica.
--------------------------------------------------------
"""

import math
import random

# ----------------------------------------------------------------
# Configuracion del tablero
# ----------------------------------------------------------------
FILAS = 6
COLUMNAS = 7
EN_RAYA = 4  # cuantas fichas seguidas se necesitan para ganar

VACIO = 0
HUMANO = 1
IA = 2


# ----------------------------------------------------------------
# Representacion y manipulacion del tablero
# ----------------------------------------------------------------
def crear_tablero():
    """Crea un tablero vacio de FILAS x COLUMNAS."""
    return [[VACIO for _ in range(COLUMNAS)] for _ in range(FILAS)]


def columnas_validas(tablero):
    """Devuelve la lista de columnas donde aun se puede soltar una ficha
    (la fila superior, fila 0, esta vacia en esa columna)."""
    return [c for c in range(COLUMNAS) if tablero[0][c] == VACIO]


def proxima_fila_libre(tablero, col):
    """Por gravedad, la ficha cae hasta la fila mas baja disponible."""
    for fila in range(FILAS - 1, -1, -1):
        if tablero[fila][col] == VACIO:
            return fila
    return None  # columna llena


def soltar_ficha(tablero, fila, col, pieza):
    """Devuelve una COPIA del tablero con la ficha colocada (no muta el original,
    esto es clave para que la exploracion del arbol de busqueda no se corrompa)."""
    nuevo = [fila_act.copy() for fila_act in tablero]
    nuevo[fila][col] = pieza
    return nuevo


def tablero_lleno(tablero):
    return len(columnas_validas(tablero)) == 0


# ----------------------------------------------------------------
# Deteccion de victoria
# ----------------------------------------------------------------
def hay_ganador(tablero, pieza):
    """Revisa las 4 direcciones posibles: horizontal, vertical y las
    dos diagonales, buscando 4 fichas consecutivas de 'pieza'."""

    # Horizontal
    for f in range(FILAS):
        for c in range(COLUMNAS - 3):
            if all(tablero[f][c + i] == pieza for i in range(4)):
                return True

    # Vertical
    for f in range(FILAS - 3):
        for c in range(COLUMNAS):
            if all(tablero[f + i][c] == pieza for i in range(4)):
                return True

    # Diagonal ascendente ( / )
    for f in range(3, FILAS):
        for c in range(COLUMNAS - 3):
            if all(tablero[f - i][c + i] == pieza for i in range(4)):
                return True

    # Diagonal descendente ( \ )
    for f in range(FILAS - 3):
        for c in range(COLUMNAS - 3):
            if all(tablero[f + i][c + i] == pieza for i in range(4)):
                return True

    return False


def celdas_ganadoras(tablero, pieza):
    """Devuelve la lista de coordenadas (fila, col) de la jugada ganadora,
    util solo para resaltar visualmente en la interfaz."""
    coords = []

    for f in range(FILAS):
        for c in range(COLUMNAS - 3):
            if all(tablero[f][c + i] == pieza for i in range(4)):
                coords.append([(f, c + i) for i in range(4)])

    for f in range(FILAS - 3):
        for c in range(COLUMNAS):
            if all(tablero[f + i][c] == pieza for i in range(4)):
                coords.append([(f + i, c) for i in range(4)])

    for f in range(3, FILAS):
        for c in range(COLUMNAS - 3):
            if all(tablero[f - i][c + i] == pieza for i in range(4)):
                coords.append([(f - i, c + i) for i in range(4)])

    for f in range(FILAS - 3):
        for c in range(COLUMNAS - 3):
            if all(tablero[f + i][c + i] == pieza for i in range(4)):
                coords.append([(f + i, c + i) for i in range(4)])

    return coords[0] if coords else []


def es_estado_terminal(tablero):
    """Un estado es terminal si alguien gano o el tablero esta lleno (empate)."""
    return hay_ganador(tablero, HUMANO) or hay_ganador(tablero, IA) or tablero_lleno(tablero)


# ----------------------------------------------------------------
# Funcion de evaluacion heuristica
# ----------------------------------------------------------------
def _evaluar_ventana(ventana, pieza):
    """Asigna un puntaje a un grupo de 4 celdas consecutivas (ventana)
    desde el punto de vista de 'pieza'. Esta es la heuristica que permite
    cortar la busqueda antes de llegar al final del juego."""
    oponente = HUMANO if pieza == IA else IA
    puntaje = 0

    if ventana.count(pieza) == 4:
        puntaje += 100
    elif ventana.count(pieza) == 3 and ventana.count(VACIO) == 1:
        puntaje += 5
    elif ventana.count(pieza) == 2 and ventana.count(VACIO) == 2:
        puntaje += 2

    if ventana.count(oponente) == 3 and ventana.count(VACIO) == 1:
        puntaje -= 4

    return puntaje


def evaluar_posicion(tablero, pieza):
    """Suma el puntaje heuristico de TODAS las ventanas de 4 casillas
    (horizontales, verticales y diagonales), mas un bono por controlar
    la columna central (estrategicamente la mas valiosa en Conecta 4,
    porque participa en mas combinaciones ganadoras posibles)."""
    puntaje = 0

    # Bono por columna central
    col_central = [tablero[f][COLUMNAS // 2] for f in range(FILAS)]
    puntaje += col_central.count(pieza) * 3

    # Horizontal
    for f in range(FILAS):
        fila_vals = tablero[f]
        for c in range(COLUMNAS - 3):
            ventana = fila_vals[c:c + 4]
            puntaje += _evaluar_ventana(ventana, pieza)

    # Vertical
    for c in range(COLUMNAS):
        col_vals = [tablero[f][c] for f in range(FILAS)]
        for f in range(FILAS - 3):
            ventana = col_vals[f:f + 4]
            puntaje += _evaluar_ventana(ventana, pieza)

    # Diagonal ascendente
    for f in range(FILAS - 3):
        for c in range(COLUMNAS - 3):
            ventana = [tablero[f + i][c + i] for i in range(4)]
            puntaje += _evaluar_ventana(ventana, pieza)

    # Diagonal descendente
    for f in range(FILAS - 3):
        for c in range(COLUMNAS - 3):
            ventana = [tablero[f + 3 - i][c + i] for i in range(4)]
            puntaje += _evaluar_ventana(ventana, pieza)

    return puntaje


# ----------------------------------------------------------------
# MINIMAX (sin poda) - explora siempre TODAS las ramas hasta la
# profundidad limite. Sirve como linea base para comparar eficiencia.
# ----------------------------------------------------------------
def minimax(tablero, profundidad, maximizando, estadisticas):
    """
    Devuelve (mejor_columna, valor_heuristico).
    'estadisticas' es un diccionario mutable {'nodos': int} que se va
    incrementando para poder medir cuantos nodos del arbol se visitaron.
    """
    estadisticas['nodos'] += 1
    columnas = columnas_validas(tablero)
    terminal = es_estado_terminal(tablero)

    if profundidad == 0 or terminal:
        if terminal:
            if hay_ganador(tablero, IA):
                return (None, 1_000_000_000)
            elif hay_ganador(tablero, HUMANO):
                return (None, -1_000_000_000)
            else:
                return (None, 0)  # empate
        else:
            return (None, evaluar_posicion(tablero, IA))

    if maximizando:  # turno de la IA (MAX)
        mejor_valor = -math.inf
        mejor_col = random.choice(columnas)
        for col in columnas:
            fila = proxima_fila_libre(tablero, col)
            nuevo_tablero = soltar_ficha(tablero, fila, col, IA)
            _, valor = minimax(nuevo_tablero, profundidad - 1, False, estadisticas)
            if valor > mejor_valor:
                mejor_valor = valor
                mejor_col = col
        return mejor_col, mejor_valor

    else:  # turno del humano (MIN, desde la perspectiva de la IA)
        mejor_valor = math.inf
        mejor_col = random.choice(columnas)
        for col in columnas:
            fila = proxima_fila_libre(tablero, col)
            nuevo_tablero = soltar_ficha(tablero, fila, col, HUMANO)
            _, valor = minimax(nuevo_tablero, profundidad - 1, True, estadisticas)
            if valor < mejor_valor:
                mejor_valor = valor
                mejor_col = col
        return mejor_col, mejor_valor


# ----------------------------------------------------------------
# MINIMAX CON PODA ALFA-BETA
# alfa = la mejor (mayor) garantia que MAX tiene hasta el momento
# beta  = la mejor (menor) garantia que MIN tiene hasta el momento
# Si en algun punto alfa >= beta, la rama se "poda" (se descarta)
# porque ningun jugador racional la elegiria: ya existe una opcion
# mejor en otra rama explorada antes.
# ----------------------------------------------------------------
def minimax_alfa_beta(tablero, profundidad, alfa, beta, maximizando, estadisticas):
    """
    Misma idea que minimax(), pero con poda.
    'estadisticas' = {'nodos': int, 'podas': int}
    """
    estadisticas['nodos'] += 1
    columnas = columnas_validas(tablero)
    terminal = es_estado_terminal(tablero)

    if profundidad == 0 or terminal:
        if terminal:
            if hay_ganador(tablero, IA):
                return (None, 1_000_000_000)
            elif hay_ganador(tablero, HUMANO):
                return (None, -1_000_000_000)
            else:
                return (None, 0)
        else:
            return (None, evaluar_posicion(tablero, IA))

    if maximizando:
        mejor_valor = -math.inf
        mejor_col = random.choice(columnas)
        for col in columnas:
            fila = proxima_fila_libre(tablero, col)
            nuevo_tablero = soltar_ficha(tablero, fila, col, IA)
            _, valor = minimax_alfa_beta(nuevo_tablero, profundidad - 1, alfa, beta, False, estadisticas)
            if valor > mejor_valor:
                mejor_valor = valor
                mejor_col = col
            alfa = max(alfa, mejor_valor)
            if alfa >= beta:
                estadisticas['podas'] += 1
                break  # poda: el humano (MIN) ya tiene una alternativa mejor en otro lado
        return mejor_col, mejor_valor

    else:
        mejor_valor = math.inf
        mejor_col = random.choice(columnas)
        for col in columnas:
            fila = proxima_fila_libre(tablero, col)
            nuevo_tablero = soltar_ficha(tablero, fila, col, HUMANO)
            _, valor = minimax_alfa_beta(nuevo_tablero, profundidad - 1, alfa, beta, True, estadisticas)
            if valor < mejor_valor:
                mejor_valor = valor
                mejor_col = col
            beta = min(beta, mejor_valor)
            if alfa >= beta:
                estadisticas['podas'] += 1
                break  # poda: la IA (MAX) ya tiene una alternativa mejor en otro lado
        return mejor_col, mejor_valor


# ----------------------------------------------------------------
# Conversion del valor heuristico a una probabilidad de victoria
# ----------------------------------------------------------------
# El "valor heuristico" que devuelve Minimax/Alfa-Beta no tiene una
# escala fija ni un limite natural (puede ser 7, -23, 1000000000...),
# por lo que no es directamente interpretable como "% de chances de
# ganar". Para volverlo intuitivo, se aplica una funcion SIGMOIDE,
# que aplasta cualquier numero real al rango (0%, 100%):
#
#               1
#   P(victoria) = ------------------     (creciente, centrada en 0)
#               1 + e^(-valor/k)
#
# - Si valor = 0 (posicion equilibrada)  -> 50%
# - Si valor > 0 (favorece a la IA)      -> tiende a 100%
# - Si valor < 0 (favorece al humano)    -> tiende a 0%
# - 'k' controla que tan rapido sube/baja la probabilidad; se calibro
#   de forma empirica observando los valores tipicos que entrega la
#   heuristica de evaluar_posicion() en partidas reales.
# - Los estados TERMINALES (valor = +-1,000,000,000, es decir, una
#   victoria o derrota ya detectada dentro del horizonte de busqueda)
#   se reportan directamente como 100% o 0%, sin pasar por la sigmoide.
VICTORIA_DETECTADA = 1_000_000
K_SIGMOIDE = 25.0


def valor_a_probabilidad(valor, k=K_SIGMOIDE):
    """Convierte un valor heuristico en un porcentaje (0-100) de
    probabilidad estimada de que la IA termine ganando la partida."""
    if valor >= VICTORIA_DETECTADA:
        return 100.0
    if valor <= -VICTORIA_DETECTADA:
        return 0.0

    # Se acota el valor antes de la exponencial solo para evitar
    # desbordes numericos; no cambia el resultado practico porque
    # para |valor| > 300 la sigmoide ya esta saturada cerca de 0% o 100%.
    valor_acotado = max(min(valor, 300), -300)
    probabilidad = 1 / (1 + math.exp(-valor_acotado / k))
    return round(probabilidad * 100, 1)


# ----------------------------------------------------------------
# Funcion de conveniencia que la interfaz (app.py) usa para pedirle
# una jugada a la IA, midiendo metricas de desempeno.
# ----------------------------------------------------------------
def elegir_jugada_ia(tablero, profundidad, algoritmo):
    """
    algoritmo: 'minimax' o 'alfa_beta'
    Devuelve un diccionario con: columna, valor, probabilidad, nodos, podas, tiempo
    """
    import time

    inicio = time.perf_counter()

    if algoritmo == 'minimax':
        estadisticas = {'nodos': 0}
        col, valor = minimax(tablero, profundidad, True, estadisticas)
        podas = None
    else:  # alfa_beta
        estadisticas = {'nodos': 0, 'podas': 0}
        col, valor = minimax_alfa_beta(tablero, profundidad, -math.inf, math.inf, True, estadisticas)
        podas = estadisticas['podas']

    fin = time.perf_counter()

    return {
        'columna': col,
        'valor': valor,
        'probabilidad': valor_a_probabilidad(valor),
        'nodos': estadisticas['nodos'],
        'podas': podas,
        'tiempo': fin - inicio,
    }
