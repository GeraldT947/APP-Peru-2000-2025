# Autor: TORRES CONDOR GERALD LUIS
# Código de matrícula: 2024200534A
# Tema 53 (Unidad II): Asociaciones público-privadas adjudicadas en el Perú: monto, plazo y sector
# Fecha de extracción: 2026-11-27
"""
03_limpieza_datos.py — depuración, tipificación, faltantes, outliers y unión de fuentes.

Entradas (generadas por 01 y 02, nunca editadas):
  datos_crudos/datos_crudos_2024200534A_ppi.csv   PPI completa (códigos numéricos)
  datos_crudos/ppi_etiquetas.json                 etiquetas de valor y de variable
  datos_crudos/datos_crudos_2024200534A_api.csv   indicadores del Banco Mundial (formato largo)

Reglas metodológicas (se declaran en el artículo):
  R1 País: country = Perú (por etiqueta de valor, no por código supuesto).
  R2 APP: PPP = "PPP Project" (clasificación del propio Banco Mundial). Excluye
     privatizaciones (Full/Partial) y centrales Merchant.
  R3 Periodo: FECHA_INICIO <= FCY (año de cierre financiero) <= FECHA_CORTE.
  R4 Unidad: un registro por proyecto (ID). El archivo es un panel proyecto x año de inversión (IY).
  R5 Monto comprometido = investment del año IY == FCY (compromiso al cierre). La suma de todos
     los tramos se conserva como variable secundaria (robustez). Nada se imputa.
  R6 Deflactor: USD corrientes -> USD de 2024 con el IPC de EE. UU. (API), tramo por tramo.
  R7 Unión: llave = año (FCY del proyecto = año del indicador). Unión izquierda: ningún
     proyecto se pierde por la unión; se verifica que no se dupliquen filas.
  R8 Atípicos: se MARCAN (regla de Tukey sobre el log del monto), no se eliminan.

Salidas:
  datos_procesados/datos_procesados_2024200534A.csv        base A: un registro por APP
  datos_procesados/datos_procesados_2024200534A_anual.csv  base B: serie anual 2000-2024
  diccionario_variables.md, salidas/hash_sha256.txt, log_ejecucion.txt
"""

import hashlib
import json
import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# 1. Parámetros y rutas
# ---------------------------------------------------------------------------
FECHA_INICIO = "2000-01-01"
FECHA_CORTE = "2024-12-31"
ANIO_INI, ANIO_FIN = int(FECHA_INICIO[:4]), int(FECHA_CORTE[:4])
ANIO_BASE_PRECIOS = 2024
CODIGO = "2024200534A"

CRUDOS = Path("datos_crudos")
PROC = Path("datos_procesados")
SALIDAS = Path("salidas")
RUTA_PPI = CRUDOS / f"datos_crudos_{CODIGO}_ppi.csv"
RUTA_ETIQ = CRUDOS / "ppi_etiquetas.json"
RUTA_API = CRUDOS / f"datos_crudos_{CODIGO}_api.csv"
RUTA_A = PROC / f"datos_procesados_{CODIGO}.csv"
RUTA_B = PROC / f"datos_procesados_{CODIGO}_anual.csv"
LOG = Path("log_ejecucion.txt")
TZ = ZoneInfo("America/Lima")

URL_PPI = "https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta"
URL_API = "https://api.worldbank.org/v2/country/{pais}/indicator/{codigo}"

# Indicadores de la API: código -> nombre en la base procesada
API_VARS = {
    "NY.GDP.MKTP.KD.ZG": "crec_pbi",
    "FP.CPI.TOTL.ZG": "inflacion",
    "PA.NUS.FCRF": "tipo_cambio",
    "NE.GDI.FTOT.ZS": "fbkf_pbi",
    "NY.GDP.MKTP.CD": "pbi_usd",
    "FP.CPI.TOTL": "ipc_usa",
}


def registrar(texto: str) -> None:
    linea = f"[{dt.datetime.now(TZ):%Y-%m-%d %H:%M:%S %Z}] [03_limpieza] {texto}"
    print(linea)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(linea + "\n")


def sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# 2. Carga y decodificación de etiquetas
# ---------------------------------------------------------------------------
def cargar_ppi():
    ppi = pd.read_csv(RUTA_PPI, low_memory=False)
    etiq = json.loads(RUTA_ETIQ.read_text(encoding="utf-8"))
    registrar(f"PPI cruda: {len(ppi):,} filas x {ppi.shape[1]} columnas")
    return ppi, etiq


def decodificar(ppi: pd.DataFrame, etiq: dict, col: str) -> pd.Series:
    """Código numérico -> etiqueta, usando el conjunto asignado a ESA variable."""
    conjunto = etiq["conjunto_de_etiquetas"].get(col, col)
    mapa = etiq["value_labels"].get(conjunto)
    if not mapa:
        return ppi[col]
    def a_texto(v):
        if pd.isna(v):
            return np.nan
        return mapa.get(str(int(v)), str(v))  # código sin etiqueta: se conserva visible
    return ppi[col].map(a_texto)


# ---------------------------------------------------------------------------
# 3. Filtros R1-R3
# ---------------------------------------------------------------------------
def filtrar(ppi: pd.DataFrame, etiq: dict) -> pd.DataFrame:
    ppi = ppi.copy()
    ppi["pais_txt"] = decodificar(ppi, etiq, "country")
    ppi["ppp_txt"] = decodificar(ppi, etiq, "PPP")

    pe = ppi[ppi["pais_txt"].astype(str).str.strip().str.lower() == "peru"]
    registrar(f"R1 Perú: {len(pe)} filas, {pe['ID'].nunique()} proyectos")
    app = pe[pe["ppp_txt"] == "PPP Project"]
    registrar(f"R2 APP (PPP Project): {len(app)} filas, {app['ID'].nunique()} proyectos "
              f"(excluidos {pe['ID'].nunique() - app['ID'].nunique()} 'Other PPI')")
    app = app[app["FCY"].between(ANIO_INI, ANIO_FIN)]
    registrar(f"R3 FCY {ANIO_INI}-{ANIO_FIN}: {len(app)} filas, {app['ID'].nunique()} proyectos")
    if app.groupby("ID")["FCY"].nunique().max() > 1:
        raise ValueError("Un proyecto tiene varios FCY: revisar antes de continuar")
    return app


# ---------------------------------------------------------------------------
# 4. Indicadores de la API en formato ancho (una fila por año)
# ---------------------------------------------------------------------------
def cargar_api() -> pd.DataFrame:
    api = pd.read_csv(RUTA_API)
    api["anio"] = pd.to_numeric(api["anio"], errors="coerce").astype("Int64")
    ancho = (api.pivot_table(index="anio", columns="indicador", values="valor", aggfunc="first")
             .rename(columns=API_VARS).reset_index())
    faltan = [v for v in API_VARS.values() if v not in ancho.columns]
    if faltan:
        raise ValueError(f"Faltan indicadores de la API: {faltan}")
    ancho = ancho[["anio"] + list(API_VARS.values())]
    registrar(f"API: {len(ancho)} años x {len(API_VARS)} indicadores; "
              f"faltantes por indicador: {ancho.isna().sum().drop('anio').to_dict()}")
    return ancho


