# Autor: TORRES CONDOR GERALD LUIS
# Código de matrícula: 2024200534A
# Tema 53 (Unidad II): Asociaciones público-privadas adjudicadas en el Perú: monto, plazo y sector
# Fecha de extracción: 2026-11-27
"""
00_verificacion_fuentes.py  (script de DIAGNÓSTICO; se ejecuta antes de los 4 scripts)

Qué hace:
  1. Descarga y guarda los robots.txt de cada dominio y decide, con urllib.robotparser,
     si cada URL puede consultarse. Si una ruta está prohibida, NO se solicita.
  2. Prueba cada fuente candidata (API, CKAN, PPI, MEF, ProInversión) y registra
     el código HTTP, el tipo de contenido, el tamaño y el tipo de error si falla.
  3. Valida que el archivo PPI sea realmente un .dta de Stata (no una página HTML
     de error con HTTP 200) y que pandas.read_stata() pueda abrirlo.
  4. Explora la PPI: columnas, cómo aparece Perú y cuántos registros tiene.

Qué NO hace: no limpia, no filtra APP ni integra fuentes. Eso corresponde a los
scripts 01 a 03. Este script solo produce evidencia (log y crudos intactos).

Nota: robots.txt expresa reglas para rastreadores; no es una autorización legal
ni reemplaza los términos de uso de cada portal.
"""

import os
import hashlib
import shutil
import time
import datetime as dt
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
import pandas as pd

# ---------------------------------------------------------------------------
# 1. Configuración: parámetros congelados, rutas relativas y encabezados
# ---------------------------------------------------------------------------
FECHA_INICIO = "2000-01-01"   # inicio del periodo de estudio (constante, numeral 2.4.5)
FECHA_CORTE = "2025-12-31"    # fecha de corte (constante, no "hoy")
PAUSA_SEG = 1.5               # pausa > 1 s entre solicitudes (numeral 2.4.8)
TIMEOUT_SEG = 90              # tiempo máximo de espera por solicitud
USER_AGENT = ("UNCP-Finanzas1-TorresCondor/1.0 "
              "(investigacion academica; e_2024200534A@uncp.edu.pe)")

DIR_CRUDOS = "datos_crudos"   # rutas relativas a la raíz del repositorio
DIR_LOGS = "logs"
LOG = "log_verificacion.txt"
os.makedirs(DIR_CRUDOS, exist_ok=True)
os.makedirs(DIR_LOGS, exist_ok=True)

# Una sola sesión reutiliza la conexión y aplica el mismo User-Agent a todo
sesion = requests.Session()
sesion.headers.update({"User-Agent": USER_AGENT})

# Log nuevo en cada ejecución (modo "w") para no mezclar diagnósticos
INICIO = dt.datetime.now()
with open(LOG, "w", encoding="utf-8") as f:
    # Colab trabaja en UTC: se declara para que la hora del log sea interpretable
    f.write(f"DIAGNOSTICO DE FUENTES - inicio {INICIO:%Y-%m-%d %H:%M:%S} (hora del servidor; "
            f"zona: {time.tzname[0]}; Perú = UTC-5)\n")
    f.write(f"FECHA_INICIO={FECHA_INICIO} | FECHA_CORTE={FECHA_CORTE} | User-Agent={USER_AGENT}\n")


def registrar(texto):
    """Imprime en consola y escribe la línea en el log con fecha y hora."""
    linea = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {texto}"
    print(linea)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def solicitar(nombre, url):
    """GET con manejo de errores. Devuelve la respuesta o None.
    Distingue: respuesta OK, error HTTP, tiempo agotado y fallo de conexión."""
    try:
        r = sesion.get(url, timeout=TIMEOUT_SEG)
        tipo = r.headers.get("Content-Type", "?")
        estado = "OK" if r.ok else "ERROR HTTP"
        registrar(f"{nombre}: {estado} {r.status_code} | {tipo} | {len(r.content):,} bytes | {url}")
        return r
    except requests.exceptions.Timeout:
        registrar(f"{nombre}: TIEMPO AGOTADO (> {TIMEOUT_SEG} s) | {url}")
    except requests.exceptions.ConnectionError as e:
        registrar(f"{nombre}: FALLO DE CONEXIÓN | {url} | {e}")
    except requests.exceptions.RequestException as e:
        registrar(f"{nombre}: ERROR {type(e).__name__} | {url} | {e}")
    finally:
        time.sleep(PAUSA_SEG)  # la pausa se aplica siempre, haya éxito o error
    return None


