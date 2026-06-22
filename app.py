"""
app.py
--------------------------------------------------------
Interfaz Streamlit para jugar Conecta 4 (Humano vs IA).

La IA puede pensar con:
  - Minimax (sin poda)
  - Minimax con Poda Alfa-Beta

La app registra, para cada jugada de la IA, cuantos nodos del
arbol de juego explora y cuanto tiempo tarda, y permite comparar
ambos algoritmos sobre el MISMO tablero para evidenciar la
ganancia en eficiencia que aporta la poda alfa-beta sin perder
la calidad de la decision (misma jugada, mismo valor heuristico).
--------------------------------------------------------
"""

import time
import pandas as pd
import streamlit as st

import game_logic as gl

st.set_page_config(page_title="Conecta 4 - Busqueda entre Adversarios", page_icon="🔴", layout="wide")

# ----------------------------------------------------------------
# Estado de sesion
# ----------------------------------------------------------------
if "tablero" not in st.session_state:
    st.session_state.tablero = gl.crear_tablero()
    st.session_state.turno = gl.HUMANO
    st.session_state.juego_terminado = False
    st.session_state.ganador = None
    st.session_state.celdas_ganadoras = []
    st.session_state.historial = []  # lista de dicts con cada jugada de la IA
    st.session_state.ultimo_pensamiento = None


def reiniciar_juego():
    st.session_state.tablero = gl.crear_tablero()
    st.session_state.turno = gl.HUMANO
    st.session_state.juego_terminado = False
    st.session_state.ganador = None
    st.session_state.celdas_ganadoras = []
    st.session_state.historial = []
    st.session_state.ultimo_pensamiento = None


# ----------------------------------------------------------------
# Barra lateral: configuracion y teoria
# ----------------------------------------------------------------
st.sidebar.title("⚙️ Configuracion")

algoritmo = st.sidebar.radio(
    "Algoritmo de busqueda de la IA",
    options=["alfa_beta", "minimax"],
    format_func=lambda x: "Poda Alfa-Beta" if x == "alfa_beta" else "Minimax (sin poda)",
)

profundidad = st.sidebar.slider(
    "Profundidad de busqueda (jugadas hacia adelante)",
    min_value=1, max_value=7, value=5,
    help="Profundidad mas alta = IA mas fuerte, pero explora muchos mas nodos y tarda mas."
)

st.sidebar.button("🔄 Reiniciar partida", on_click=reiniciar_juego, use_container_width=True)

with st.sidebar.expander("📘 Marco teórico"):
    st.markdown(
        """
**Busqueda entre adversarios:** el juego se modela como un arbol
donde se alternan dos jugadores: **MAX** (la IA, maximiza su utilidad)
y **MIN** (el humano, se asume que minimiza la utilidad de la IA).

**Minimax:** explora el arbol de jugadas posibles y elige el movimiento
que maximiza el peor resultado garantizado (asume que el oponente
jugara de forma optima en su contra).

**Profundidad limitada + heuristica:** como Conecta 4 tiene demasiados
estados para explorar el arbol completo, se detiene la busqueda a
cierta profundidad y se usa una funcion heuristica para estimar el
valor de esa posicion intermedia.

**Poda Alfa-Beta:** optimiza Minimax descartando ramas que jamas
podrian cambiar la decision final, dado lo que ya se explorado.
Llega **al mismo resultado** que Minimax, pero visitando **menos nodos**.
        """
    )

# ----------------------------------------------------------------
# Encabezado
# ----------------------------------------------------------------
st.title("🔴🟡 Cuatro en raya")
st.caption(
    "Inteligencia Artificial y Solución de Problemas de Busqueda · Unidad 3 · Grupo 01"
)

col_izq, col_der = st.columns([2, 1], gap="large")

