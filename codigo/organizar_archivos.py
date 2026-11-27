# Autor: TORRES CONDOR GERALD LUIS
# Código de matrícula: 2024200534A
# Tema 53 (Unidad II): Asociaciones público-privadas adjudicadas en el Perú: monto, plazo y sector
# Fecha de extracción: 2026-11-27
"""
organizar_archivos.py — ordena los archivos del proyecto en la estructura de la Carpeta N.º 3
y comprueba que no falte ningún entregable de la consigna (numerales 2.4.2 y 2.5).

Uso (desde la raíz del repositorio):
    python codigo/organizar_archivos.py            # SIMULACIÓN: solo muestra qué haría
    python codigo/organizar_archivos.py --aplicar  # mueve los archivos

Reglas de seguridad:
  - Por defecto no mueve nada (modo simulación).
  - Nunca sobrescribe: si el destino ya existe, no mueve y lo informa.
  - Nunca borra archivos ni modifica su contenido (los datos crudos quedan intactos).
  - Registra cada movimiento en logs/organizacion_AAAAMMDD_HHMMSS.txt.
"""

import argparse
import datetime as dt
import fnmatch
import hashlib
import shutil
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(".").resolve()
TZ = ZoneInfo("America/Lima")
CODIGO = "2024200534A"

# ---------------------------------------------------------------------------
# 1. Reglas: (carpeta de origen, patrón de nombre) -> carpeta de destino
#    Se aplican en orden; la primera regla que coincide decide el destino.
# ---------------------------------------------------------------------------
REGLAS = [
    # Scripts
    (".", "0[0-4]_*.py", "codigo"),
    (".", "organizar_archivos.py", "codigo"),
    # Datos crudos: tal como salen de la fuente
    (".", f"datos_crudos_{CODIGO}_*.csv", "datos_crudos"),
    (".", "*.dta", "datos_crudos"),
    (".", "ppi_etiquetas.json", "datos_crudos"),
    (".", "robots_*.txt", "datos_crudos"),
    (".", "bm_*.json", "datos_crudos"),
    (".", "indice_contratos*.pdf", "datos_crudos"),
    # Datos procesados: SOLO los archivos que genera 03_limpieza_datos.py
    (".", f"datos_procesados_{CODIGO}*.csv", "datos_procesados"),
    # Salidas diagnósticas del script 00 que quedaron en datos_procesados/ en versiones anteriores
    ("datos_procesados", "ppi_peru_*.csv", "salidas/diagnostico"),
    (".", "ppi_peru_*.csv", "salidas/diagnostico"),
    # Tablas, figuras y hash generados por 03 y 04
    (".", "tabla*.csv", "salidas"),
    (".", "tabla*.tex", "salidas"),
    (".", "figura*.png", "salidas"),
    (".", "hash_sha256.txt", "salidas"),
    # Logs archivados (log_ejecucion.txt y log_verificacion.txt se quedan en la raíz)
    (".", "log_verificacion_*.txt", "logs"),
    # Artículo
    (".", "main.tex", "articulo"),
    (".", "referencias.bib", "articulo"),
]

# Archivos que la consigna exige y su ubicación esperada
EXIGIDOS = [
    "codigo/01_extraccion_api.py", "codigo/02_scraping_web.py",
    "codigo/03_limpieza_datos.py", "codigo/04_analisis.py",
    f"datos_crudos/datos_crudos_{CODIGO}_api.csv", f"datos_crudos/datos_crudos_{CODIGO}_ppi.csv",
    f"datos_procesados/datos_procesados_{CODIGO}.csv",
    "salidas/tabla6_regresiones.csv", "salidas/figura1_serie_anual.png", "salidas/hash_sha256.txt",
    "diccionario_variables.md", "README.md", "requirements.txt", ".env.example",
    "log_ejecucion.txt", "incidencias_fuente.md",
]

