import numpy as np, pandas as pd, plotly.graph_objects as go, streamlit as st

st.set_page_config(page_title="Gestión de Activos TF1", page_icon="⚙️", layout="wide")
st.title("⚙️ Gestión de Activos TF1")
st.caption("Confiabilidad, mantenibilidad, costos y productividad de tres máquinas · datos de ejemplo editables")

ICON = {"Bomba centrífuga P-101": "💧", "Compresor de tornillo C-201": "🌀", "Transportador de faja T-301": "➖"}
nf = lambda x, d=0: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
estado = lambda D: "🔴 Crítica" if D * 100 <= 93 else ("🟡 Aceptable" if D * 100 < 95 else "🟢 Buena")

with st.sidebar:
    st.header("Datos de las máquinas")
    base = pd.DataFrame({
        "Máquina": list(ICON), "Horas operativas": [720., 2000., 50000.], "N.º fallas": [6., 4., 1.],
        "Horas reparación": [72., 128., 8.], "Edad actual (h)": [38000., 20000., 1500.],
        "Tiempo misión (h)": [100., 100., 100.], "Reparar en (h)": [24., 24., 12.]})
    dm = st.data_editor(base, hide_index=True, use_container_width=True).fillna(0)
    L = st.number_input("Vida de diseño (h)", 1000., 1e6, 43800., 1000.)

up, fl, dn = dm["Horas operativas"], dm["N.º fallas"].clip(lower=1e-9), dm["Horas reparación"]
m = dm.copy()
m["MTBF"], m["MTTR"] = up / fl, dn / fl
m["Disp"] = up / (up + dn).replace(0, np.nan)
m["Lambda"] = dm["N.º fallas"] / up.replace(0, np.nan)
names = list(m["Máquina"])
fase = lambda a: 0 if a < .12 * L else (1 if a < .7 * L else 2)
FASES = ["Mortalidad infantil", "Vida útil", "Desgaste"]
haz = lambda t, lc: lc + lc * np.sqrt(.1 * L / np.maximum(t, .004 * L)) + lc * (t / (.75 * L)) ** 4

T = st.tabs(["Indicadores", "Costos CAN/CAE", "Curva de la bañera", "RCM · Confiabilidad", "Mantenibilidad", "Prioridades", "OEE"])

with T[0]:
    cols = st.columns(3)
    for i, c in enumerate(cols):
        r = m.iloc[i]
        c.subheader(f"{ICON[r['Máquina']]} {r['Máquina']}")
        c.metric("MTBF", f"{nf(r.MTBF, 1)} h"); c.metric("MTTR", f"{nf(r.MTTR, 1)} h")
        c.metric("Disponibilidad", f"{nf(r.Disp * 100, 2)} %"); c.write(estado(r.Disp))
        c.metric("Tasa de fallas", f"{nf(r.Lambda * 1000, 2)} /1000 h")
    fig = go.Figure(go.Bar(x=names, y=m["Disp"] * 100, marker_color=["#c0302b" if d * 100 <= 93 else "#e5b04a" if d * 100 < 95 else "#1a7f4b" for d in m["Disp"]]))
    fig.add_hline(y=93, line_dash="dash"); fig.add_hline(y=95, line_dash="dash")
    fig.update_layout(title="Disponibilidad (%) con límites 93 % y 95 %", yaxis_range=[min(80, m.Disp.min() * 100 - 2), 100])
    st.plotly_chart(fig, use_container_width=True)
    st.subheader("Recomendaciones")
    for _, r in m.iterrows():
        pal = "La reparación es lenta: repuestos críticos en sitio y procedimientos estándar." if r.MTTR >= 10 else "Reparación rápida: reducir la frecuencia de fallas con mantenimiento preventivo."
        msg = {"🔴": "Crítica, atender de inmediato.", "🟡": "Aceptable, reforzar el plan preventivo.", "🟢": "Buena, mantener el plan y vigilar el MTBF."}[estado(r.Disp)[0]]
        st.markdown(f"- **{r['Máquina']}** ({nf(r.Disp * 100, 2)} %): {msg} {pal}")
    st.markdown("**Criterios:** D ≤ 93 % 🔴 (MTBF ej. 120 h) · 93 % < D < 95 % 🟡 (500 h) · D ≥ 95 % 🟢 (50 000 h)")
    st.caption("MTBF = horas operativas / fallas · MTTR = horas de reparación / fallas · Disponibilidad = MTBF / (MTBF + MTTR) · λ = fallas / horas operativas")

