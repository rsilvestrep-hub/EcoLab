import io
from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Eco Lab", page_icon="🌿", layout="wide")

VERDE, AZUL = "#0f8a4f", "#0b6fb8"
MEDIOS = {
    "💧 Agua": {"pH": ("", 0, 14, (6.5, 8.5)), "Temperatura": ("°C", -5, 60, None),
               "Turbidez": ("NTU", 0, 1000, (0, 5)), "Conductividad": ("µS/cm", 0, 10000, None)},
    "🌬️ Aire": {"Temperatura": ("°C", -30, 55, None), "Humedad relativa": ("%", 0, 100, None),
               "PM2.5": ("µg/m³", 0, 1000, (0, 15)), "Índice de calidad del aire (ICA)": ("", 0, 500, (0, 50))},
    "🌱 Suelo": {"pH": ("", 0, 14, (6, 7.5)), "Temperatura": ("°C", -10, 70, None),
               "Humedad": ("%", 0, 100, None), "Conductividad": ("dS/m", 0, 50, None)},
}
COLS = ["fecha", "medio", "lugar", "parametro", "unidad", "valor", "observaciones"]

st.markdown(f"""
<style>
.stApp {{ background:#f4faf8; }}
.hero {{ background:linear-gradient(120deg,#0a5c36,{VERDE} 45%,{AZUL}); color:#fff;
  padding:1.4rem 1.6rem; border-radius:20px; margin-bottom:1rem; }}
.hero h1 {{ color:#fff; margin:0; font-size:2.2rem; }} .hero p {{ margin:.2rem 0 0; opacity:.95; }}
div.stButton > button, div.stDownloadButton > button {{ background:linear-gradient(135deg,{VERDE},{AZUL});
  color:#fff; border:0; border-radius:12px; font-weight:700; min-height:3rem; }}
button[data-baseweb="tab"] {{ font-weight:700; font-size:1.05rem; }}
</style>
<div class="hero"><h1>🌿 Eco Lab</h1><p>Registra, grafica e informa tus mediciones ambientales</p></div>
""", unsafe_allow_html=True)

if "datos" not in st.session_state:
    st.session_state.datos = pd.DataFrame(columns=COLS)
datos = st.session_state.datos


def agregar(filas):
    st.session_state.datos = pd.concat([st.session_state.datos, pd.DataFrame(filas, columns=COLS)], ignore_index=True)


tab1, tab2, tab3 = st.tabs(["📝 Registro", "📈 Gráficos", "📄 Informe"])

# ---------- 1. REGISTRO ----------
with tab1:
    st.subheader("Registro de datos ambientales")
    medio = st.radio("1. Elige el medio", list(MEDIOS), horizontal=True)
    c1, c2, c3 = st.columns([1, 1, 2])
    fecha = c1.date_input("Fecha", datetime.now().date())
    hora = c2.time_input("Hora", datetime.now().time().replace(second=0, microsecond=0))
    lugar = c3.text_input("Lugar o punto de muestreo", placeholder="Ej.: Punto 1")
    st.write("2. Anota las mediciones (deja en 0 lo que no mediste y marca la casilla solo de lo que sí)")
    valores = {}
    cols = st.columns(2)
    for i, (p, (u, mn, mx, _)) in enumerate(MEDIOS[medio].items()):
        with cols[i % 2]:
            usar = st.checkbox(f"{p} {f'({u})' if u else ''}", key=f"u_{medio}_{p}")
            if usar:
                valores[p] = st.number_input(f"Valor de {p}", float(mn), float(mx), float(mn), key=f"v_{medio}_{p}")
    obs = st.text_input("Observaciones", placeholder="Clima, olor, color…")
    if st.button("💾 Guardar medición"):
        if not valores:
            st.warning("Marca al menos un parámetro.")
        else:
            agregar([[f"{fecha} {hora:%H:%M}", medio[2:], lugar or "Sin lugar", p, MEDIOS[medio][p][0], v, obs]
                     for p, v in valores.items()])
            st.success("Medición guardada ✔")
            st.rerun()

    st.subheader("Mediciones guardadas")
    if datos.empty:
        st.info("🍃 Aún no hay mediciones. Guarda la primera o carga datos de ejemplo.")
    else:
        st.dataframe(datos, width="stretch", hide_index=True)
    b1, b2, b3 = st.columns(3)
    if b1.button("🧪 Cargar ejemplo"):
        ej = [("Agua", "pH", "", [7.1, 7.3, 6.9, 7.4, 7.0, 7.2]), ("Agua", "Temperatura", "°C", [18.2, 18.9, 19.4, 18.1, 20.2, 19.7]),
              ("Agua", "Turbidez", "NTU", [3.1, 2.8, 4.5, 3.9, 6.2, 5.1]), ("Aire", "PM2.5", "µg/m³", [12, 18, 25, 14, 30, 20]),
              ("Suelo", "pH", "", [6.4, 6.8, 6.2, 7.0, 6.6, 6.5])]
        hoy = pd.Timestamp.now().normalize()
        agregar([[str((hoy - pd.Timedelta(days=5 - i)).date()), m, f"Punto {i % 2 + 1}", p, u, v, "Dato de ejemplo"]
                 for m, p, u, vs in ej for i, v in enumerate(vs)])
        st.rerun()
    b2.download_button("⬇️ Descargar CSV", datos.to_csv(index=False).encode("utf-8-sig"), "eco-lab-datos.csv", "text/csv")
    if b3.button("🗑️ Borrar todo"):
        st.session_state.datos = pd.DataFrame(columns=COLS)
        st.rerun()
    sub = st.file_uploader("Recuperar datos desde un CSV descargado antes", type="csv")
    if sub is not None and st.button("📤 Cargar CSV"):
        nuevo = pd.read_csv(io.BytesIO(sub.getvalue()))
        if set(COLS) <= set(nuevo.columns):
            agregar(nuevo[COLS].values.tolist())
            st.rerun()
        else:
            st.error("El CSV no tiene el formato de Eco Lab.")
    st.caption("Los datos viven mientras la página esté abierta: descarga el CSV para no perderlos.")

