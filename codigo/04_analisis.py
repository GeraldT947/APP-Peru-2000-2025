# Autor: TORRES CONDOR GERALD LUIS
# Código de matrícula: 2024200534A
# Tema 53 (Unidad II): Asociaciones público-privadas adjudicadas en el Perú: monto, plazo y sector
# Fecha de extracción: 2026-11-27
"""
04_analisis.py — tablas, figuras y estimaciones del artículo, generadas SOLO desde
datos_procesados/ y guardadas en salidas/.

Pregunta: ¿qué características sectoriales, contractuales y temporales están ASOCIADAS
con el monto de inversión comprometido en las APP adjudicadas en el Perú?
Los coeficientes miden asociaciones condicionales, NO efectos causales.

Estimación: MCO con errores estándar robustos HC3 (heterocedasticidad; recomendados en
muestras pequeñas). Se programa la fórmula con numpy para poder explicarla; si
statsmodels está instalado (Colab), se compara el resultado y se registra la diferencia.
No hay aleatoriedad en este script, por lo que no se requiere semilla.
"""

import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")  # genera archivos sin abrir ventanas
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# 1. Parámetros y rutas
# ---------------------------------------------------------------------------
FECHA_INICIO = "2000-01-01"
FECHA_CORTE = "2024-12-31"
CODIGO = "2024200534A"
RUTA_A = Path("datos_procesados") / f"datos_procesados_{CODIGO}.csv"
RUTA_B = Path("datos_procesados") / f"datos_procesados_{CODIGO}_anual.csv"
SAL = Path("salidas")
LOG = Path("log_ejecucion.txt")
TZ = ZoneInfo("America/Lima")
ENCAB = {"Monto_total": "Monto total", "Monto_mediano": "Monto mediano", "Plazo_medio": "Plazo medio",
         "Con_plazo": "Con plazo", "Participación_monto_%": "% del monto"}
ETIQ_REG = {"plazo_anios": "Plazo (años)", "sector_g: Energía": "Energía", "sector_g: Otros (agua, TIC)": "Otros (agua, TIC)",
            "subtipo_g: BOO": "BOO", "subtipo_g: Otro / no disponible": "Otro / no disponible",
            "subtipo_g: Rehabilitación (BROT/ROT)": "Rehabilitación (BROT/ROT)", "periodo: 2008-2015": "Periodo 2008-2015",
            "periodo: 2016-2024": "Periodo 2016-2024", "crec_pbi": "Crecimiento del PBI (%)", "inflacion": "Inflación (%)",
            "fbkf_pbi": "FBKF (% PBI)", "iniciativa_priv": "Iniciativa privada", "R2": "R²", "R2 ajustado": "R² ajustado"}
PERIODOS = [(2000, 2007, "2000-2007"), (2008, 2015, "2008-2015"), (2016, 2024, "2016-2024")]


def registrar(texto: str) -> None:
    linea = f"[{dt.datetime.now(TZ):%Y-%m-%d %H:%M:%S %Z}] [04_analisis] {texto}"
    print(linea)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(linea + "\n")


# ---------------------------------------------------------------------------
# 2. Preparación de categorías (decisiones declaradas en el artículo)
# ---------------------------------------------------------------------------
def preparar(a: pd.DataFrame) -> pd.DataFrame:
    a = a.copy()
    # Sectores con pocas observaciones se agrupan para que la estimación sea estable
    a["sector_g"] = a["sector"].where(a["sector"].isin(["Energy", "Transport"]), "Otros (agua, TIC)")
    a["sector_g"] = a["sector_g"].replace({"Energy": "Energía", "Transport": "Transporte"})
    sub = {"Build, operate, and transfer": "BOT",
           "Build, own, and operate": "BOO",
           "Build, rehabilitate, operate, and transfer": "Rehabilitación (BROT/ROT)",
           "Rehabilitate, operate, and transfer": "Rehabilitación (BROT/ROT)"}
    a["subtipo_g"] = a["subtipo_ppi"].map(sub).fillna("Otro / no disponible")
    a["periodo"] = pd.cut(a["anio_cierre"], bins=[p[0] - 1 for p in PERIODOS] + [PERIODOS[-1][1]],
                          labels=[p[2] for p in PERIODOS])
    a["iniciativa_priv"] = (a["iniciativa_privada"] == "Yes").astype(int)
    return a