# ---------------------------------------------------------------------------
# 2. Fuentes candidatas
# ---------------------------------------------------------------------------
URLS = {
    # Vía API candidata
    "BM_API_PPI_transporte": "https://api.worldbank.org/v2/country/PER/indicator/IE.PPI.TRAN.CD?format=json&per_page=100",
    "CKAN_busqueda_APP": "https://www.datosabiertos.gob.pe/api/3/action/package_search?q=asociaciones%20publico%20privadas&rows=20",
    "CKAN_busqueda_proinversion": "https://www.datosabiertos.gob.pe/api/3/action/package_search?q=proinversion&rows=20",
    # Vía descarga programática / scraping candidata
    "PPI_STATA_completo": "https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta",
    "MEF_indice_contratos_APP_PA": "https://www.mef.gob.pe/contenidos/inv_privada/normas/app/Indice_Contratos_APP_PA.pdf",
    "ProInversion_ficha_proyecto_665": "https://www.investinperu.pe/es/app/DatosProyecto?idAPProyecto=665",
    "ProInversion_cartera_pdf": "https://www.investinperu.pe/wp-content/uploads/2025/03/cartera-app-y-pa-esp-2.pdf",
}

# Nombre corto para guardar cada robots.txt según su dominio
NOMBRE_ROBOTS = {
    "api.worldbank.org": "robots_worldbank_api.txt",
    "www.worldbank.org": "robots_worldbank.txt",
    "www.datosabiertos.gob.pe": "robots_datosabiertos.txt",
    "www.mef.gob.pe": "robots_mef.txt",
    "www.investinperu.pe": "robots_investinperu.txt",
}

# ---------------------------------------------------------------------------
# 3. robots.txt: se consulta ANTES de cualquier otra solicitud
# ---------------------------------------------------------------------------
registrar("=== ETAPA 1: robots.txt ===")
reglas = {}  # dominio -> RobotFileParser (o None si no hay robots.txt utilizable)
for dominio in sorted({urlparse(u).netloc for u in URLS.values()}):
    url_robots = f"https://{dominio}/robots.txt"
    r = solicitar(f"robots {dominio}", url_robots)
    # Interpretación del código HTTP del robots.txt (criterio CONSERVADOR,
    # igual al de urllib.robotparser.read() de la biblioteca estándar):
    #   200 texto        -> se aplican las reglas publicadas
    #   401 / 403        -> acceso restringido: se prohíbe todo el dominio
    #   otros 4xx (404)  -> el archivo no existe: no hay reglas declaradas
    #   5xx o sin respuesta -> no se puede saber: se prohíbe todo el dominio
    # (RFC 9309 trata los 4xx como "sin restricción"; aquí se elige la opción
    # prudente y se documenta la discrepancia en el artículo.)
    if r is not None and r.ok and "html" not in r.headers.get("Content-Type", "").lower():
        archivo = os.path.join(DIR_CRUDOS, NOMBRE_ROBOTS.get(dominio, f"robots_{dominio}.txt"))
        with open(archivo, "w", encoding="utf-8") as f:
            f.write(r.text)  # evidencia sin editar
        rp = RobotFileParser()
        rp.parse(r.text.splitlines())
        reglas[dominio] = rp
        registrar(f"   {dominio}: reglas publicadas aplicadas; guardado en {archivo}")
    elif r is not None and r.status_code in (401, 403):
        reglas[dominio] = "PROHIBIDO"
        registrar(f"   {dominio}: HTTP {r.status_code} en robots.txt -> se trata como PROHIBIDO "
                  f"(posible bloqueo a clientes automatizados; registrar en incidencias_fuente.md)")
    elif r is not None and 400 <= r.status_code < 500:
        reglas[dominio] = None
        registrar(f"   {dominio}: HTTP {r.status_code}, robots.txt inexistente -> sin reglas declaradas")
    else:
        reglas[dominio] = "PROHIBIDO"
        registrar(f"   {dominio}: robots.txt no disponible (5xx o sin respuesta) -> se trata como PROHIBIDO")


def permitido(url):
    """True solo si robots.txt no prohíbe la URL para nuestro User-Agent."""
    regla = reglas.get(urlparse(url).netloc, "PROHIBIDO")
    if regla == "PROHIBIDO":
        return False
    return True if regla is None else regla.can_fetch(USER_AGENT, url)


