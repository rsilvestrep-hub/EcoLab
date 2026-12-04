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
def nombre_medio(k):
    return k.split(" ", 1)[1]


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
            agregar([[f"{fecha} {hora:%H:%M}", nombre_medio(medio), lugar or "Sin lugar", p, MEDIOS[medio][p][0], v, obs]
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
        clave = next(k for k in MEDIOS if nombre_medio(k) == m)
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
FORMATOS = {"📘 APA 7.ª edición": "apa", "🔬 Artículo científico (IMRyD)": "cient"}
ORDEN = {"apa": ["Introducción", "Método", "Resultados", "Discusión"],
         "cient": ["Resumen", "Introducción", "Materiales y métodos", "Resultados", "Discusión", "Conclusiones"]}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]


def nm(p):
    return p if (p == "pH" or "PM" in p) else p.lower().replace("(ica)", "(ICA)")


def num(x, dec=2):
    return f"{x:.{dec}f}".replace(".", ",")


def analizar(m):
    d = datos[datos["medio"] == m].copy()
    d["valor"] = pd.to_numeric(d["valor"])
    d["fecha"] = pd.to_datetime(d["fecha"], format="mixed")
    clave = next(k for k in MEDIOS if nombre_medio(k) == m)
    filas = []
    for p, g in d.groupby("parametro", sort=False):
        u, _, _, ref = MEDIOS[clave].get(p, ("", 0, 0, None))
        g = g.sort_values("fecha")
        filas.append(dict(p=p, u=u, ref=ref, g=g, n=len(g), M=g.valor.mean(),
                          DE=g.valor.std() if len(g) > 1 else 0.0, mn=g.valor.min(), mx=g.valor.max()))
    return d, filas


def estado(f):
    if not f["ref"]:
        return ""
    a, b = f["ref"]
    fuera = int(((f["g"].valor < a) | (f["g"].valor > b)).sum())
    rng = f"({num(a, 1)}–{num(b, 1)} {f['u']})".replace(" )", ")")
    if fuera == 0:
        return f"todas las mediciones estuvieron dentro del rango de referencia orientativo {rng}"
    return f"{fuera} de {f['n']} mediciones estuvieron fuera del rango de referencia orientativo {rng}"


def secciones(m, fmt, lugar, objetivo):
    d, filas = analizar(m)
    lugares = sorted(d["lugar"].unique())
    n_ev = len(d.drop_duplicates(["fecha", "lugar"]))
    f1, f2 = d["fecha"].min().strftime("%d/%m/%Y"), d["fecha"].max().strftime("%d/%m/%Y")
    params = ", ".join(nm(f["p"]) + (f" ({f['u']})" if f["u"] else "") for f in filas)
    obj = objetivo.strip() or "[describe el objetivo del estudio]"
    sitio = lugar.strip() or "[lugar de estudio]"
    out = {}
    out["Resumen"] = (f"Se registraron {n_ev} mediciones de {m.lower()} en {sitio} entre el {f1} y el {f2}, con el fin de {obj}. "
                      f"Se evaluaron los siguientes parámetros: {params}. "
                      + " ".join(f"La media de {nm(f['p'])} fue {num(f['M'])} {f['u']}." for f in filas[:3])
                      + " Los resultados son preliminares y requieren validación con más datos.")
    out["Introducción"] = (f"El monitoreo ambiental de {m.lower()} permite conocer su estado y detectar cambios que afectan a los "
                           f"ecosistemas y a las personas (Autor, año). [Añade aquí el contexto del problema, con citas de tus fuentes.]\n\n"
                           f"El presente estudio se realizó en {sitio} con el objetivo de {obj}.")
    metodo = (f"Se realizaron {n_ev} mediciones de {m.lower()} entre el {f1} y el {f2}, en {len(lugares)} punto(s) de muestreo "
              f"({', '.join(lugares)}). Los parámetros medidos fueron: {params}. Los datos se registraron y graficaron con la "
              f"herramienta Eco Lab y se analizaron con estadística descriptiva (media, desviación estándar, mínimo y máximo).\n\n"
              f"[Describe los instrumentos, el procedimiento de toma de muestras y la calibración.]")
    out["Método"] = out["Materiales y métodos"] = metodo
    res = f"La Tabla 1 resume la estadística descriptiva de cada parámetro.\n\n"
    for i, f in enumerate(filas, 1):
        e = estado(f)
        res += (f"En el caso de {nm(f['p'])}, la media fue de {num(f['M'])} {f['u']} (DE = {num(f['DE'])}; rango = "
                f"{num(f['mn'])}–{num(f['mx'])}; n = {f['n']}), como se observa en la Figura {i}"
                + (f"; {e}." if e else ".") + "\n\n")
    out["Resultados"] = res.strip()
    disc = ("[Interpreta los resultados: ¿qué significan los valores observados? Compáralos con la normativa vigente y con "
            "estudios previos (Autor, año).]\n\n")
    disc += " ".join(f"Respecto de {nm(f['p'])}, {estado(f)}." for f in filas if estado(f))
    disc += (f"\n\nUna limitación del estudio es el número reducido de mediciones (n = {len(d)} datos). "
             "[Añade otras limitaciones y recomendaciones para futuros estudios.]")
    out["Discusión"] = disc.strip()
    out["Conclusiones"] = (" ".join(f"{f['p']}: {estado(f) or 'valores entre ' + num(f['mn']) + ' y ' + num(f['mx']) + ' ' + f['u']}." for f in filas)
                           + " Estos resultados son preliminares; [redacta aquí tus conclusiones finales].")
    return out


def _campo_pagina(par):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    run = par.add_run()
    for tipo, texto in (("begin", None), (None, " PAGE "), ("end", None)):
        if tipo:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tipo)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = texto
        run._r.append(el)