# ---------- 2. GRÁFICOS ----------
TIPOS = ["📈 Línea", "🔵 Puntos (dispersión)", "🌄 Área", "📊 Barras por medición",
         "🏷️ Barras: promedio por lugar", "📶 Histograma (distribución)",
         "📦 Caja y bigotes por lugar", "🥧 Circular (mediciones por lugar)"]
COLORES = {"Azul": AZUL, "Verde": VERDE, "Turquesa": "#16a6a0", "Azul oscuro": "#094a7c"}

with tab2:
    st.subheader("Gráficos automáticos")
    if datos.empty:
        st.info("📊 Registra datos para ver los gráficos.")
    else:
        g1, g2 = st.columns(2)
        m = g1.selectbox("Medio", sorted(datos["medio"].unique()))
        par = g2.selectbox("Parámetro", sorted(datos[datos["medio"] == m]["parametro"].unique()))
        d = datos[(datos["medio"] == m) & (datos["parametro"] == par)].copy()
        d["fecha"] = pd.to_datetime(d["fecha"], format="mixed")
        d["valor"] = pd.to_numeric(d["valor"])
        d = d.sort_values("fecha").reset_index(drop=True)
        d["n"] = d.index + 1
        clave = next(k for k in MEDIOS if k[2:] == m)
        unidad, _, _, ref = MEDIOS[clave].get(par, ("", 0, 0, None))
        etiqueta = f"{par} ({unidad})" if unidad else par

        k = st.columns(5)
        for c, (t, v) in zip(k, [("Datos", len(d)), ("Promedio", d.valor.mean()), ("Mínimo", d.valor.min()),
                                 ("Máximo", d.valor.max()), ("Desv. est.", d.valor.std() if len(d) > 1 else 0)]):
            c.metric(t, v if t == "Datos" else f"{v:.2f}")

        tipo = st.selectbox("Tipo de gráfico", TIPOS)
        o1, o2, o3, o4 = st.columns(4)
        eje = o1.radio("Eje horizontal", ["Fecha y hora", "N.º de medición"], disabled=tipo not in TIPOS[:4])
        por_lugar = o2.checkbox("Colores por lugar", value=d["lugar"].nunique() > 1)
        rango = o3.checkbox("Rango de referencia", value=bool(ref), disabled=not ref)
        color = o4.selectbox("Color", list(COLORES))
        alto = st.slider("Altura del gráfico", 240, 600, 380, 20)

        col = alt.Color("lugar:N", title="Lugar") if por_lugar else alt.value(COLORES[color])
        x = alt.X("fecha:T", title="Fecha y hora") if eje == "Fecha y hora" else alt.X("n:O", title="N.º de medición")
        tip = [alt.Tooltip("fecha:T", title="Fecha"), "lugar", alt.Tooltip("valor:Q", title=par)]
        y_libre = alt.Y("valor:Q", title=etiqueta, scale=alt.Scale(zero=False))
        y_cero = alt.Y("valor:Q", title=etiqueta)
        base = alt.Chart(d)

        if tipo == TIPOS[0]:
            ch = base.mark_line(point=alt.OverlayMarkDef(size=90), strokeWidth=3).encode(x=x, y=y_libre, color=col, tooltip=tip)
        elif tipo == TIPOS[1]:
            ch = base.mark_circle(size=140, opacity=.85).encode(x=x, y=y_libre, color=col, tooltip=tip)
        elif tipo == TIPOS[2]:
            ch = base.mark_area(opacity=.45, line=True).encode(x=x, y=y_cero, color=col, tooltip=tip)
        elif tipo == TIPOS[3]:
            ch = base.mark_bar().encode(x=x, y=y_cero, color=col, tooltip=tip)
        elif tipo == TIPOS[4]:
            ch = base.mark_bar().encode(x=alt.X("lugar:N", title="Lugar"),
                                        y=alt.Y("mean(valor):Q", title=f"Promedio de {etiqueta}"),
                                        color=alt.Color("lugar:N", legend=None) if por_lugar else alt.value(COLORES[color]),
                                        tooltip=["lugar", alt.Tooltip("mean(valor):Q", title="Promedio", format=".2f")])
        elif tipo == TIPOS[5]:
            ch = base.mark_bar().encode(x=alt.X("valor:Q", bin=alt.Bin(maxbins=8), title=etiqueta),
                                        y=alt.Y("count()", title="Número de mediciones"),
                                        color=alt.value(COLORES[color]))
        elif tipo == TIPOS[6]:
            ch = base.mark_boxplot(extent="min-max", size=50).encode(
                x=alt.X("lugar:N", title="Lugar"), y=y_libre,
                color=alt.Color("lugar:N", legend=None) if por_lugar else alt.value(COLORES[color]))
        else:
            cuenta = d.groupby("lugar").size().reset_index(name="mediciones")
            ch = alt.Chart(cuenta).mark_arc(innerRadius=60).encode(
                theta="mediciones:Q", color=alt.Color("lugar:N", title="Lugar"), tooltip=["lugar", "mediciones"])

        if rango and ref and tipo in (TIPOS[0], TIPOS[1], TIPOS[2], TIPOS[3], TIPOS[6]):
            banda = alt.Chart(pd.DataFrame({"a": [ref[0]], "b": [ref[1]]})).mark_rect(
                color=VERDE, opacity=.13).encode(y="a:Q", y2="b:Q")
            ch = alt.layer(banda, ch)
            st.caption(f"Franja verde: rango de referencia orientativo ({ref[0]} a {ref[1]} {unidad}).")
        st.altair_chart(ch.properties(height=alto), width="stretch")
        st.caption("Prueba cambiar el tipo de gráfico: cada uno responde una pregunta distinta "
                   "(tendencia, comparación entre lugares o distribución de los datos).")


