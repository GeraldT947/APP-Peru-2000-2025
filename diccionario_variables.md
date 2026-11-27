# Diccionario de variables

Base A: `datos_procesados_2024200534A.csv` (147 filas x 31 columnas). Base B: `datos_procesados_2024200534A_anual.csv` (25 filas x 10 columnas).
Periodo: 2000-01-01 a 2024-12-31. Fecha de extracción: 2026-11-27.

| Variable | Definición | Unidad | Frecuencia | Fuente y endpoint |
|---|---|---|---|---|
| id_proyecto | Identificador del proyecto en la PPI (ID) | código | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| nombre_proyecto | Nombre del proyecto (name) | texto | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| anio_cierre | Año de cierre financiero (FCY), aproximación al año de adjudicación | año | anual | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| sector / subsector / segmento | Sector primario, subsector y segmento (sector, ssector, Segment) | categoría | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| tipo_ppi / subtipo_ppi | Tipo y subtipo de participación privada (type, stype) | categoría | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| estado | Estado del proyecto (status_n) | categoría | a 2024 | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| nivel_gobierno | Gobierno que otorga el contrato (GGC; 'Federal' = nacional) | categoría | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| iniciativa_privada | Propuesta no solicitada (UP) | Yes/No | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| criterio_adjudicacion / metodo_adjudicacion | Criterio de la oferta (bid_crit) y método (CAM) | categoría | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| plazo_anios | Plazo del contrato (period) | años | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| num_ofertas | Número de ofertas (numberb) | número | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| pct_privado | Propiedad privada (private) | % | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| monto_cierre_usd_mm | Inversión total del año de cierre, IY == FCY (investment) | millones USD corrientes | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| monto_cierre_usd2024_mm | monto_cierre deflactado con IPC de EE. UU. | millones USD de 2024 | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) + Banco Mundial, WDI vía API (https://api.worldbank.org/v2/country/USA/indicator/FP.CPI.TOTL) |
| monto_total_usd_mm / monto_total_usd2024_mm | Suma de todos los tramos de inversión (todos los IY) | millones USD corrientes / de 2024 | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| n_tramos | Número de años de inversión registrados | número | único | Banco Mundial, PPI Database 2024 (https://www.worldbank.org/content/dam/PPI/documents/2024-PPI-Full-DTA.dta) |
| ln_monto_real | Logaritmo natural de monto_cierre_usd2024_mm | log | único | calculado |
| cancelado / generacion_electrica / atipico_monto | Indicadores 0/1: cancelado; segmento de generación; atípico Tukey | 0/1 | único | calculado |
| crec_pbi | Crecimiento del PBI real del Perú en el año de cierre | % anual | anual | Banco Mundial, WDI vía API (https://api.worldbank.org/v2/country/PER/indicator/NY.GDP.MKTP.KD.ZG) |
| inflacion | Inflación (IPC) del Perú | % anual | anual | Banco Mundial, WDI vía API (https://api.worldbank.org/v2/country/PER/indicator/FP.CPI.TOTL.ZG) |
| tipo_cambio | Tipo de cambio oficial, promedio del año | PEN por USD | anual | Banco Mundial, WDI vía API (https://api.worldbank.org/v2/country/PER/indicator/PA.NUS.FCRF) |
| fbkf_pbi | Formación bruta de capital fijo | % del PBI | anual | Banco Mundial, WDI vía API (https://api.worldbank.org/v2/country/PER/indicator/NE.GDI.FTOT.ZS) |
| pbi_usd | PBI del Perú | USD corrientes | anual | Banco Mundial, WDI vía API (https://api.worldbank.org/v2/country/PER/indicator/NY.GDP.MKTP.CD) |
| monto_pct_pbi | monto_cierre_usd_mm x 1e6 / pbi_usd x 100 | % del PBI | único | calculado |
| n_app / monto_usd2024_mm / plazo_medio (base B) | APP cerradas, APP con monto informado, monto real (suma de las informadas) y plazo medio por año | número / millones USD 2024 / años | anual | calculado desde la base A |
