# Autor: TORRES CONDOR GERALD LUIS
# Código de matrícula: 2024200534A
# Tema 53 (Unidad II): Asociaciones público-privadas adjudicadas en el Perú: monto, plazo y sector
# Fecha de extracción: 2026-11-27
"""
01_extraccion_api.py — VÍA 1 (API): API REST de indicadores del Banco Mundial (WDI).

Qué aporta esta fuente a la investigación (información DISTINTA a la PPI):
  - Contexto macroeconómico del Perú en el año de cierre financiero de cada APP
    (crecimiento del PBI, inflación, tipo de cambio, inversión bruta fija, PBI en USD).
  - IPC de EE. UU., para deflactar los montos de la PPI (USD corrientes) a USD de 2024.
No se usan los indicadores IE.PPI.* porque se construyen con la misma base PPI
(serían una fuente circular, no independiente).

Endpoint: https://api.worldbank.org/v2/country/{pais}/indicator/{codigo}?format=json&date={ini}:{fin}
No requiere clave (por eso .env.example no lleva variables para esta API).

Salidas:
  datos_crudos/api_bm/{pais}_{codigo}.json      respuesta original de cada página, sin editar
  datos_crudos/datos_crudos_2024200534A_api.csv tabla larga: aplanado directo del JSON
  log_ejecucion.txt                             fecha, hora, URL, HTTP y filas por consulta
"""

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
# 1. Parámetros congelados (numeral 2.4.5): no se usan fechas dinámicas
# ---------------------------------------------------------------------------
FECHA_INICIO = "2000-01-01"
FECHA_CORTE = "2024-12-31"        # la PPI descargada llega a 2024
CODIGO_MATRICULA = "2024200534A"

# Indicadores WDI: (país, código, nombre corto en el procesado, descripción)
INDICADORES = [
    ("PER", "NY.GDP.MKTP.KD.ZG", "crec_pbi", "Crecimiento del PBI real (% anual)"),
    ("PER", "FP.CPI.TOTL.ZG", "inflacion", "Inflación, precios al consumidor (% anual)"),
    ("PER", "PA.NUS.FCRF", "tipo_cambio", "Tipo de cambio oficial (PEN por USD, promedio)"),
    ("PER", "NE.GDI.FTOT.ZS", "fbkf_pbi", "Formación bruta de capital fijo (% del PBI)"),
    ("PER", "NY.GDP.MKTP.CD", "pbi_usd", "PBI (USD corrientes)"),
    ("USA", "FP.CPI.TOTL", "ipc_usa", "IPC de EE. UU. (2010 = 100), para deflactar USD"),
]

URL_BASE = "https://api.worldbank.org/v2/country/{pais}/indicator/{codigo}"
PAUSA_SEG = 1.5
TIMEOUT_SEG = 60
REINTENTOS = 3
USER_AGENT = ("UNCP-Finanzas1-TorresCondor/2.0 "
              "(investigacion academica; e_2024200534A@uncp.edu.pe)")

DIR_CRUDOS = Path("datos_crudos")
DIR_JSON = DIR_CRUDOS / "api_bm"
LOG = Path("log_ejecucion.txt")
TZ = ZoneInfo("America/Lima")

sesion = requests.Session()
sesion.headers.update({"User-Agent": USER_AGENT})


def registrar(texto: str) -> None:
    """Escribe en consola y AÑADE al log de ejecución (compartido por 01 y 02)."""
    linea = f"[{dt.datetime.now(TZ):%Y-%m-%d %H:%M:%S %Z}] [01_api] {texto}"
    print(linea)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(linea + "\n")


# ---------------------------------------------------------------------------
# 2. Ética de acceso: robots.txt con el mismo criterio conservador del diagnóstico
# ---------------------------------------------------------------------------
def acceso_permitido(url: str) -> bool:
    """200 -> aplica reglas | 404 -> sin reglas | 401/403/5xx/sin respuesta -> bloquear."""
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
        return rp.can_fetch(USER_AGENT, url)
    return False