with T[1]:
    cb = pd.DataFrame({"Concepto": ["Inversión", "Operación anual", "Mantenimiento anual", "Valor residual", "Vida útil (años)", "Tasa de descuento (%)"],
                       "Máquina A": [80000., 12000., 6000., 8000., 5., 8.], "Máquina B": [95000., 9000., 4500., 10000., 5., 6.75]})
    ce = st.data_editor(cb, hide_index=True, disabled=["Concepto"], use_container_width=True).set_index("Concepto")
    res, cc = {}, st.columns(2)
    for k, col in zip(ce.columns, cc):
        v = ce[k]; n = max(1, int(round(v["Vida útil (años)"]))); i = v["Tasa de descuento (%)"] / 100; ann = v["Operación anual"] + v["Mantenimiento anual"]
        fa = (1 - (1 + i) ** -n) / i if i else n
        can = v["Inversión"] + ann * fa - v["Valor residual"] / (1 + i) ** n
        cae = can * (i / (1 - (1 + i) ** -n) if i else 1 / n); res[k] = (can, cae)
        col.metric(f"CAN {k}", f"S/ {nf(can)}"); col.metric(f"CAE {k}", f"S/ {nf(cae)}")
        f = go.Figure(go.Bar(x=list(range(n + 1)), y=[-v["Inversión"]] + [-ann] * n, marker_color="#c0302b", name="Egresos"))
        f.add_trace(go.Bar(x=[n], y=[v["Valor residual"]], marker_color="#1a7f4b", name="Valor residual"))
        f.update_layout(title=f"Flujo de caja · {k} (i = {nf(i * 100, 2)} %, n = {n})", xaxis_title="Año", yaxis_title="S/", barmode="relative")
        col.plotly_chart(f, use_container_width=True)
    w = min(res, key=lambda k: res[k][1]); o = [k for k in res if k != w][0]; d = res[o][1] - res[w][1]
    st.subheader("Recomendaciones")
    st.success(f"Conviene la {w}: su CAE es menor por S/ {nf(d)} al año ({nf(d / res[o][1] * 100, 1)} % menos).")
    st.caption("CAN = Inv + (Op + Mant)·[1−(1+i)^−n]/i − VR/(1+i)^n · CAE = CAN·i / [1−(1+i)^−n]")

with T[2]:
    s = st.radio("Máquina", names, horizontal=True); r = m[m["Máquina"] == s].iloc[0]
    lc = 1 / r.MTBF; t = np.linspace(.004 * L, L, 200); age = min(r["Edad actual (h)"], L)
    f = go.Figure(go.Scatter(x=t, y=haz(t, lc) * 1000, line=dict(color="#0b6e8a", width=3)))
    for a, z, nm in [(0, .12, "Infantil"), (.12, .7, "Vida útil"), (.7, 1, "Desgaste")]:
        f.add_vrect(x0=a * L, x1=z * L, opacity=.08, fillcolor="gray", annotation_text=nm, annotation_position="top")
    f.add_trace(go.Scatter(x=[age], y=[haz(age, lc) * 1000], mode="markers+text", text=["Hoy"], textposition="top center", marker=dict(size=12, color="#c0302b")))
    f.update_layout(xaxis_title="Horas de vida", yaxis_title="Fallas por 1000 h", showlegend=False)
    st.plotly_chart(f, use_container_width=True)
    p = fase(r["Edad actual (h)"]); st.subheader("Recomendaciones")
    st.info(f"{s} está en **{FASES[p]}** ({nf(r['Edad actual (h)'] / L * 100)} % de la vida de diseño). " + [
        "Revisar montaje y alineación, y exigir la garantía del proveedor.",
        "Fallas aleatorias: aplicar mantenimiento preventivo por condición.",
        "La tasa de fallas sube: programar cambio de componentes y evaluar el reemplazo."][p])