# ---------------------------------------------------------------------------
# 3. MCO con errores HC3 (fórmula explícita)
# ---------------------------------------------------------------------------
def disenio(df: pd.DataFrame, y: str, num: list, cat: dict):
    """Matriz X con constante, variables numéricas y dummies (categoría base explícita)."""
    cols = [y] + num + list(cat)
    d = df[cols].dropna()
    X = pd.DataFrame({"Constante": 1.0}, index=d.index)
    for c in num:
        X[c] = d[c].astype(float)
    for c, base in cat.items():
        for nivel in sorted(d[c].astype(str).unique()):
            if nivel != base:
                X[f"{c}: {nivel}"] = (d[c].astype(str) == nivel).astype(float)
    X = X.loc[:, X.std(ddof=0).gt(0) | (X.columns == "Constante")]  # quita dummies sin variación
    return d[y].astype(float), X


def mco_hc3(yv: pd.Series, X: pd.DataFrame) -> dict:
    Xm, yv_ = X.to_numpy(), yv.to_numpy()
    n, k = Xm.shape
    XtX_inv = np.linalg.inv(Xm.T @ Xm)
    beta = XtX_inv @ Xm.T @ yv_
    e = yv_ - Xm @ beta
    h = np.einsum("ij,jk,ik->i", Xm, XtX_inv, Xm)          # apalancamiento h_ii
    omega = (e / (1 - h)) ** 2                             # HC3: e_i^2 / (1 - h_ii)^2
    V = XtX_inv @ (Xm.T * omega) @ Xm @ XtX_inv
    se = np.sqrt(np.diag(V))
    t = beta / se
    p = 2 * stats.t.sf(np.abs(t), df=n - k)
    r2 = 1 - (e @ e) / ((yv_ - yv_.mean()) @ (yv_ - yv_.mean()))
    return {"coef": pd.Series(beta, X.columns), "se": pd.Series(se, X.columns),
            "p": pd.Series(p, X.columns), "n": n, "k": k,
            "r2": r2, "r2_aj": 1 - (1 - r2) * (n - 1) / (n - k)}


def mco_cluster(yv: pd.Series, X: pd.DataFrame, grupos: pd.Series) -> dict:
    """MCO con errores agrupados (CR1) por año de cierre.
    Necesario porque las variables macro valen lo mismo para todos los proyectos de un
    año: sus errores no son independientes dentro del año (problema de Moulton)."""
    res = mco_hc3(yv, X)
    Xm, e = X.to_numpy(), yv.to_numpy() - X.to_numpy() @ res["coef"].to_numpy()
    n, k = Xm.shape
    XtX_inv = np.linalg.inv(Xm.T @ Xm)
    g = grupos.to_numpy()
    carne = sum(np.outer(Xm[g == c].T @ e[g == c], Xm[g == c].T @ e[g == c]) for c in np.unique(g))
    G = len(np.unique(g))
    V = XtX_inv @ carne @ XtX_inv * (G / (G - 1)) * ((n - 1) / (n - k))  # corrección CR1
    se = np.sqrt(np.diag(V))
    p = 2 * stats.t.sf(np.abs(res["coef"].to_numpy() / se), df=G - 1)  # t con G-1 g.l. (conservador)
    res.update({"se": pd.Series(se, X.columns), "p": pd.Series(p, X.columns), "G": G})
    return res


def vif(X: pd.DataFrame) -> pd.Series:
    """Factor de inflación de varianza de cada regresor (sin la constante)."""
    out = {}
    for c in X.columns.drop("Constante"):
        otros = X.drop(columns=c)
        b = np.linalg.lstsq(otros, X[c], rcond=None)[0]
        res = X[c] - otros @ b
        r2 = 1 - res.var() / X[c].var()
        out[c] = np.inf if r2 >= 1 else 1 / (1 - r2)
    return pd.Series(out)