# ---------- 3. INFORME ----------
def borrador(m, titulo, autor, lugar, objetivo):
    d = datos[datos["medio"] == m].copy()
    d["valor"] = pd.to_numeric(d["valor"])
    lugares = ", ".join(sorted(d["lugar"].unique()))
    pars = d.groupby("parametro")
    clave = next(k for k in MEDIOS if k[2:] == m)
    t = f"# {titulo or 'Estudio de calidad ambiental: ' + m.lower()}\n\n**Autor(es):** {autor or '[Autor(es)]'}\n**Fecha:** {datetime.now():%d/%m/%Y}\n\n"
    t += f"## 1. Introducción\n\nEl monitoreo de {m.lower()} permite conocer su estado y detectar cambios que afecten a los ecosistemas y a las personas. Este informe presenta mediciones realizadas en {lugar or '[lugar de estudio]'}, con el fin de {objetivo or '[describe el objetivo]'}.\n\n"
    t += f"## 2. Metodología\n\nSe registraron {d['fecha'].nunique()} fecha(s) de muestreo entre {d['fecha'].min()} y {d['fecha'].max()}, en los puntos: {lugares}. Parámetros medidos: {', '.join(pars.groups)}. Los datos se registraron y graficaron con Eco Lab. [Agrega instrumentos, procedimiento de muestreo y calibración.]\n\n## 3. Resultados\n\n"
    for p, g in pars:
        u = MEDIOS[clave].get(p, ("",))[0]
        t += f"- **{p}**: promedio {g.valor.mean():.2f} {u}, mínimo {g.valor.min():.2f}, máximo {g.valor.max():.2f} (n = {len(g)}).\n"
    t += "\n[Inserta aquí los gráficos de la pestaña «Gráficos».]\n\n## 4. Conclusiones preliminares\n\n"
    for p, g in pars:
        r = MEDIOS[clave].get(p, (0, 0, 0, None))[3]
        if r:
            f = int(((g.valor < r[0]) | (g.valor > r[1])).sum())
            t += f"- {p}: {'todas las mediciones estuvieron' if f == 0 else f'{f} de {len(g)} mediciones estuvieron fuera'} del rango de referencia orientativo ({r[0]} a {r[1]}).\n"
        else:
            t += f"- {p}: valores entre {g.valor.min():.2f} y {g.valor.max():.2f}; se necesitan más datos para ver una tendencia.\n"
    return t + "\nEstos resultados son preliminares. Los rangos son orientativos: contrástalos con la normativa de tu curso. [Añade tus interpretaciones.]\n"


with tab3:
    st.subheader("Asistente de informes")
    if datos.empty:
        st.info("📄 Registra datos para preparar el informe.")
    else:
        i1, i2 = st.columns(2)
        titulo = i1.text_input("Título del estudio")
        autor = i2.text_input("Autor(es)")
        lug = i1.text_input("Lugar de estudio")
        mi = i2.selectbox("Medio del informe", sorted(datos["medio"].unique()))
        obj = st.text_area("Objetivo del estudio", height=80)
        if st.button("✨ Preparar borrador"):
            st.session_state.borrador = borrador(mi, titulo, autor, lug, obj)
        if "borrador" in st.session_state:
            txt = st.text_area("Borrador (puedes editarlo)", st.session_state.borrador, height=450)
            st.download_button("⬇️ Descargar .md", txt, "informe-eco-lab.md", "text/markdown")
            st.caption("Es un borrador para revisar: verifica los datos y escribe tus propias conclusiones.")