# ---------------------------------------------------------------------------
# 5. Construcción de la base A (proyecto)
# ---------------------------------------------------------------------------
def construir_base_a(app: pd.DataFrame, etiq: dict, api: pd.DataFrame) -> pd.DataFrame:
    app = app.copy()
    # Decodificar categóricas
    cats = {"sector": "sector", "ssector": "subsector", "Segment": "segmento", "type": "tipo_ppi",
            "stype": "subtipo_ppi", "status_n": "estado", "GGC": "nivel_gobierno",
            "UP": "iniciativa_privada", "bid_crit": "criterio_adjudicacion", "CAM": "metodo_adjudicacion"}
    for c in cats:
        app[c + "_txt"] = decodificar(app, etiq, c)

    # Deflactor tramo por tramo (R6): factor = IPC_2024 / IPC_año del tramo
    ipc = api.set_index("anio")["ipc_usa"]
    if pd.isna(ipc.get(ANIO_BASE_PRECIOS)):
        raise ValueError("Falta el IPC de EE. UU. del año base")
    app["factor_2024"] = app["IY"].map(lambda a: ipc.get(a, np.nan)).rdiv(ipc[ANIO_BASE_PRECIOS])
    app["inv_real"] = app["investment"] * app["factor_2024"]

    # R5: fila del cierre (IY == FCY); si un proyecto no la tiene, se registra y el monto queda NaN
    cierre = app[app["IY"] == app["FCY"]].drop_duplicates("ID").set_index("ID")
    sin_cierre = set(app["ID"]) - set(cierre.index)
    registrar(f"R5 proyectos sin fila IY == FCY: {len(sin_cierre)} {sorted(sin_cierre)[:10]}")

    tramos = app.groupby("ID").agg(
        monto_total_usd_mm=("investment", lambda s: s.sum(min_count=1)),
        monto_total_usd2024_mm=("inv_real", lambda s: s.sum(min_count=1)),
        n_tramos=("IY", "nunique"),
    )
    # Atributos del proyecto: de la fila de cierre o, si no hay, de su primer año de inversión
    base_attr = (app.sort_values(["ID", "IY"]).drop_duplicates("ID").set_index("ID"))
    base_attr.update(cierre)

    a = pd.DataFrame({
        "id_proyecto": base_attr.index.astype(int),
        "nombre_proyecto": base_attr["name"].astype(str).str.strip(),
        "anio_cierre": base_attr["FCY"].astype(int),
        "sector": base_attr["sector_txt"],
        "subsector": base_attr["ssector_txt"],
        "segmento": base_attr["Segment_txt"],
        "tipo_ppi": base_attr["type_txt"],
        "subtipo_ppi": base_attr["stype_txt"],
        "estado": base_attr["status_n_txt"],
        "nivel_gobierno": base_attr["GGC_txt"],
        "iniciativa_privada": base_attr["UP_txt"],
        "criterio_adjudicacion": base_attr["bid_crit_txt"],
        "metodo_adjudicacion": base_attr["CAM_txt"],
        "plazo_anios": pd.to_numeric(base_attr["period"], errors="coerce"),
        "num_ofertas": pd.to_numeric(base_attr["numberb"], errors="coerce"),
        "pct_privado": pd.to_numeric(base_attr["private"], errors="coerce"),
        "monto_cierre_usd_mm": cierre["investment"].reindex(base_attr.index),
        "monto_cierre_usd2024_mm": cierre["inv_real"].reindex(base_attr.index),
    }).reset_index(drop=True)
    a = a.merge(tramos, left_on="id_proyecto", right_index=True, how="left")

    # Variables derivadas
    a["ln_monto_real"] = np.log(a["monto_cierre_usd2024_mm"].where(a["monto_cierre_usd2024_mm"] > 0))
    a["cancelado"] = (a["estado"] == "Cancelled").astype(int)
    a["generacion_electrica"] = a["segmento"].astype(str).str.contains("generat", case=False).astype(int)

    # Normalizar 'no disponible' en categóricas (no es una categoría económica)
    for c in ["nivel_gobierno", "criterio_adjudicacion", "metodo_adjudicacion", "subtipo_ppi", "segmento"]:
        a[c] = a[c].replace({"NA": "No disponible", "Not Available": "No disponible",
                             "Other/NA": "No disponible", "Not Applicable": "No aplica"})

    # R7: unión con la API por año
    n0 = len(a)
    a = a.merge(api.drop(columns="ipc_usa"), left_on="anio_cierre", right_on="anio", how="left").drop(columns="anio")
    if len(a) != n0:
        raise ValueError("La unión con la API duplicó filas")
    a["monto_pct_pbi"] = a["monto_cierre_usd_mm"] * 1e6 / a["pbi_usd"] * 100  # ambos en USD corrientes
    registrar(f"R7 unión por año: {len(a)} proyectos; sin dato macro: {int(a['crec_pbi'].isna().sum())}")

    # R8: atípicos por Tukey sobre el log del monto (se marcan, no se borran)
    q1, q3 = a["ln_monto_real"].quantile([0.25, 0.75])
    li, ls = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
    a["atipico_monto"] = (~a["ln_monto_real"].between(li, ls) & a["ln_monto_real"].notna()).astype(int)
    registrar(f"R8 atípicos marcados: {int(a['atipico_monto'].sum())} (límites ln: {li:.2f}; {ls:.2f})")

    if a["id_proyecto"].duplicated().any():
        raise ValueError("id_proyecto duplicado en la base A")
    registrar("Faltantes por variable (no se imputan): " +
              str({k: int(v) for k, v in a.isna().sum().items() if v > 0}))
    return a.sort_values(["anio_cierre", "id_proyecto"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 6. Base B: serie anual 2000-2024
# ---------------------------------------------------------------------------
def construir_base_b(a: pd.DataFrame, api: pd.DataFrame) -> pd.DataFrame:
    anios = pd.DataFrame({"anio": range(ANIO_INI, ANIO_FIN + 1)})
    g = a.groupby("anio_cierre").agg(
        n_app=("id_proyecto", "nunique"),
        n_app_con_monto=("monto_cierre_usd2024_mm", "count"),  # transparencia: la suma omite faltantes
        monto_usd2024_mm=("monto_cierre_usd2024_mm", lambda s: s.sum(min_count=1)),
        plazo_medio=("plazo_anios", "mean"),
    ).reset_index().rename(columns={"anio_cierre": "anio"})
    b = anios.merge(g, on="anio", how="left")
    # Año sin cierres = cero observado (la PPI registra todos los cierres); plazo medio queda NaN
    b["n_app"] = b["n_app"].fillna(0).astype(int)
    b["n_app_con_monto"] = b["n_app_con_monto"].fillna(0).astype(int)
    b.loc[b["n_app"] == 0, "monto_usd2024_mm"] = 0.0
    b = b.merge(api.drop(columns="ipc_usa"), on="anio", how="left")
    registrar(f"Base B: {len(b)} años; APP totales = {b['n_app'].sum()} (debe igualar la base A: {len(a)})")
    if b["n_app"].sum() != len(a):
        raise ValueError("La serie anual no cuadra con la base A")
    return b


# ---------------------------------------------------------------------------
# 7. Diccionario de variables
# ---------------------------------------------------------------------------
def escribir_diccionario(a: pd.DataFrame, b: pd.DataFrame) -> None:
    ppi = f"Banco Mundial, PPI Database 2024 ({URL_PPI})"
    def api(cod, pais="PER"):
        return f"Banco Mundial, WDI vía API ({URL_API.format(pais=pais, codigo=cod)})"
    filas = [
        ("id_proyecto", "Identificador del proyecto en la PPI (ID)", "código", "único", ppi),
        ("nombre_proyecto", "Nombre del proyecto (name)", "texto", "único", ppi),
        ("anio_cierre", "Año de cierre financiero (FCY), aproximación al año de adjudicación", "año", "anual", ppi),
        ("sector / subsector / segmento", "Sector primario, subsector y segmento (sector, ssector, Segment)", "categoría", "único", ppi),
        ("tipo_ppi / subtipo_ppi", "Tipo y subtipo de participación privada (type, stype)", "categoría", "único", ppi),
        ("estado", "Estado del proyecto (status_n)", "categoría", "a 2024", ppi),
        ("nivel_gobierno", "Gobierno que otorga el contrato (GGC; 'Federal' = nacional)", "categoría", "único", ppi),
        ("iniciativa_privada", "Propuesta no solicitada (UP)", "Yes/No", "único", ppi),
        ("criterio_adjudicacion / metodo_adjudicacion", "Criterio de la oferta (bid_crit) y método (CAM)", "categoría", "único", ppi),
        ("plazo_anios", "Plazo del contrato (period)", "años", "único", ppi),
        ("num_ofertas", "Número de ofertas (numberb)", "número", "único", ppi),
        ("pct_privado", "Propiedad privada (private)", "%", "único", ppi),
        ("monto_cierre_usd_mm", "Inversión total del año de cierre, IY == FCY (investment)", "millones USD corrientes", "único", ppi),
        ("monto_cierre_usd2024_mm", "monto_cierre deflactado con IPC de EE. UU.", "millones USD de 2024", "único", ppi + " + " + api("FP.CPI.TOTL", "USA")),
        ("monto_total_usd_mm / monto_total_usd2024_mm", "Suma de todos los tramos de inversión (todos los IY)", "millones USD corrientes / de 2024", "único", ppi),
        ("n_tramos", "Número de años de inversión registrados", "número", "único", ppi),
        ("ln_monto_real", "Logaritmo natural de monto_cierre_usd2024_mm", "log", "único", "calculado"),
        ("cancelado / generacion_electrica / atipico_monto", "Indicadores 0/1: cancelado; segmento de generación; atípico Tukey", "0/1", "único", "calculado"),
        ("crec_pbi", "Crecimiento del PBI real del Perú en el año de cierre", "% anual", "anual", api("NY.GDP.MKTP.KD.ZG")),
        ("inflacion", "Inflación (IPC) del Perú", "% anual", "anual", api("FP.CPI.TOTL.ZG")),
        ("tipo_cambio", "Tipo de cambio oficial, promedio del año", "PEN por USD", "anual", api("PA.NUS.FCRF")),
        ("fbkf_pbi", "Formación bruta de capital fijo", "% del PBI", "anual", api("NE.GDI.FTOT.ZS")),
        ("pbi_usd", "PBI del Perú", "USD corrientes", "anual", api("NY.GDP.MKTP.CD")),
        ("monto_pct_pbi", "monto_cierre_usd_mm x 1e6 / pbi_usd x 100", "% del PBI", "único", "calculado"),
        ("n_app / monto_usd2024_mm / plazo_medio (base B)", "APP cerradas, APP con monto informado, monto real (suma de las informadas) y plazo medio por año", "número / millones USD 2024 / años", "anual", "calculado desde la base A"),
    ]
    lineas = ["# Diccionario de variables", "",
              f"Base A: `{RUTA_A.name}` ({len(a)} filas x {a.shape[1]} columnas). "
              f"Base B: `{RUTA_B.name}` ({len(b)} filas x {b.shape[1]} columnas).",
              f"Periodo: {FECHA_INICIO} a {FECHA_CORTE}. Fecha de extracción: 2026-11-27.", "",
              "| Variable | Definición | Unidad | Frecuencia | Fuente y endpoint |", "|---|---|---|---|---|"]
    lineas += [f"| {v} | {d} | {u} | {f} | {s} |" for v, d, u, f, s in filas]
    Path("diccionario_variables.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    registrar("diccionario_variables.md escrito")


# ---------------------------------------------------------------------------
# 8. Ejecución
# ---------------------------------------------------------------------------
def main() -> None:
    PROC.mkdir(exist_ok=True)
    SALIDAS.mkdir(exist_ok=True)
    registrar(f"INICIO | FECHA_INICIO={FECHA_INICIO} | FECHA_CORTE={FECHA_CORTE}")
    ppi, etiq = cargar_ppi()
    api = cargar_api()
    app = filtrar(ppi, etiq)
    a = construir_base_a(app, etiq, api)
    b = construir_base_b(a, api)

    a.to_csv(RUTA_A, index=False, encoding="utf-8")
    b.to_csv(RUTA_B, index=False, encoding="utf-8")
    sustantivas = ["monto_cierre_usd2024_mm", "plazo_anios", "sector", "subtipo_ppi", "crec_pbi", "inflacion"]
    registrar(f"Base A: {a.shape[0]} filas x {a.shape[1]} columnas | sustantivas clave: {sustantivas}")
    escribir_diccionario(a, b)

    hashes = {p.name: sha256(p) for p in (RUTA_A, RUTA_B)}
    (SALIDAS / "hash_sha256.txt").write_text(
        "\n".join(f"{h}  datos_procesados/{n}" for n, h in hashes.items()) + "\n", encoding="utf-8")
    for n, h in hashes.items():
        registrar(f"SHA-256 {n}: {h}")
    registrar("FIN")


if __name__ == "__main__":
    main()