def comparar_statsmodels(yv, X, res, nombre):
    try:
        import statsmodels.api as sm
    except ImportError:
        registrar(f"{nombre}: statsmodels no instalado; se omite la verificación cruzada")
        return
    m = sm.OLS(yv, X).fit(cov_type="HC3")
    dif = max((m.params - res["coef"]).abs().max(), (m.bse - res["se"]).abs().max())
    registrar(f"{nombre}: verificación con statsmodels OLS HC3 -> diferencia máxima {dif:.2e}")


def estrellas(p):
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""


# ---------------------------------------------------------------------------
# 4. Tablas descriptivas
# ---------------------------------------------------------------------------
def tablas_descriptivas(a: pd.DataFrame) -> None:
    num = {"monto_cierre_usd2024_mm": "Monto al cierre (millones USD 2024)",
           "plazo_anios": "Plazo del contrato (años)",
           "num_ofertas": "Número de ofertas",
           "pct_privado": "Participación privada (%)",
           "crec_pbi": "Crecimiento del PBI (%)",
           "inflacion": "Inflación (%)",
           "fbkf_pbi": "FBKF (% del PBI)"}
    t1 = pd.DataFrame({etq: {"n": a[c].notna().sum(), "Media": a[c].mean(), "D.E.": a[c].std(),
                             "Mín.": a[c].min(), "Mediana": a[c].median(), "Máx.": a[c].max()}
                       for c, etq in num.items()}).T.round(2)
    t1.to_csv(SAL / "tabla1_descriptivos.csv", encoding="utf-8")
    t1.to_latex(SAL / "tabla1_descriptivos.tex", float_format="%.2f", escape=True)

    def por(grupo, archivo):
        t = a.groupby(grupo, observed=True).agg(
            APP=("id_proyecto", "count"),
            Monto_total=("monto_cierre_usd2024_mm", "sum"),
            Monto_mediano=("monto_cierre_usd2024_mm", "median"),
            Plazo_medio=("plazo_anios", "mean"),
            Con_plazo=("plazo_anios", "count"))
        t["Participación_monto_%"] = 100 * t["Monto_total"] / t["Monto_total"].sum()
        t = t.round(2)
        t.to_csv(SAL / f"{archivo}.csv", encoding="utf-8")
        # Versión para el artículo: encabezados legibles y caracteres especiales escapados
        t.rename(columns=ENCAB).rename_axis(None).to_latex(
            SAL / f"{archivo}.tex", float_format="%.2f", escape=True)
        return t

    t2 = por("sector_g", "tabla2_por_sector")
    t3 = por("subtipo_g", "tabla3_por_subtipo")
    t4 = por("periodo", "tabla4_por_periodo")
    registrar(f"Tabla 2 (sector):\n{t2.to_string()}")
    registrar(f"Tabla 3 (subtipo):\n{t3.to_string()}")
    registrar(f"Tabla 4 (periodo):\n{t4.to_string()}")

    # Pruebas no paramétricas: ¿difiere el monto entre grupos? (no asume normalidad)
    filas = []
    for g in ["sector_g", "subtipo_g", "periodo"]:
        grupos = [x["ln_monto_real"].dropna() for _, x in a.groupby(g, observed=True) if x["ln_monto_real"].notna().sum() >= 3]
        h, p = stats.kruskal(*grupos)
        filas.append({"Agrupación": g, "H de Kruskal-Wallis": round(h, 3), "p-valor": round(p, 4), "Grupos": len(grupos)})
    d = a[["ln_monto_real", "plazo_anios"]].dropna()
    rho, p_rho = stats.spearmanr(d["ln_monto_real"], d["plazo_anios"])
    filas.append({"Agrupación": f"Spearman ln(monto)-plazo (n={len(d)})", "H de Kruskal-Wallis": round(rho, 3),
                  "p-valor": round(p_rho, 4), "Grupos": "rho"})
    t5 = pd.DataFrame(filas)
    t5.to_csv(SAL / "tabla5_pruebas_no_parametricas.csv", index=False, encoding="utf-8")
    t5.to_latex(SAL / "tabla5_pruebas_no_parametricas.tex", index=False, escape=True)
    registrar(f"Tabla 5 (pruebas):\n{t5.to_string(index=False)}")