# ----------------------------------------------------------------
# CSS del tablero (fichas rojas/amarillas sobre fondo azul, estilo clasico)
# ----------------------------------------------------------------
st.markdown(
    """
    <style>
    .tablero-c4 {
        background-color: #1d4ed8;
        border-radius: 14px;
        padding: 14px;
        display: inline-block;
    }
    .fila-c4 { display: flex; }
    .celda-c4 {
        width: 52px; height: 52px;
        border-radius: 50%;
        margin: 5px;
        background-color: #0b1f6e;
        display: flex; align-items: center; justify-content: center;
    }
    .ficha-humano { background-color: #facc15; box-shadow: inset 0 0 6px rgba(0,0,0,0.4); }
    .ficha-ia { background-color: #ef4444; box-shadow: inset 0 0 6px rgba(0,0,0,0.4); }
    .ficha-ganadora { outline: 3px solid #22c55e; }

    /* Centrar el titulo del expander "Marco teorico" en la barra lateral */
    section[data-testid="stSidebar"] [data-testid="stExpander"] summary {
        justify-content: center !important;
    }
    section[data-testid="stSidebar"] [data-testid="stExpander"] summary span {
        flex-grow: 0 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stExpander"] summary p {
        text-align: center !important;
        width: 100%;
    }

    /* --------------------------------------------------------------
       Alineacion de los botones de columna con el tablero.
       Cada celda del tablero ocupa 62px (52px + 5px de margen a cada
       lado). Forzamos que cada "columna" de st.columns mida exactamente
       lo mismo, sin separacion extra entre ellas, y que el contenedor
       completo (botones + tablero) tenga el mismo ancho total:
       7 x 62px + 28px de padding del tablero = 462px. Asi el boton de
       la columna 0 queda siempre justo arriba de la ficha de la
       columna 0, y asi sucesivamente.
       -------------------------------------------------------------- */
    .st-key-zona_tablero {
        width: 462px;
        margin: 0 auto;
    }
    .st-key-zona_tablero div[data-testid="stHorizontalBlock"] {
        gap: 0px !important;
        padding: 0 14px;
    }
    .st-key-zona_tablero div[data-testid="column"] {
        flex: 0 0 62px !important;
        width: 62px !important;
        min-width: 62px !important;
        max-width: 62px !important;
        padding: 0 !important;
        display: flex;
        justify-content: center;
    }
    .st-key-zona_tablero div[data-testid="column"] button {
        width: 52px !important;
        min-width: 52px !important;
        height: 40px !important;
        margin: 0 !important;
        padding: 0 !important;
        font-size: 18px !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_tablero(tablero, celdas_ganadoras):
    ganadoras_set = set(celdas_ganadoras)
    html = '<div class="tablero-c4">'
    for f in range(gl.FILAS):
        html += '<div class="fila-c4">'
        for c in range(gl.COLUMNAS):
            valor = tablero[f][c]
            clases = "celda-c4"
            if valor == gl.HUMANO:
                clases += " ficha-humano"
            elif valor == gl.IA:
                clases += " ficha-ia"
            if (f, c) in ganadoras_set:
                clases += " ficha-ganadora"
            html += f'<div class="{clases}"></div>'
        html += "</div>"
    html += "</div>"
    return html


# ----------------------------------------------------------------
# Columna izquierda: tablero jugable
# ----------------------------------------------------------------
with col_izq:
    columnas_disponibles = gl.columnas_validas(st.session_state.tablero)

    with st.container(key="zona_tablero"):
        # Botones para elegir columna donde soltar la ficha.
        # Van dentro del MISMO contenedor (key="zona_tablero") que el
        # tablero, para que el CSS de arriba pueda alinear cada boton
        # justo encima de su columna correspondiente.
        botones = st.columns(gl.COLUMNAS)
        for c in range(gl.COLUMNAS):
            deshabilitado = (
                c not in columnas_disponibles
                or st.session_state.juego_terminado
                or st.session_state.turno != gl.HUMANO
            )
            if botones[c].button("⬇️", key=f"col_{c}", disabled=deshabilitado):
                fila = gl.proxima_fila_libre(st.session_state.tablero, c)
                st.session_state.tablero = gl.soltar_ficha(st.session_state.tablero, fila, c, gl.HUMANO)

                if gl.hay_ganador(st.session_state.tablero, gl.HUMANO):
                    st.session_state.juego_terminado = True
                    st.session_state.ganador = "humano"
                    st.session_state.celdas_ganadoras = gl.celdas_ganadoras(st.session_state.tablero, gl.HUMANO)
                elif gl.tablero_lleno(st.session_state.tablero):
                    st.session_state.juego_terminado = True
                    st.session_state.ganador = "empate"
                else:
                    st.session_state.turno = gl.IA
                st.rerun()

        st.markdown(render_tablero(st.session_state.tablero, st.session_state.celdas_ganadoras), unsafe_allow_html=True)

    # Mensajes de estado
    if st.session_state.juego_terminado:
        if st.session_state.ganador == "humano":
            st.success("🎉 ¡Ganaste! Hiciste 4 en raya antes que la IA.")
        elif st.session_state.ganador == "ia":
            st.error("🤖 La IA gano esta partida. ¡Intenta de nuevo!")
        else:
            st.info("🤝 Empate: el tablero se lleno sin un ganador.")
    elif st.session_state.turno == gl.HUMANO:
        st.markdown("**Tu turno** 🟡 — elige una columna.")
    else:
        st.markdown("**Turno de la IA** 🔴 — pensando...")

# ----------------------------------------------------------------
# Turno de la IA (se ejecuta automaticamente tras el movimiento humano)
# ----------------------------------------------------------------
if (
    not st.session_state.juego_terminado
    and st.session_state.turno == gl.IA
):
    with st.spinner("La IA esta explorando el arbol de jugadas..."):
        resultado = gl.elegir_jugada_ia(st.session_state.tablero, profundidad, algoritmo)

    col_ia = resultado["columna"]
    fila_ia = gl.proxima_fila_libre(st.session_state.tablero, col_ia)
    st.session_state.tablero = gl.soltar_ficha(st.session_state.tablero, fila_ia, col_ia, gl.IA)

    resultado["jugada_num"] = len(st.session_state.historial) + 1
    resultado["algoritmo"] = "Poda Alfa-Beta" if algoritmo == "alfa_beta" else "Minimax"
    resultado["profundidad"] = profundidad
    st.session_state.historial.append(resultado)
    st.session_state.ultimo_pensamiento = resultado

    if gl.hay_ganador(st.session_state.tablero, gl.IA):
        st.session_state.juego_terminado = True
        st.session_state.ganador = "ia"
        st.session_state.celdas_ganadoras = gl.celdas_ganadoras(st.session_state.tablero, gl.IA)
    elif gl.tablero_lleno(st.session_state.tablero):
        st.session_state.juego_terminado = True
        st.session_state.ganador = "empate"
    else:
        st.session_state.turno = gl.HUMANO

    st.rerun()

# ----------------------------------------------------------------
# Columna derecha: pensamiento de la IA + historial + comparacion
# ----------------------------------------------------------------
with col_der:
    st.subheader("🧠 Pensamiento de la IA")
    p = st.session_state.ultimo_pensamiento
    if p is None:
        st.write("La IA aun no ha jugado.")
    else:
        st.metric("Probabilidad estimada de victoria (IA)", f"{p['probabilidad']}%")
        st.progress(p["probabilidad"] / 100)

        c1, c2 = st.columns(2)
        c1.metric("Columna elegida", p["columna"])
        c2.metric("Valor heuristico", p["valor"])
        c1.metric("Nodos explorados", p["nodos"])
        if p["podas"] is not None:
            c2.metric("Ramas podadas", p["podas"])
        st.caption(f"Algoritmo: {p['algoritmo']} · Profundidad: {p['profundidad']} · Tiempo: {p['tiempo']:.3f} s")

    st.divider()
    st.subheader("📊 Comparar Minimax vs Alfa-Beta")
    st.caption("Ejecuta ambos algoritmos sobre el tablero ACTUAL para comparar su eficiencia.")

    if st.button("⚖️ Comparar algoritmos en este tablero", use_container_width=True,
                  disabled=st.session_state.juego_terminado):
        with st.spinner("Ejecutando ambos algoritmos sobre el mismo tablero..."):
            res_minimax = gl.elegir_jugada_ia(st.session_state.tablero, profundidad, "minimax")
            res_ab = gl.elegir_jugada_ia(st.session_state.tablero, profundidad, "alfa_beta")

        df_comp = pd.DataFrame({
            "Algoritmo": ["Minimax (sin poda)", "Poda Alfa-Beta"],
            "Columna elegida": [res_minimax["columna"], res_ab["columna"]],
            "Valor heuristico": [res_minimax["valor"], res_ab["valor"]],
            "Prob. victoria IA": [f"{res_minimax['probabilidad']}%", f"{res_ab['probabilidad']}%"],
            "Nodos explorados": [res_minimax["nodos"], res_ab["nodos"]],
            "Tiempo (s)": [round(res_minimax["tiempo"], 4), round(res_ab["tiempo"], 4)],
        })
        st.dataframe(df_comp, hide_index=True, use_container_width=True)

        ahorro = 0
        if res_minimax["nodos"] > 0:
            ahorro = 100 * (1 - res_ab["nodos"] / res_minimax["nodos"])
        st.success(
            f"✅ La Poda Alfa-Beta exploro **{ahorro:.1f}% menos nodos** que Minimax, "
            f"llegando a la **misma decision** (columna {res_ab['columna']}, "
            f"valor {res_ab['valor']})."
        )

        st.bar_chart(df_comp.set_index("Algoritmo")[["Nodos explorados"]])

    st.divider()
    st.subheader("📜 Historial de jugadas de la IA")
    if st.session_state.historial:
        df_hist = pd.DataFrame(st.session_state.historial)[
            ["jugada_num", "algoritmo", "profundidad", "columna", "valor", "probabilidad", "nodos", "podas", "tiempo"]
        ]
        df_hist.columns = ["#", "Algoritmo", "Prof.", "Columna", "Valor", "Prob. victoria %", "Nodos", "Podas", "Tiempo (s)"]
        st.dataframe(df_hist, hide_index=True, use_container_width=True)

        g1, g2 = st.columns(2)
        with g1:
            st.caption("Probabilidad de victoria de la IA por jugada")
            st.line_chart(df_hist.set_index("#")[["Prob. victoria %"]])
        with g2:
            st.caption("Nodos explorados por jugada")
            st.line_chart(df_hist.set_index("#")[["Nodos"]])
    else:
        st.write("Aun no hay jugadas de la IA registradas.")