# ---------------------------------------------------------------------------
# 4. Prueba de fuentes (solo las permitidas por robots.txt)
# ---------------------------------------------------------------------------
registrar("=== ETAPA 2: prueba de fuentes ===")
respuestas = {}
for nombre, url in URLS.items():
    if not permitido(url):
        registrar(f"{nombre}: OMITIDA, robots.txt prohíbe la ruta -> documentar en incidencias_fuente.md")
        respuestas[nombre] = None
        continue
    respuestas[nombre] = solicitar(nombre, url)

# API del Banco Mundial: HTTP 200 no basta; se comprueba que el JSON traiga datos
r = respuestas.get("BM_API_PPI_transporte")
if r is not None and r.ok:
    try:
        meta, filas = r.json()
        no_nulos = [x for x in filas if x.get("value") is not None]
        anios = sorted(int(x["date"]) for x in no_nulos)
        registrar(f"BM_API: {len(filas)} filas, {len(no_nulos)} con valor; años {anios[0]}-{anios[-1]}")
    except (ValueError, TypeError, KeyError, IndexError):
        registrar("BM_API: HTTP 200 pero el JSON no tiene la estructura [metadatos, datos] esperada")

# PDF: un PDF verdadero empieza con '%PDF'
for nombre in ["MEF_indice_contratos_APP_PA", "ProInversion_cartera_pdf"]:
    r = respuestas.get(nombre)
    if r is not None and r.ok:
        es_pdf = r.content[:4] == b"%PDF"
        registrar(f"{nombre}: {'PDF válido' if es_pdf else 'NO es un PDF'} | "
                  f"SHA-256 {hashlib.sha256(r.content).hexdigest()}")

# CKAN: ¿responde JSON y qué conjuntos devuelve?
for nombre in ["CKAN_busqueda_APP", "CKAN_busqueda_proinversion"]:
    r = respuestas.get(nombre)
    if r is None or not r.ok:
        continue
    try:
        res = r.json()["result"]
        registrar(f"{nombre}: {res['count']} conjuntos de datos")
        for p in res["results"]:
            org = (p.get("organization") or {}).get("title", "?")
            formatos = sorted({(x.get('format') or '?') for x in p.get("resources", [])})
            registrar(f"   - {p['title']} | {org} | formatos: {formatos}")
    except (ValueError, KeyError):
        registrar(f"{nombre}: la respuesta no es el JSON de CKAN (posible página de error o portal migrado)")

# ---------------------------------------------------------------------------
# 5. Validación y descarga de la PPI
# ---------------------------------------------------------------------------
registrar("=== ETAPA 3: validación del archivo PPI ===")


def parece_stata(contenido):
    """Un .dta moderno (formatos 117-119) empieza con '<stata_dta>';
    los antiguos (113-115) empiezan con el byte 113, 114 o 115.
    Una página HTML empieza con '<!DOCTYPE' o '<html'."""
    inicio = contenido[:20].lstrip().lower()
    if inicio.startswith(b"<!doctype") or inicio.startswith(b"<html"):
        return False
    return contenido[:11] == b"<stata_dta>" or (len(contenido) > 0 and contenido[0] in (113, 114, 115))


ppi = None
r = respuestas.get("PPI_STATA_completo")
if r is not None and r.ok:
    if not parece_stata(r.content):
        registrar("PPI: HTTP 200 pero el contenido NO es un .dta (probable página HTML). No se guarda.")
        registrar("   primeros bytes: " + repr(r.content[:120]))
    else:
        ruta_ppi = os.path.join(DIR_CRUDOS, "ppi_full_2024.dta")
        with open(ruta_ppi, "wb") as f:
            f.write(r.content)  # crudo intacto: no se edita nunca
        registrar(f"PPI SHA-256: {hashlib.sha256(r.content).hexdigest()}")
        try:
            # Se leen los datos con sus CÓDIGOS numéricos y, por separado, las
            # etiquetas de valor y de variable que vienen dentro del .dta
            with pd.read_stata(ruta_ppi, iterator=True) as lector:
                etiquetas_valor = lector.value_labels()      # {conjunto: {código: texto}}
                etiquetas_var = lector.variable_labels()     # {variable: descripción}
                ppi = lector.read(convert_categoricals=False)
                # Qué conjunto de etiquetas usa cada variable (vacío si ninguno).
                # _lbllist es interno de pandas; si no existe, se usa el mismo nombre.
                lbl = getattr(lector, "_lbllist", None) or []
                conjunto_de = {v: n for v, n in zip(ppi.columns, lbl) if n}
            registrar(f"PPI válido: {ppi.shape[0]:,} filas x {ppi.shape[1]} columnas -> {ruta_ppi}")
        except Exception as e:  # se registra cualquier fallo de lectura
            registrar(f"PPI: se descargó pero read_stata falló: {type(e).__name__}: {e}")