def _borde(celda, *lados):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tcPr = celda._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for lado in lados:
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "8")
        el.set(qn("w:color"), "000000")
        b.append(el)
    tcPr.append(b)


def _figura(f, lugares_n):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    g = f["g"]
    fig, ax = plt.subplots(figsize=(6.5, 3.5))
    usar_n = g["fecha"].dt.normalize().nunique() < 3
    x = list(range(1, len(g) + 1)) if usar_n else g["fecha"]
    ax.plot(x, g["valor"], marker="o", color=AZUL, linewidth=2, markerfacecolor=VERDE, markersize=7)
    if f["ref"]:
        ax.axhspan(f["ref"][0], f["ref"][1], color=VERDE, alpha=.13, label="Rango de referencia")
        ax.legend(frameon=False, fontsize=9)
    ax.set_ylabel(f"{f['p']} ({f['u']})" if f["u"] else f["p"])
    ax.set_xlabel("N.º de medición" if usar_n else "Fecha")
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    if usar_n:
        ax.set_xticks(x)
    else:
        fig.autofmt_xdate()
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200)
    plt.close(fig)
    buf.seek(0)
    return buf


def hacer_docx(m, fmt, meta, textos):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH as AL, WD_BREAK
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    apa = fmt == "apa"
    fuente = "Times New Roman" if apa else "Arial"
    doc = Document()
    sec = doc.sections[0]
    for lado in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, lado, Inches(1))
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = fuente, Pt(12 if apa else 11)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), fuente)
    normal.paragraph_format.line_spacing = 2.0 if apa else 1.3
    normal.paragraph_format.space_after = Pt(0 if apa else 6)
    h1 = doc.styles["Heading 1"]
    h1.font.name, h1.font.size, h1.font.bold = fuente, Pt(12 if apa else 13), True
    h1.font.color.rgb = RGBColor(0, 0, 0) if apa else RGBColor(0x0a, 0x5c, 0x36)
    rf = h1.element.rPr.rFonts
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rf.attrib.pop(qn(a), None)
    h1.paragraph_format.alignment = AL.CENTER if apa else AL.LEFT
    h1.paragraph_format.space_before = Pt(0 if apa else 14)
    h1.paragraph_format.space_after = Pt(0 if apa else 6)
    h1.paragraph_format.line_spacing = 2.0 if apa else 1.3

    cab = sec.header.paragraphs[0]
    cab.alignment = AL.RIGHT
    _campo_pagina(cab)

    def par(texto="", centro=False, neg=False, ita=False, sangria=False, colgante=False, tam=None, esp=None, just=False):
        p = doc.add_paragraph()
        if texto:
            r = p.add_run(texto)
            r.bold, r.italic = neg, ita
            if tam:
                r.font.size = Pt(tam)
        if centro:
            p.alignment = AL.CENTER
        elif just:
            p.alignment = AL.JUSTIFY
        if sangria:
            p.paragraph_format.first_line_indent = Inches(.5)
        if colgante:
            p.paragraph_format.left_indent = Inches(.5)
            p.paragraph_format.first_line_indent = Inches(-.5)
        if esp:
            p.paragraph_format.line_spacing = esp
        if neg or ita:
            p.paragraph_format.keep_with_next = True
        return p

    def cuerpo(texto):
        for bloque in [b.strip() for b in texto.split("\n") if b.strip()]:
            par(bloque, sangria=apa, just=not apa)

    # Portada / encabezado
    if apa:
        for _ in range(3):
            par()
        par(meta["titulo"], centro=True, neg=True)
        par()
        for k in ("autor", "institucion", "curso", "docente", "fecha"):
            if meta[k]:
                par(meta[k], centro=True)
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        par(meta["titulo"], centro=True, neg=True)
    else:
        par(meta["titulo"], centro=True, neg=True, tam=16, esp=1.2)
        par(meta["autor"], centro=True, esp=1.2)
        par(", ".join(x for x in (meta["institucion"], meta["curso"]) if x), centro=True, ita=True, esp=1.2)
        par(meta["fecha"], centro=True, esp=1.2)

    d, filas = analizar(m)
    for n, nombre in enumerate(ORDEN[fmt], 0):
        texto = textos.get(nombre, "")
        if nombre == "Resumen":
            doc.add_heading("Resumen", level=1)
            cuerpo(texto)
            if meta["claves"]:
                p = par(just=True)
                p.add_run("Palabras clave: ").italic = True
                p.add_run(meta["claves"])
            continue
        doc.add_heading(nombre if apa else f"{n}. {nombre}", level=1)
        cuerpo(texto)
        if nombre != "Resultados":
            continue
        # Tabla 1
        par("Tabla 1", neg=True, esp=2.0 if apa else 1.3)
        par("Estadística descriptiva de los parámetros medidos", ita=True, esp=2.0 if apa else 1.3)
        enc = ["Parámetro", "Unidad", "n", "M", "DE", "Mín.", "Máx."]
        t = doc.add_table(rows=1 + len(filas), cols=len(enc))
        for j, h in enumerate(enc):
            t.rows[0].cells[j].text = h
        for i, f in enumerate(filas, 1):
            for j, v in enumerate([f["p"], f["u"] or "—", str(f["n"]), num(f["M"]), num(f["DE"]), num(f["mn"]), num(f["mx"])]):
                t.rows[i].cells[j].text = v
        t.autofit = False
        anchos = [1.7, 0.9, 0.6, 0.8, 0.8, 0.8, 0.8]
        for i, fila in enumerate(t.rows):
            for j, c in enumerate(fila.cells):
                c.width = Inches(anchos[j])
                p = c.paragraphs[0]
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.space_after = Pt(2)
                p.alignment = AL.LEFT if j == 0 else AL.CENTER
                if i == 0:
                    for r in p.runs:
                        r.bold = not apa
                        r.italic = False
                    _borde(c, "top", "bottom")
                if i == len(t.rows) - 1:
                    _borde(c, "bottom")
        p = par(esp=1.5)
        p.add_run("Nota. ").italic = True
        p.add_run("n = número de mediciones; M = media; DE = desviación estándar; Mín. = mínimo; Máx. = máximo.")
        # Figuras
        for i, f in enumerate(filas, 1):
            titulo_fig = f"Variación de {nm(f['p'])} en las mediciones realizadas"
            if apa:
                par(f"Figura {i}", neg=True)
                par(titulo_fig, ita=True)
            doc.add_picture(_figura(f, 0), width=Inches(6))
            doc.paragraphs[-1].alignment = AL.CENTER
            doc.paragraphs[-1].paragraph_format.line_spacing = 1.0
            if not apa:
                p = par(centro=True, tam=10, esp=1.1)
                r = p.add_run(f"Figura {i}. ")
                r.bold = True
                r.font.size = Pt(10)
                p.add_run(titulo_fig).font.size = Pt(10)

    if apa:
        doc.add_page_break()
    doc.add_heading("Referencias" if apa else f"{len(ORDEN[fmt])}. Referencias", level=1)
    refs = sorted([r.strip() for r in meta["refs"].splitlines() if r.strip()], key=str.lower)
    for r in refs or ["[Agrega aquí tus fuentes en formato APA 7, una por línea.]"]:
        par(r, colgante=True, esp=2.0 if apa else 1.2)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