# ---------------------------------------------------------------------------
# 3. Solicitud con reintentos (solo ante errores transitorios: 429, 5xx, red)
# ---------------------------------------------------------------------------
def get_json(url: str, params: dict):
    for intento in range(1, REINTENTOS + 1):
        try:
            r = sesion.get(url, params=params, timeout=TIMEOUT_SEG)
            registrar(f"GET {r.url} | HTTP {r.status_code} | {len(r.content):,} bytes | intento {intento}")
            if r.status_code == 429 or r.status_code >= 500:
                raise requests.exceptions.HTTPError(f"HTTP {r.status_code} transitorio")
            r.raise_for_status()  # 4xx no transitorio: no se reintenta
            return r
        except requests.exceptions.HTTPError as e:
            if r is not None and 400 <= r.status_code < 500 and r.status_code != 429:
                registrar(f"   error no recuperable: {e}")
                return None
            registrar(f"   {e}; reintento tras {PAUSA_SEG * intento:.1f} s")
        except requests.exceptions.RequestException as e:
            r = None
            registrar(f"   {type(e).__name__}: {e}; reintento tras {PAUSA_SEG * intento:.1f} s")
        finally:
            time.sleep(PAUSA_SEG * intento)  # pausa creciente entre intentos
    registrar("   agotados los reintentos")
    return None


def extraer_indicador(pais: str, codigo: str) -> list[dict]:
    """Descarga todas las páginas de un indicador, guarda cada JSON crudo y devuelve las filas."""
    url = URL_BASE.format(pais=pais, codigo=codigo)
    params = {"format": "json", "per_page": 1000, "page": 1,
              "date": f"{FECHA_INICIO[:4]}:{FECHA_CORTE[:4]}"}
    filas, paginas = [], 1
    while params["page"] <= paginas:
        r = get_json(url, params)
        if r is None:
            return []
        # Evidencia primaria: el JSON tal como lo devolvió la API
        (DIR_JSON / f"{pais}_{codigo}_p{params['page']}.json").write_bytes(r.content)
        datos = r.json()
        # La API responde [metadatos, datos]; un error llega como [{"message": ...}]
        if not isinstance(datos, list) or len(datos) < 2 or datos[1] is None:
            registrar(f"   {pais} {codigo}: respuesta sin datos -> {json.dumps(datos)[:200]}")
            return []
        paginas = int(datos[0].get("pages", 1))
        for x in datos[1]:
            filas.append({
                "pais": x.get("countryiso3code") or pais,
                "indicador": x["indicator"]["id"],
                "indicador_nombre": x["indicator"]["value"],
                "anio": x.get("date"),
                "valor": x.get("value"),            # se conserva None si la API no tiene dato
                "unidad": x.get("unit"),
                "ultima_actualizacion": datos[0].get("lastupdated"),
            })
        params["page"] += 1
    return filas


# ---------------------------------------------------------------------------
# 4. Ejecución
# ---------------------------------------------------------------------------
def main() -> None:
    DIR_JSON.mkdir(parents=True, exist_ok=True)
    registrar(f"INICIO | FECHA_INICIO={FECHA_INICIO} | FECHA_CORTE={FECHA_CORTE}")
    if not acceso_permitido(URL_BASE.format(pais="PER", codigo="NY.GDP.MKTP.KD.ZG")):
        registrar("Acceso no permitido por la política de robots: se detiene la extracción.")
        return

    todas = []
    for pais, codigo, corto, desc in INDICADORES:
        filas = extraer_indicador(pais, codigo)
        con_valor = sum(f["valor"] is not None for f in filas)
        registrar(f"{pais} {codigo} ({corto}): {len(filas)} filas, {con_valor} con valor")
        if con_valor == 0:
            registrar(f"   ADVERTENCIA: {codigo} sin datos; no se usará en el análisis")
        todas.extend(filas)

    crudo = pd.DataFrame(todas)
    salida = DIR_CRUDOS / f"datos_crudos_{CODIGO_MATRICULA}_api.csv"
    crudo.to_csv(salida, index=False, encoding="utf-8")
    registrar(f"FIN | {len(crudo)} filas guardadas en {salida}")


if __name__ == "__main__":
    main()
