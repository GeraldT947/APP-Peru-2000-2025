# Registro de incidencias de fuentes

Autor: TORRES CONDOR GERALD LUIS · Código 2024200534A · Tema 53 (Unidad II)
Evidencia primaria: `logs/log_verificacion_*.txt` (diagnóstico con `codigo/00_verificacion_fuentes.py`).
User-Agent declarado: `UNCP-Finanzas1-TorresCondor/2.0 (investigacion academica; e_2024200534A@uncp.edu.pe)`.
Pausa entre solicitudes: 1,5 s.

## 1. ProInversión (investinperu.pe): acceso bloqueado

| Campo | Detalle |
|---|---|
| URL | `https://www.investinperu.pe/robots.txt` |
| Fecha y hora | 2026-11-27 14:07:45 (America/Lima), repetido en las ejecuciones de 13:25 y 14:27 |
| Respuesta | HTTP 403, `text/html; charset=iso-8859-1`, 199 bytes |
| Interpretación | El servidor rechaza el acceso automatizado incluso al archivo robots.txt. Con el criterio conservador del estudio (el mismo de `urllib.robotparser` de Python), un 403 en robots.txt se trata como prohibición de todas las rutas. |
| Consecuencia | No se rastrea el portal. Las fichas `DatosProyecto?idAPProyecto=…` ya respondían HTTP 404 (13:25), es decir, la ruta no existe tras la reorganización del sitio. |
| Nota de transparencia | En la primera ejecución del diagnóstico (13:25), antes de adoptar el criterio conservador, se descargó una sola vez el PDF de cartera (`/wp-content/uploads/2025/03/cartera-app-y-pa-esp-2.pdf`, HTTP 200). Ese archivo no se usa en la base de datos. |
| Captura de pantalla | [ADJUNTAR captura del navegador o de la salida de Colab] |

## 2. Datos Abiertos del Perú (API CKAN): endpoint inexistente

| Campo | Detalle |
|---|---|
| URL | `https://www.datosabiertos.gob.pe/api/3/action/package_search?q=…` |
| Fecha y hora | 2026-11-27 14:07:56 y 14:07:58 (America/Lima) |
| Respuesta | HTTP 404, página HTML (22 KB). El robots.txt del portal sí responde (HTTP 200), así que el sitio está activo pero no expone la API CKAN en esa ruta. |
| Consecuencia | No se puede usar como vía API. |

## 3. Fuentes adoptadas en su lugar

| Vía | Fuente sugerida en el temario | Fuente usada | Relación con el temario |
|---|---|---|---|
| API | Datos Abiertos (CKAN) + Banco Mundial PPI | API WDI del Banco Mundial | Misma institución que la vía 1 del temario |
| Scraping o descarga | ProInversión (HTML/XLSX) | Descarga programática del .dta de la PPI (Banco Mundial) | La PPI figura en la vía 1 del temario; la descarga programática está admitida en el numeral 2.4.3 |

## 4. Diferencia con la cobertura del temario

El temario indica un mínimo de 400 proyectos para 2000–2025. La PPI registra 147 APP del Perú
con cierre financiero entre 2000 y 2024, que es su población completa, no una muestra.
ProInversión informa 144 APP adjudicadas entre 2002 y 2025. Se trabaja con la población completa
(base A) y con una serie anual de 25 periodos (base B, cláusula anual del numeral 2.4.1).

## 5. Comunicación con el docente

Las incidencias se detectaron el 27-11-2026, después de vencido el plazo de cinco días del
numeral 2.4.3 para pedir la sustitución de fuente. No se presentó una solicitud formal de
sustitución. Las vías usadas (API del Banco Mundial y descarga programática de la PPI) cumplen
el requisito del numeral 2.4.1 con fuentes oficiales: el Banco Mundial figura entre las API
sugeridas de la consigna y la PPI figura en la vía 1 del temario. Este registro y la sección de
limitaciones del artículo documentan la incidencia de forma transparente.
