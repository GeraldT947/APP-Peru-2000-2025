# Autor: TORRES CONDOR GERALD LUIS
# Código de matrícula: 2024200534A
# Tema 53 (Unidad II): Asociaciones público-privadas adjudicadas en el Perú: monto, plazo y sector
# Fecha de extracción: 2026-11-27
"""
02_scraping_web.py — VÍA 2 (descarga programática, numeral 2.4.3).

Fuente: Banco Mundial, Private Participation in Infrastructure (PPI) Database,
archivo Stata completo publicado en su portal:
  https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta

Por qué cuenta como vía de scraping/descarga programática: el script solicita el
archivo desde su URL oficial, verifica que sea un .dta real, lo guarda INTACTO en
/datos_crudos y lo parsea con código (pandas.read_stata). No hay clic ni Excel manual.

Fuentes descartadas (documentadas en incidencias_fuente.md, con el log del diagnóstico):
  - investinperu.pe (ProInversión): robots.txt responde HTTP 403 -> bloqueado por criterio conservador.
  - API CKAN de datosabiertos.gob.pe: el endpoint package_search responde HTTP 404.

Salidas:
  datos_crudos/ppi_full_2024.dta                 archivo original, sin editar
  datos_crudos/datos_crudos_2024200534A_ppi.csv  mismo contenido en CSV (códigos numéricos)
  datos_crudos/ppi_etiquetas.json                etiquetas de variable y de valor del .dta
  log_ejecucion.txt                              fecha, hora, URL, HTTP, filas y SHA-256
"""

import hashlib
import json
import time
import datetime as dt
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo

import pandas as pd
import requests

# ---------------------------------------------------------------------------
# 1. Parámetros congelados
# ---------------------------------------------------------------------------
FECHA_INICIO = "2000-01-01"   # se aplica como filtro en 03_limpieza (aquí se guarda la base completa)
FECHA_CORTE = "2024-12-31"    # última edición disponible de la PPI: 2024
CODIGO_MATRICULA = "2024200534A"
URL_PPI = "https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta"

PAUSA_SEG = 1.5
TIMEOUT_SEG = 120
REINTENTOS = 3
USER_AGENT = ("UNCP-Finanzas1-TorresCondor/2.0 "
              "(investigacion academica; e_2024200534A@uncp.edu.pe)")

DIR_CRUDOS = Path("datos_crudos")
RUTA_DTA = DIR_CRUDOS / "ppi_full_2024.dta"
RUTA_CSV = DIR_CRUDOS / f"datos_crudos_{CODIGO_MATRICULA}_ppi.csv"
RUTA_ETIQ = DIR_CRUDOS / "ppi_etiquetas.json"
LOG = Path("log_ejecucion.txt")
TZ = ZoneInfo("America/Lima")

sesion = requests.Session()
sesion.headers.update({"User-Agent": USER_AGENT})


def registrar(texto: str) -> None:
    linea = f"[{dt.datetime.now(TZ):%Y-%m-%d %H:%M:%S %Z}] [02_descarga] {texto}"
    print(linea)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(linea + "\n")


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# 2. robots.txt (criterio conservador idéntico al del diagnóstico)
# ---------------------------------------------------------------------------
def acceso_permitido(url: str) -> bool:
    dominio = urlparse(url).netloc
    try:
        r = sesion.get(f"https://{dominio}/robots.txt", timeout=TIMEOUT_SEG)
    except requests.exceptions.RequestException as e:
        registrar(f"robots {dominio}: sin respuesta ({type(e).__name__}) -> BLOQUEAR")
        return False
    finally:
        time.sleep(PAUSA_SEG)
    registrar(f"robots {dominio}: HTTP {r.status_code}")
    if r.status_code == 404:
        return True
    if r.ok and "html" not in r.headers.get("Content-Type", "").lower():
        rp = RobotFileParser()
        rp.parse(r.text.splitlines())
        permitido = rp.can_fetch(USER_AGENT, url)
        registrar(f"   ruta {urlparse(url).path}: {'PERMITIDA' if permitido else 'PROHIBIDA'}")
        return permitido
    return False


# ---------------------------------------------------------------------------
# 3. Validación del contenido: HTTP 200 no basta
# ---------------------------------------------------------------------------
def es_stata(contenido: bytes) -> bool:
    """.dta 117-119 empieza con '<stata_dta>'; 113-115 con el byte 113-115; HTML con '<'."""
    inicio = contenido[:20].lstrip().lower()
    if inicio.startswith((b"<!doctype", b"<html")):
        return False
    return contenido.startswith(b"<stata_dta>") or (len(contenido) > 0 and contenido[0] in (113, 114, 115))


def descargar() -> bytes | None:
    for intento in range(1, REINTENTOS + 1):
        try:
            r = sesion.get(URL_PPI, timeout=TIMEOUT_SEG)
            registrar(f"GET {URL_PPI} | HTTP {r.status_code} | "
                      f"{r.headers.get('Content-Type', '?')} | {len(r.content):,} bytes | intento {intento}")
            if r.ok and es_stata(r.content):
                return r.content
            if r.ok:
                registrar("   HTTP 200 pero el contenido no es un .dta: no se guarda")
                return None
            if 400 <= r.status_code < 500 and r.status_code != 429:
                return None  # error no transitorio
        except requests.exceptions.RequestException as e:
            registrar(f"   {type(e).__name__}: {e}")
        finally:
            time.sleep(PAUSA_SEG * intento)
    registrar("   agotados los reintentos")
    return None


# ---------------------------------------------------------------------------
# 4. Ejecución
# ---------------------------------------------------------------------------
def main() -> None:
    DIR_CRUDOS.mkdir(parents=True, exist_ok=True)
    registrar(f"INICIO | FECHA_INICIO={FECHA_INICIO} | FECHA_CORTE={FECHA_CORTE}")
    if not acceso_permitido(URL_PPI):
        registrar("Acceso no permitido por la política de robots: se detiene la descarga.")
        return

    contenido = descargar()
    if contenido is None:
        registrar("FIN sin archivo válido")
        return
    RUTA_DTA.write_bytes(contenido)  # evidencia primaria: no se edita nunca
    registrar(f"Guardado {RUTA_DTA} | SHA-256 {sha256(RUTA_DTA)}")

    # Parseo con código: datos en códigos numéricos + etiquetas por separado
    with pd.io.stata.StataReader(str(RUTA_DTA), convert_categoricals=False) as lector:
        etiq_valor = lector.value_labels()
        etiq_var = lector.variable_labels()
        datos = lector.read()
        # Conjunto de etiquetas asignado a cada variable (atributo interno de pandas)
        conjunto_de = {v: n for v, n in zip(datos.columns, getattr(lector, "_lbllist", []) or []) if n}

    datos.to_csv(RUTA_CSV, index=False, encoding="utf-8")
    registrar(f"Guardado {RUTA_CSV} | {len(datos):,} filas x {datos.shape[1]} columnas | SHA-256 {sha256(RUTA_CSV)}")

    # Las etiquetas se guardan como JSON para decodificar en 03 y documentar el diccionario
    RUTA_ETIQ.write_text(json.dumps({
        "variable_labels": etiq_var,
        "conjunto_de_etiquetas": conjunto_de,
        "value_labels": {k: {str(c): t for c, t in m.items()} for k, m in etiq_valor.items()},
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    registrar(f"Guardado {RUTA_ETIQ} | {len(etiq_var)} etiquetas de variable, {len(etiq_valor)} conjuntos de valor")
    registrar("FIN")


if __name__ == "__main__":
    main()