with T[3]:
    xm = float(max(3 * m["Tiempo misión (h)"].max(), 10)); t = np.linspace(0, xm, 150)
    f = go.Figure([go.Scatter(x=t, y=np.exp(-t / r.MTBF), name=r["Máquina"]) for _, r in m.iterrows()])
    f.update_layout(title="Confiabilidad R(t) = e^(−t/MTBF)", xaxis_title="Horas", yaxis_tickformat=".0%"); st.plotly_chart(f, use_container_width=True)
    st.subheader("Análisis RCM")
    rc = pd.DataFrame({"Máquina": names,
        "Función": ["Impulsar 120 m³/h de agua de proceso a 4 bar", "Suministrar aire comprimido a 7 bar", "Transportar 300 t/h de mineral"],
        "Falla funcional": ["No entrega el caudal ni la presión", "Presión de red menor a 6 bar", "Faja detenida"],
        "Modo de falla": ["Desgaste del sello mecánico", "Rodamientos del rotor desgastados", "Rotura del empalme por desalineación"],
        "Efecto": ["Fuga y parada de la línea de enfriamiento", "Vibración alta y paro de planta", "Derrame, riesgo de atrapamiento y parada"],
        "Consecuencia": ["Operacional", "Operacional", "Seguridad"]})
    rc = st.data_editor(rc, hide_index=True, use_container_width=True, column_config={"Consecuencia": st.column_config.SelectboxColumn(options=["Seguridad", "Operacional", "No operacional"])})
    tarea = lambda c, p: "Inspección frecuente, guardas de seguridad y cambio programado" if c == "Seguridad" else ["Revisar montaje y puesta en marcha", "Mantenimiento preventivo por condición", "Reemplazo programado del componente"][p]
    st.dataframe(pd.DataFrame({"Máquina": names, "Tarea sugerida": [tarea(c, fase(a)) for c, a in zip(rc["Consecuencia"], m["Edad actual (h)"])]}), hide_index=True, use_container_width=True)
    st.subheader("Recomendaciones")
    for _, r in m.iterrows():
        R = np.exp(-r["Tiempo misión (h)"] / r.MTBF)
        st.markdown(f"- **{r['Máquina']}**: probabilidad de operar {nf(r['Tiempo misión (h)'])} h sin falla = {nf(R * 100, 1)} %. " + ("Es baja: considerar redundancia o plan de contingencia." if R < .9 else "Aceptable para la misión."))

with T[4]:
    xm = float(max(3 * m["Reparar en (h)"].max(), 10)); t = np.linspace(0, xm, 150)
    f = go.Figure([go.Scatter(x=t, y=1 - np.exp(-t / r.MTTR), name=r["Máquina"]) for _, r in m.iterrows()])
    f.update_layout(title="Mantenibilidad M(t) = 1 − e^(−t/MTTR)", xaxis_title="Horas", yaxis_tickformat=".0%"); st.plotly_chart(f, use_container_width=True)
    st.subheader("Recomendaciones")
    for _, r in m.iterrows():
        M = 1 - np.exp(-r["Reparar en (h)"] / r.MTTR)
        st.markdown(f"- **{r['Máquina']}**: probabilidad de reparar en {nf(r['Reparar en (h)'])} h = {nf(M * 100, 1)} %. " + ("Mejorar con kits de repuestos y procedimientos claros." if M < .8 else "Mantenibilidad adecuada."))