with tab3:
    st.subheader("Asistente de informes")
    if datos.empty:
        st.info("📄 Registra datos para preparar el informe.")
    else:
        fmt = FORMATOS[st.radio("Formato del informe", list(FORMATOS), horizontal=True)]
        if fmt == "apa":
            st.caption("APA 7: portada, Times New Roman 12, interlineado doble, márgenes de 2,54 cm, sangría de primera línea, "
                       "tabla y figuras numeradas, referencias con sangría francesa.")
        else:
            st.caption("IMRyD: resumen, palabras clave, introducción, materiales y métodos, resultados, discusión, conclusiones y referencias.")
        i1, i2 = st.columns(2)
        titulo = i1.text_input("Título del estudio")
        autor = i2.text_input("Autor(es)")
        inst = i1.text_input("Institución")
        curso = i2.text_input("Curso / asignatura")
        docente = i1.text_input("Docente")
        lug = i2.text_input("Lugar de estudio")
        mi = i1.selectbox("Medio del informe", sorted(datos["medio"].unique()))
        claves = i2.text_input("Palabras clave (separadas por comas)")
        obj = st.text_area("Objetivo del estudio", height=80)
        refs = st.text_area("Referencias (una por línea, en formato APA 7)", height=100,
                            placeholder="Apellido, A. A. (Año). Título del trabajo. Editorial.")
        if st.button("✨ Preparar borrador"):
            for k, v in secciones(mi, fmt, lug, obj).items():
                st.session_state[f"sec_{fmt}_{k}"] = v
            st.session_state["listo"] = (fmt, mi)
            st.session_state.pop("docx", None)
        if st.session_state.get("listo") == (fmt, mi):
            st.markdown("**Borrador por secciones (edítalo antes de descargar):**")
            textos = {k: st.text_area(k, key=f"sec_{fmt}_{k}", height=170) for k in ORDEN[fmt]}
            hoy = datetime.now()
            meta = dict(titulo=titulo or f"Estudio de calidad ambiental: {mi.lower()}", autor=autor, institucion=inst,
                        curso=curso, docente=docente, claves=claves, refs=refs,
                        fecha=f"{hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}")
            if st.button("📘 Crear documento Word"):
                with st.spinner("Armando el documento…"):
                    st.session_state["docx"] = hacer_docx(mi, fmt, meta, textos)
            if st.session_state.get("docx"):
                st.download_button("⬇️ Descargar informe (.docx)", st.session_state["docx"],
                                   f"informe-eco-lab-{fmt}.docx",
                                   "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
            st.caption("El Word incluye la tabla y los gráficos de tus datos. Es un borrador: revisa los datos, cita fuentes reales y escribe tu propia interpretación.")