# Entradas mínimas del .gitignore (secretos, temporales y el .dta, que 02 regenera)
GITIGNORE = [
    ".env", "*.env.local", "__pycache__/", ".ipynb_checkpoints/", "sample_data/",
    "datos_crudos/*.dta", "*.aux", "*.log", "*.bbl", "*.bcf", "*.blg", "*.run.xml", "*.out",
]
# El patrón *.log del artículo no afecta a log_ejecucion.txt (extensión .txt).


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def destino_de(archivo: Path):
    """Devuelve la carpeta de destino de un archivo según la primera regla que coincide."""
    carpeta = archivo.parent.relative_to(RAIZ).as_posix() or "."
    for origen, patron, dest in REGLAS:
        if carpeta == origen and fnmatch.fnmatch(archivo.name, patron) and carpeta != dest:
            return RAIZ / dest
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Organiza la Carpeta N.º 3")
    parser.add_argument("--aplicar", action="store_true", help="mover de verdad (por defecto solo simula)")
    args = parser.parse_args()
    modo = "APLICAR" if args.aplicar else "SIMULACIÓN"

    if not (RAIZ / ".git").exists():
        print(f"ADVERTENCIA: {RAIZ} no contiene .git. Ejecuta el script desde la raíz del repositorio.")
        if args.aplicar:
            print("Se cancela --aplicar para no reorganizar una carpeta equivocada. No se movió nada.")
            return

    lineas = [f"Organización del proyecto - {dt.datetime.now(TZ):%Y-%m-%d %H:%M:%S %Z} - modo {modo}",
              f"Raíz: {RAIZ}"]

    # Solo se revisan la raíz y datos_procesados/ (donde quedaron salidas mal ubicadas)
    candidatos = [p for p in RAIZ.iterdir() if p.is_file()]
    if (RAIZ / "datos_procesados").is_dir():
        candidatos += [p for p in (RAIZ / "datos_procesados").iterdir() if p.is_file()]

    movidos, omitidos = 0, 0
    for archivo in sorted(candidatos):
        dest_dir = destino_de(archivo)
        if dest_dir is None:
            continue
        destino = dest_dir / archivo.name
        rel_o, rel_d = archivo.relative_to(RAIZ), destino.relative_to(RAIZ)
        if destino.exists():
            igual = sha256(destino) == sha256(archivo)
            lineas.append(f"OMITIDO  {rel_o} -> {rel_d}: el destino ya existe "
                          f"({'contenido idéntico' if igual else 'CONTENIDO DISTINTO: revisar a mano'})")
            omitidos += 1
            continue
        lineas.append(f"{'MOVIDO ' if args.aplicar else 'MOVERÍA'}  {rel_o} -> {rel_d}")
        if args.aplicar:
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(archivo), str(destino))  # mover no altera el contenido
        movidos += 1

    # .gitignore: se añaden solo las líneas que falten (nunca se borra nada)
    gi = RAIZ / ".gitignore"
    actuales = gi.read_text(encoding="utf-8").splitlines() if gi.exists() else []
    faltan = [l for l in GITIGNORE if l not in actuales]
    if faltan:
        lineas.append(f"{'AÑADIDO' if args.aplicar else 'AÑADIRÍA'} a .gitignore: {', '.join(faltan)}")
        if args.aplicar:
            with gi.open("a", encoding="utf-8") as f:
                f.write(("\n" if actuales and actuales[-1] != "" else "") + "\n".join(faltan) + "\n")

    # Lista de verificación de la consigna
    lineas.append("--- Entregables exigidos ---")
    for rel in EXIGIDOS:
        ok = (RAIZ / rel).exists() or (not args.aplicar and any(
            destino_de(p) is not None and (destino_de(p) / p.name).relative_to(RAIZ).as_posix() == rel
            for p in candidatos))
        lineas.append(f"[{'OK' if ok else 'FALTA'}] {rel}")

    # Hash del procesado, para cotejarlo con el declarado en el README
    proc = RAIZ / "datos_procesados" / f"datos_procesados_{CODIGO}.csv"
    if proc.exists():
        h = sha256(proc)
        readme = RAIZ / "README.md"
        if readme.exists():
            estado = "sí" if h in readme.read_text(encoding="utf-8") else "NO: revisar el hash declarado"
        else:
            estado = "README no encontrado en esta carpeta"
        lineas.append(f"SHA-256 base A: {h} | coincide con README: {estado}")

    # Archivos fuera de lugar que ninguna regla reconoce (para revisión manual)
    conocidos = {"README.md", "diccionario_variables.md", "requirements.txt", ".env.example",
                 "log_ejecucion.txt", "log_verificacion.txt", "incidencias_fuente.md", ".gitignore"}
    sueltos = [p.name for p in RAIZ.iterdir() if p.is_file() and p.name not in conocidos and destino_de(p) is None]
    if sueltos:
        lineas.append(f"Archivos sueltos en la raíz sin regla (revisar): {sueltos}")

    lineas.append(f"Resumen: {movidos} {'movidos' if args.aplicar else 'por mover'}, {omitidos} omitidos")
    print("\n".join(lineas))

    if args.aplicar:
        (RAIZ / "logs").mkdir(exist_ok=True)
        reg = RAIZ / "logs" / f"organizacion_{dt.datetime.now(TZ):%Y%m%d_%H%M%S}.txt"
        reg.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        print(f"Registro guardado en {reg.relative_to(RAIZ)}")
    else:
        print("\nModo simulación: no se movió nada. Para aplicar: python codigo/organizar_archivos.py --aplicar")


if __name__ == "__main__":
    main()