else:
    registrar("PPI: no se obtuvo una respuesta válida (ver etapa 2).")

# ---------------------------------------------------------------------------
# 6. Exploración de la PPI
# ---------------------------------------------------------------------------
if ppi is not None:
    registrar("=== ETAPA 4: exploración de la PPI ===")
    # Diccionario original de la fuente: nombre, tipo y descripción de cada variable
    registrar("Variables de la PPI (nombre | tipo | etiqueta):")
    for c in ppi.columns:
        registrar(f"   {c} | {ppi[c].dtype} | {etiquetas_var.get(c, '')}")
    registrar(f"Conjuntos de etiquetas de valor en el .dta: {list(etiquetas_valor)}")
    registrar(f"Variable -> conjunto de etiquetas: {conjunto_de}")

    def buscar_codigo(textos):
        """Busca en las etiquetas de valor el código numérico de un texto (p. ej. 'Peru')."""
        hallados = []
        for conjunto, mapa in etiquetas_valor.items():
            for codigo, texto in mapa.items():
                if str(texto).strip().lower() in textos:
                    hallados.append((conjunto, codigo, texto))
        return hallados

    def decodificar(col):
        """Devuelve la columna como texto, usando etiquetas de valor si es numérica."""
        s = ppi[col]
        conjunto = conjunto_de.get(col, col)  # solo el conjunto ASIGNADO a esa variable
        if pd.api.types.is_numeric_dtype(s) and conjunto in etiquetas_valor:
            mapa = etiquetas_valor[conjunto]
            return s.map(lambda v: mapa.get(v, v)).astype(str)  # códigos sin etiqueta se conservan
        return s.astype(str).str.strip()

    # Columnas candidatas a 'país' sin suponer un nombre fijo
    cand_pais = [c for c in ppi.columns if any(t in str(c).lower() for t in ("country", "economy"))]
    registrar(f"Columnas candidatas a país: {cand_pais} | tipos: {[str(ppi[c].dtype) for c in cand_pais]}")
    registrar(f"Etiquetas que dicen 'Peru' en el .dta: {buscar_codigo({'peru', 'perú'})}")

    peru, col_pais = None, None
    for c in cand_pais:
        texto = decodificar(c)
        registrar(f"   '{c}': ejemplos de valores {list(ppi[c].dropna().unique()[:5])} -> {list(texto.unique()[:5])}")
        mascara = texto.str.lower().isin({"peru", "perú", "per"})
        if mascara.any() and peru is None:
            col_pais, peru = c, ppi[mascara]

    if peru is None:
        registrar("No se identificó a Perú: revisar etiquetas y ejemplos de valores arriba.")
    else:
        registrar(f"Filas de Perú (columna '{col_pais}'): {len(peru)}")
        # El archivo es un panel: un proyecto puede tener varias filas (una por año de inversión, IY)
        if "ID" in peru.columns:
            registrar(f"Proyectos ÚNICOS de Perú (ID distintos): {peru['ID'].nunique()}")
            registrar(f"Filas por proyecto (Perú): {peru.groupby('ID').size().describe().round(2).to_dict()}")
        # Distribuciones que decidirán qué tipos de PPI equivalen a APP (en texto, no en códigos)
        proy = peru.drop_duplicates("ID") if "ID" in peru.columns else peru
        for c in ["type", "stype", "sector", "ssector", "status_n", "GGC", "UP", "bid_crit", "FCY"]:
            if c in proy.columns:
                serie = decodificar(c).loc[proy.index]
                registrar(f"Frecuencias de '{c}' (Perú, por proyecto):\n{serie.value_counts(dropna=False).to_string()}")
        for c in ["period", "investment", "physical", "private", "numberb"]:
            if c in proy.columns:
                registrar(f"'{c}' (Perú, por proyecto): no nulos={proy[c].notna().sum()}; "
                          f"descriptivos={proy[c].describe().round(2).to_dict()}")

# ---------------------------------------------------------------------------
# 7. Cierre: copia archivada del log para conservar el historial
# ---------------------------------------------------------------------------
registrar("Fin de la verificación.")
copia = os.path.join(DIR_LOGS, f"log_verificacion_{INICIO:%Y%m%d_%H%M%S}.txt")
shutil.copy(LOG, copia)
print(f"Copia del log archivada en {copia}")