with T[5]:
    pr = pd.DataFrame({"Máquina": names, "Producción": [3, 2, 2], "Seguridad": [2, 2, 2], "Ambiente": [2, 1, 1], "Costo": [3, 2, 2]})
    pr = pr.assign(Producción=[3, 3, 2], Seguridad=[2, 2, 2], Ambiente=[2, 2, 1], Costo=[3, 2, 2])
    pr = st.data_editor(pr, hide_index=True, use_container_width=True, column_config={c: st.column_config.NumberColumn(min_value=1, max_value=4, step=1) for c in ["Producción", "Seguridad", "Ambiente", "Costo"]})
    F = [4 if x < 200 else 3 if x < 1000 else 2 if x < 10000 else 1 for x in m.MTBF]
    C = [int(min(4, max(1, round(np.mean(r))))) for r in pr[["Producción", "Seguridad", "Ambiente", "Costo"]].values]
    out = pd.DataFrame({"Máquina": names, "Frecuencia": F, "Consecuencia": C, "Puntaje": [a * b for a, b in zip(F, C)]})
    out["Clase"] = ["A" if p >= 9 else "B" if p >= 4 else "C" for p in out["Puntaje"]]
    out = out.sort_values("Puntaje", ascending=False); st.dataframe(out, hide_index=True, use_container_width=True)
    f = go.Figure(go.Scatter(x=out["Consecuencia"], y=out["Frecuencia"], mode="markers+text", text=out["Clase"] + " · " + out["Máquina"].str.split().str[-1], textposition="top center", marker=dict(size=22)))
    f.update_layout(title="Matriz de riesgo", xaxis=dict(title="Consecuencia", range=[.5, 4.5], dtick=1), yaxis=dict(title="Frecuencia", range=[.5, 4.5], dtick=1)); st.plotly_chart(f, use_container_width=True)
    st.subheader("Recomendaciones")
    st.markdown("Orden de atención: " + " → ".join(out["Máquina"]) + ". Clase A: intervenir primero con análisis de causa raíz; clase B: preventivo planificado; clase C: correctivo o inspección básica.")

with T[6]:
    oe = pd.DataFrame({"Máquina": names, "Horas plan": [160., 160., 160.], "Horas paro": [18., 8., 2.], "Tasa nominal (u/h)": [100., 250., 400.], "Producción total": [12400., 35500., 61000.], "Defectuosas": [620., 355., 610.]})
    oe = st.data_editor(oe, hide_index=True, use_container_width=True).fillna(0)
    run = oe["Horas plan"] - oe["Horas paro"]
    A = run / oe["Horas plan"]; P = oe["Producción total"] / (run * oe["Tasa nominal (u/h)"]); Q = (oe["Producción total"] - oe["Defectuosas"]) / oe["Producción total"]
    nom = oe["Horas plan"] * oe["Tasa nominal (u/h)"]; good = oe["Producción total"] - oe["Defectuosas"]
    st.dataframe(pd.DataFrame({"Máquina": names, "Disponibilidad": A.map(lambda x: nf(x * 100, 1) + " %"), "Rendimiento": P.map(lambda x: nf(x * 100, 1) + " %"), "Calidad": Q.map(lambda x: nf(x * 100, 1) + " %"),
        "OEE": (A * P * Q).map(lambda x: nf(x * 100, 1) + " %"), "Capacidad nominal (u)": nom.map(nf), "Capacidad efectiva (u)": good.map(nf)}), hide_index=True, use_container_width=True)
    f = go.Figure([go.Bar(name="Pérdida por paros", x=names, y=nom - run * oe["Tasa nominal (u/h)"]), go.Bar(name="Pérdida por velocidad", x=names, y=run * oe["Tasa nominal (u/h)"] - oe["Producción total"]),
                   go.Bar(name="Pérdida por calidad", x=names, y=oe["Defectuosas"]), go.Bar(name="Producción buena", x=names, y=good)])
    f.update_layout(barmode="stack", title="De la capacidad nominal a la producción buena (unidades)"); st.plotly_chart(f, use_container_width=True)
    st.subheader("Recomendaciones")
    for i, n in enumerate(names):
        o = A[i] * P[i] * Q[i]; mn = min(A[i], P[i], Q[i]); cau = "paros (disponibilidad)" if mn == A[i] else "baja velocidad (rendimiento)" if mn == P[i] else "piezas defectuosas (calidad)"
        st.markdown(f"- **{n}**: OEE {nf(o * 100, 1)} % " + ("(por debajo de la meta de 85 %). " if o < .85 else "(cumple la meta de 85 %). ") + f"Mayor pérdida: {cau}.")
