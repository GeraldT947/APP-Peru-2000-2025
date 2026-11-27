# Asociaciones público-privadas adjudicadas en el Perú: monto, plazo y sector (2000–2024)

| Campo | Detalle |
|---|---|
| Autor | TORRES CONDOR GERALD LUIS |
| Código de matrícula | 2024200534A |
| Curso | Finanzas I (055D), Facultad de Economía, UNCP, 2026-II |
| Tema del temario | N.º 53 (Unidad II) |
| Periodo | `FECHA_INICIO = 2000-01-01`, `FECHA_CORTE = 2024-12-31` |
| Fecha de extracción | 2026-11-27 |
| Repositorio | [COMPLETAR: https://github.com/USUARIO/app-peru-2000-2025] |

## Pregunta de investigación

¿Qué características sectoriales, contractuales y temporales están asociadas con el monto de
inversión comprometido en las APP adjudicadas en el Perú? Los resultados son asociaciones
condicionales, no efectos causales.

## Fuentes y endpoints

| Vía | Fuente | Endpoint o URL | Clave |
|---|---|---|---|
| API (`01_extraccion_api.py`) | Banco Mundial, World Development Indicators | `https://api.worldbank.org/v2/country/{PER,USA}/indicator/{código}?format=json&date=2000:2024` | No requiere |
| Descarga programática (`02_scraping_web.py`) | Banco Mundial, Private Participation in Infrastructure (PPI) Database 2024 | `https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta` | No requiere |

Indicadores de la API: `NY.GDP.MKTP.KD.ZG`, `FP.CPI.TOTL.ZG`, `PA.NUS.FCRF`, `NE.GDI.FTOT.ZS`,
`NY.GDP.MKTP.CD` (Perú) y `FP.CPI.TOTL` (EE. UU., deflactor).
Llave de unión: año de cierre financiero del proyecto (`FCY`) = año del indicador.
Fuentes evaluadas y descartadas: ver `incidencias_fuente.md`.

## Orden de ejecución

Desde la raíz del repositorio (rutas relativas):

```bash
pip install -r requirements.txt
python codigo/00_verificacion_fuentes.py   # diagnóstico (opcional; genera log_verificacion.txt)
python codigo/01_extraccion_api.py         # -> datos_crudos/datos_crudos_2024200534A_api.csv
python codigo/02_scraping_web.py           # -> datos_crudos/ppi_full_2024.dta y datos_crudos_2024200534A_ppi.csv
python codigo/03_limpieza_datos.py         # -> datos_procesados/ y diccionario_variables.md
python codigo/04_analisis.py               # -> salidas/ (tablas 1-7, figuras 1-3)
```

Cada script añade sus eventos a `log_ejecucion.txt`: fecha y hora (America/Lima), URL,
código HTTP, filas descargadas y hash SHA-256.

## Estructura

```
codigo/              00 a 04
datos_crudos/        archivos tal como salen de la fuente (no se editan)
datos_procesados/    datos_procesados_2024200534A.csv (base A, 147 APP)
                     datos_procesados_2024200534A_anual.csv (base B, 2000-2024)
salidas/             tablas (.csv, .tex), figuras (.png), hash_sha256.txt
diccionario_variables.md, log_ejecucion.txt, incidencias_fuente.md, requirements.txt, .env.example
```

## Hash SHA-256 de los archivos procesados entregados

```
7277fea4e964b4bdec356fbd314421709e546f721c5ee59d4b0be27c314cbde7  datos_procesados/datos_procesados_2024200534A.csv
9f3844c0282f7dfe3f8e9820fbfd778be0972f793c744a8a9b763b0daf442db4  datos_procesados/datos_procesados_2024200534A_anual.csv
```
[VERIFICAR tras la ejecución final en carpeta limpia; si cambian, reemplazar por los de `salidas/hash_sha256.txt`.]

Verificación: `sha256sum datos_procesados/*.csv`

## Reproducibilidad frente a fuentes vivas

Los parámetros de consulta están congelados como constantes. El Banco Mundial puede revisar sus
series: una reejecución posterior puede dar valores ligeramente distintos en la API. El hash
declarado corresponde a los archivos entregados; la fecha y hora de la extracción original
constan en `log_ejecucion.txt`. Dos descargas independientes de la PPI (27-11-2026, 13:25 y
14:27) produjeron el mismo SHA-256 (`c2d1b49b…7f428a13`).

## Entorno

- Python [COMPLETAR con `python --version`], Google Colab.
- Librerías y versiones exactas: `requirements.txt`.
- Sin aleatoriedad: no se usa semilla.

## Reglas metodológicas principales (detalle en `03_limpieza_datos.py`)

1. APP = proyectos con `PPP = "PPP Project"` en la PPI (excluye privatizaciones y centrales *merchant*).
2. Unidad de análisis: un registro por proyecto (`ID`); la PPI es un panel proyecto × año de inversión.
3. Monto comprometido: inversión del año de cierre (`IY == FCY`), deflactada a USD de 2024 con el IPC de EE. UU.
4. No se imputan faltantes; los atípicos se marcan, no se eliminan.
5. Estimación: MCO con errores HC3 y, como robustez, errores agrupados por año (CR1).

## Uso de IA

Se usó un asistente de IA para redactar y depurar el código. Todas las decisiones metodológicas
fueron revisadas, ejecutadas y verificadas por el autor, quien puede explicar cada bloque.