# ---------------------------------------------------------------------------
# 5. Figuras
# ---------------------------------------------------------------------------
def figuras(a: pd.DataFrame, b: pd.DataFrame) -> None:
    plt.rcParams.update({"font.size": 10, "figure.dpi": 150})
    # Figura 1: serie anual (base B)
    fig, ax1 = plt.subplots(figsize=(8, 4))
    ax1.bar(b["anio"], b["monto_usd2024_mm"] / 1000, color="#4C72B0", label="Monto (miles de millones USD 2024)")
    ax1.set_ylabel("Monto comprometido (miles de millones USD 2024)")
    ax2 = ax1.twinx()
    ax2.plot(b["anio"], b["n_app"], color="#C44E52", marker="o", label="Número de APP")
    ax2.set_ylabel("Número de APP con cierre financiero")
    ax1.set_xlabel("Año de cierre financiero")
    fig.legend(loc="upper left", bbox_to_anchor=(0.08, 0.95), frameon=False)
    fig.tight_layout()
    fig.savefig(SAL / "figura1_serie_anual.png")
    plt.close(fig)

    # Figura 2: distribución del log del monto por sector
    fig, ax = plt.subplots(figsize=(7, 4))
    grupos = [(n, g["ln_monto_real"].dropna()) for n, g in a.groupby("sector_g")]
    ax.boxplot([g for _, g in grupos], tick_labels=[f"{n}\n(n={len(g)})" for n, g in grupos])
    ax.set_ylabel("ln(monto al cierre, millones USD 2024)")
    fig.tight_layout()
    fig.savefig(SAL / "figura2_monto_por_sector.png")
    plt.close(fig)

    # Figura 3: plazo vs log del monto
    fig, ax = plt.subplots(figsize=(7, 4))
    for n, g in a.groupby("sector_g"):
        ax.scatter(g["plazo_anios"], g["ln_monto_real"], label=n, alpha=0.75)
    ax.set_xlabel("Plazo del contrato (años)")
    ax.set_ylabel("ln(monto al cierre, millones USD 2024)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(SAL / "figura3_plazo_vs_monto.png")
    plt.close(fig)
    registrar("Figuras 1-3 guardadas en salidas/")


# ---------------------------------------------------------------------------
# 6. Regresiones
# ---------------------------------------------------------------------------
def regresiones(a: pd.DataFrame) -> None:
    cat_base = {"sector_g": "Transporte", "subtipo_g": "BOT"}
    macro = ["crec_pbi", "inflacion", "fbkf_pbi"]
    especificaciones = {
        # M1: características contractuales y sectoriales + periodo
        "M1": (a, "ln_monto_real", ["plazo_anios"], {**cat_base, "periodo": "2000-2007"}),
        # M2: sustituye el periodo por las condiciones macro del año de cierre (vía API)
        "M2": (a, "ln_monto_real", ["plazo_anios"] + macro, cat_base),
        # M3: sin plazo (que falta en ~30 %) para usar más proyectos; añade iniciativa privada
        "M3": (a, "ln_monto_real", ["iniciativa_priv"] + macro, cat_base),
        # Robustez de M2
        "R1 sin generación eléctrica": (a[a["generacion_electrica"] == 0], "ln_monto_real", ["plazo_anios"] + macro, cat_base),
        "R2 sin atípicos": (a[a["atipico_monto"] == 0], "ln_monto_real", ["plazo_anios"] + macro, cat_base),
        "R3 monto total (todos los tramos)": (a.assign(ln_total=np.log(a["monto_total_usd2024_mm"].where(a["monto_total_usd2024_mm"] > 0))),
                                              "ln_total", ["plazo_anios"] + macro, cat_base),
    }
    resultados = {}
    for nombre, (df, y, num, cat) in especificaciones.items():
        yv, X = disenio(df, y, num, cat)
        if len(yv) <= X.shape[1] + 5:
            registrar(f"{nombre}: muy pocas observaciones ({len(yv)}) para {X.shape[1]} parámetros; se omite")
            continue
        res = mco_hc3(yv, X)
        resultados[nombre] = res
        registrar(f"{nombre}: n={res['n']}, k={res['k']}, R2={res['r2']:.3f}, R2 ajustado={res['r2_aj']:.3f}")
        comparar_statsmodels(yv, X, res, nombre)
        if nombre == "M2":
            # R4: mismo M2 con errores agrupados por año de cierre
            anio = df.loc[yv.index, "anio_cierre"]
            rc = mco_cluster(yv, X, anio)
            resultados["R4 M2 EE agrupados por año"] = rc
            registrar(f"R4: M2 con errores agrupados por año (G={rc['G']} años)")
            try:
                import statsmodels.api as sm
                mc = sm.OLS(yv, X).fit(cov_type="cluster", cov_kwds={"groups": anio})
                registrar(f"R4: verificación con statsmodels cluster -> diferencia máxima EE "
                          f"{(mc.bse - rc['se']).abs().max():.2e}")
            except ImportError:
                pass
            v = vif(X).round(2)
            v.to_csv(SAL / "tabla7_vif_M2.csv", header=["VIF"], encoding="utf-8")
            registrar(f"VIF de M2 (>10 indica colinealidad severa):\n{v.to_string()}")

    # Tabla de regresión: coeficiente con estrellas y (error estándar HC3)
    variables = list(dict.fromkeys(v for r in resultados.values() for v in r["coef"].index))
    tabla = pd.DataFrame(index=variables + ["n", "R2", "R2 ajustado"], columns=list(resultados))
    for nombre, r in resultados.items():
        for v in r["coef"].index:
            tabla.loc[v, nombre] = f"{r['coef'][v]:.3f}{estrellas(r['p'][v])} ({r['se'][v]:.3f})"
        tabla.loc["n", nombre] = r["n"]
        tabla.loc["R2", nombre] = f"{r['r2']:.3f}"
        tabla.loc["R2 ajustado", nombre] = f"{r['r2_aj']:.3f}"
    tabla = tabla.fillna("")
    tabla.to_csv(SAL / "tabla6_regresiones.csv", encoding="utf-8")
    # Versión para el artículo: nombres legibles; modelos en columnas cortas
    tabla.rename(index=ETIQ_REG).rename(columns=lambda c: c.split(" ")[0]).to_latex(
        SAL / "tabla6_regresiones.tex", escape=True)
    registrar("Tabla 6: variable dependiente ln(monto al cierre, USD 2024); EE robustos HC3 entre paréntesis; "
              "*** p<0.01, ** p<0.05, * p<0.10. Asociaciones condicionales, no causales.\n" + tabla.to_string())


# ---------------------------------------------------------------------------
# 7. Ejecución
# ---------------------------------------------------------------------------
def main() -> None:
    SAL.mkdir(exist_ok=True)
    registrar(f"INICIO | FECHA_INICIO={FECHA_INICIO} | FECHA_CORTE={FECHA_CORTE}")
    a = preparar(pd.read_csv(RUTA_A))
    b = pd.read_csv(RUTA_B)
    registrar(f"Base A: {len(a)} APP; con monto: {a['ln_monto_real'].notna().sum()}; "
              f"con monto y plazo: {a[['ln_monto_real', 'plazo_anios']].dropna().shape[0]}")
    tablas_descriptivas(a)
    figuras(a, b)
    regresiones(a)
    registrar("FIN")


if __name__ == "__main__":
    main()
