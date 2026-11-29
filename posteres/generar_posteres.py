# -*- coding: utf-8 -*-
"""
generar_posteres.py
Genera los 20 pósteres en español (A3 vertical) a partir de:
  - contenidos.py      : textos de cada póster (verificados con el resumen publicado)
  - referencias.bib    : metadatos bibliográficos (autores, revista, DOI)
Salida:
  tex/POSTER (N) - Autor_Año.tex   -> Carpeta N.º 2 (plantillas/fuentes)
  pdf/POSTER (N) - Autor_Año.pdf   -> Carpeta N.º 1
Requiere pdflatex con tcolorbox, qrcode y helvet.
Autor: Gerald Luis Torres Condor (código 2024200534A)
"""
import re, subprocess, shutil, sys
from pathlib import Path
from contenidos import POSTERES

BASE = Path(__file__).resolve().parent
TEX, PDF, TMP = BASE / "tex", BASE / "pdf", BASE / "_build"
for d in (TEX, PDF, TMP):
    d.mkdir(exist_ok=True)

ELABORADOR = "Gerald Luis Torres Condor"
CURSO = "Finanzas I (055D) · Facultad de Economía · Universidad Nacional del Centro del Perú"
INVESTIGACION = "Asociaciones público-privadas adjudicadas en el Perú: monto, plazo y sector (2000–2025)"

# ---------------------------------------------------------------- BibTeX
def leer_bib(ruta):
    texto = Path(ruta).read_text(encoding="utf-8")
    entradas = {}
    for bloque in re.split(r"\n(?=@)", texto):
        m = re.match(r"\s*@\w+\{([^,]+),", bloque)
        if not m:
            continue
        campos = dict(re.findall(r"(\w+)\s*=\s*\{(.*)\}\s*,?\s*\n", bloque))
        entradas[m.group(1).strip()] = campos
    return entradas

def limpiar(s):
    s = s.replace("``", "“").replace("''", "”").replace("\\&", "&")
    return re.sub(r"[{}]", "", s).strip()

def iniciales(nombres):
    out = []
    for parte in nombres.split():
        if parte.endswith(".") and len(parte) <= 3:
            out.append(parte)
        else:
            out.append("-".join(p[0] + "." for p in parte.split("-")))
    return " ".join(out)

def autores_apa(campo):
    lista = []
    for a in campo.split(" and "):
        ap, _, no = a.partition(",")
        lista.append(f"{ap.strip()}, {iniciales(no.strip())}")
    if len(lista) == 1:
        return lista[0]
    return ", ".join(lista[:-1]) + ", & " + lista[-1]

def autores_cortos(campo):
    a = [x.partition(",")[0].strip() for x in campo.split(" and ")]
    nombres = [x.partition(",")[2].strip() + " " + x.partition(",")[0].strip() for x in campo.split(" and ")]
    return a, ", ".join(nombres)

def esc(s):
    rep = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
           "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "{": r"\{", "}": r"\}"}
    return "".join(rep.get(c, c) for c in s)

def apa(e):
    t = limpiar(e["title"])
    vol = e.get("volume", "")
    num = f"({e['number']})" if e.get("number") else ""
    pag = e.get("pages", "").replace("--", "–")
    return (esc(autores_apa(limpiar(e["author"]))) + f" ({e['year']}). " + esc(t) + ". "
            + r"\textit{" + esc(limpiar(e["journal"])) + "}, "
            + r"\textit{" + vol + "}" + num + ", " + pag + ". "
            + r"\url{https://doi.org/" + e["doi"] + "}")

# ---------------------------------------------------------------- Plantilla
PLANTILLA = r"""% Póster en español N.º <<N>> — generado por generar_posteres.py
% Elaborado por: <<ELAB>> · Compilar con pdflatex
\documentclass[11pt]{article}
\usepackage[a3paper,margin=0mm]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage[scaled=0.95]{helvet}
\renewcommand{\familydefault}{\sfdefault}
\usepackage{xcolor,tikz,qrcode,enumitem,ragged2e}
\usepackage[hidelinks]{hyperref}
\usepackage[most]{tcolorbox}
\urlstyle{same}
\definecolor{acento}{HTML}{0B6E78}
\definecolor{oscuro}{HTML}{0A2E36}
\definecolor{claro}{HTML}{F4F5F7}
\definecolor{dorado}{HTML}{C9A227}
\pagestyle{empty}
\setlength{\parindent}{0pt}
\hyphenpenalty=10000 \exhyphenpenalty=10000 % sin guiones de partición (no hay patrones en español instalados)
\tcbset{caja/.style={enhanced, colback=white, colframe=acento, boxrule=0.6mm, arc=2mm,
  left=4mm, right=4mm, top=3mm, bottom=3mm, fonttitle=\bfseries\Large, coltitle=white,
  colbacktitle=acento, attach boxed title to top left={xshift=4mm, yshift=-3mm},
  boxed title style={arc=1mm, boxrule=0pt}, before skip=8mm, after skip=0mm,
  fontupper=\fontsize{16}{20.5}\selectfont\RaggedRight}}
\setlist[itemize]{leftmargin=6mm, itemsep=1.5mm, topsep=1mm, label={\color{acento}\rule[0.4mm]{2.4mm}{2.4mm}}}
\begin{document}
\pagecolor{claro}
% ---------------- ENCABEZADO
\begin{tikzpicture}[remember picture, overlay]
  \fill[oscuro] (current page.north west) rectangle ([yshift=-98mm]current page.north east);
  \fill[dorado] ([yshift=-98mm]current page.north west) rectangle ([yshift=-100mm]current page.north east);
  \node[anchor=north west, text=white!80!acento, font=\bfseries\large] at ([xshift=16mm,yshift=-10mm]current page.north west)
    {PÓSTER N.º <<N>> \quad·\quad ANTECEDENTE DE INVESTIGACIÓN};
  \node[anchor=north east, text=white!80!acento, font=\large] at ([xshift=-16mm,yshift=-10mm]current page.north east)
    {<<REVISTA>> (<<ANIO>>)};
  \node[anchor=north west, text width=265mm, text=white, font=\bfseries\fontsize{30}{35}\selectfont, align=left]
    at ([xshift=16mm,yshift=-20mm]current page.north west) {<<TITULO_ES>>};
\end{tikzpicture}
\vspace*{0mm}
\begin{tikzpicture}[remember picture, overlay]
  \node[anchor=south west, text width=265mm, align=left] at ([xshift=16mm,yshift=-95mm]current page.north west) {%
    {\color{white!75!acento}\itshape\fontsize{14}{17}\selectfont Título original: <<TITULO_EN>>}\\[2.5mm]
    {\color{white}\bfseries\fontsize{15}{18}\selectfont Autores: <<AUTORES>>}};
\end{tikzpicture}
\vspace*{102mm}

\begin{minipage}[t]{\paperwidth}\centering
\begin{minipage}[t]{265mm}
% ---------------- FICHA
\begin{tcolorbox}[enhanced, colback=acento!10, colframe=acento!10, arc=2mm, left=3mm, right=3mm, top=2.5mm, bottom=2.5mm, before skip=0mm]
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}cccc}
<<FICHA>>
\end{tabular*}
\end{tcolorbox}
\begin{minipage}[t]{129mm}\vspace{0pt}
\begin{tcolorbox}[caja, title=Contexto]<<CONTEXTO>>\end{tcolorbox}
\begin{tcolorbox}[caja, title=Problema]<<PROBLEMA>>\end{tcolorbox}
\begin{tcolorbox}[caja, title=Objetivo]<<OBJETIVO>>\end{tcolorbox}
\begin{tcolorbox}[caja, title=Metodología]<<METODOLOGIA>>\end{tcolorbox}
\end{minipage}\hfill
\begin{minipage}[t]{129mm}\vspace{0pt}
\begin{tcolorbox}[caja, title=Resultados principales]\begin{itemize}<<RESULTADOS>>\end{itemize}\end{tcolorbox}
\begin{tcolorbox}[caja, title=Conclusiones]<<CONCLUSIONES>>\end{tcolorbox}
\begin{tcolorbox}[caja, colframe=dorado, colbacktitle=dorado, colback=dorado!8, title=Relación con nuestra investigación]<<RELACION>>\end{tcolorbox}
\end{minipage}
\end{minipage}
\end{minipage}

% ---------------- PIE: FUENTE + QR
\begin{tikzpicture}[remember picture, overlay]
  \fill[oscuro] (current page.south west) rectangle ([yshift=58mm]current page.south east);
  \node[anchor=south west, text width=220mm, align=left, text=white] at ([xshift=16mm,yshift=8mm]current page.south west) {%
    {\color{dorado}\bfseries\large Fuente (APA 7)}\\[1.5mm]
    {\fontsize{12}{15}\selectfont <<APA>>}\\[4mm]
    {\fontsize{12}{15}\selectfont\bfseries Elaborado por: <<ELAB>>}\\[0.8mm]
    {\fontsize{11}{13.5}\selectfont <<CURSO>>}\\[0.8mm]
    {\fontsize{11}{13.5}\selectfont\itshape Investigación: <<INVEST>>}};
  \node[anchor=south east, fill=white, inner sep=2.5mm, rounded corners=1mm] (qr) at ([xshift=-16mm,yshift=10mm]current page.south east)
    {\qrcode[height=32mm]{https://doi.org/<<DOI>>}};
  \node[anchor=south, text=white, font=\small] at ([yshift=1mm]qr.north) {Escanee: DOI del artículo};
\end{tikzpicture}
\end{document}
"""

def ficha_tex(ficha):
    cab = " & ".join(r"{\color{acento}\bfseries\normalsize " + esc(k.upper()) + "}" for k, _ in ficha)
    val = " & ".join(r"{\bfseries\fontsize{16}{19}\selectfont " + esc(v) + "}" for _, v in ficha)
    return cab + r" \\[1mm]" + "\n" + val + r" \\"

def construir(p, bib):
    e = bib[p["clave"]]
    apellidos, nombres = autores_cortos(limpiar(e["author"]))
    etiqueta = apellidos[0].split()[0] + ("_et_al" if len(apellidos) > 2 else
               ("_" + apellidos[1].split()[0] if len(apellidos) == 2 else "")) + "_" + e["year"]
    reemplazos = {
        "<<N>>": str(p["n"]), "<<ELAB>>": ELABORADOR, "<<CURSO>>": esc(CURSO), "<<INVEST>>": esc(INVESTIGACION),
        "<<REVISTA>>": esc(limpiar(e["journal"])), "<<ANIO>>": e["year"],
        "<<TITULO_ES>>": esc(p["titulo_es"]), "<<TITULO_EN>>": esc(limpiar(e["title"])),
        "<<AUTORES>>": esc(nombres), "<<FICHA>>": ficha_tex(p["ficha"]),
        "<<CONTEXTO>>": esc(p["contexto"]), "<<PROBLEMA>>": esc(p["problema"]),
        "<<OBJETIVO>>": esc(p["objetivo"]), "<<METODOLOGIA>>": esc(p["metodologia"]),
        "<<RESULTADOS>>": "\n".join(r"\item " + esc(r) for r in p["resultados"]),
        "<<CONCLUSIONES>>": esc(p["conclusiones"]), "<<RELACION>>": esc(p["relacion"]),
        "<<APA>>": apa(e), "<<DOI>>": e["doi"],
    }
    tex = PLANTILLA
    for k, v in reemplazos.items():
        tex = tex.replace(k, v)
    return f"POSTER ({p['n']:02d}) - {etiqueta}", tex

def compilar(nombre, tex):
    (TEX / f"{nombre}.tex").write_text(tex, encoding="utf-8")
    tmp = TMP / "poster.tex"
    tmp.write_text(tex, encoding="utf-8")
    for _ in range(2):  # dos pasadas: tikz 'remember picture' necesita la segunda
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "poster.tex"],
                           cwd=TMP, capture_output=True, text=True, errors="ignore")
    log = (TMP / "poster.log").read_text(errors="ignore")
    paginas = re.search(r"Output written on .*?\((\d+) page", log)
    if r.returncode != 0 or not paginas:
        print("ERROR", nombre); print(r.stdout[-2500:]); return False
    shutil.copy(TMP / "poster.pdf", PDF / f"{nombre}.pdf")
    aviso = "  <-- REVISAR: más de 1 página" if paginas.group(1) != "1" else ""
    print(f"OK  {nombre}.pdf  ({paginas.group(1)} pág.){aviso}")
    return paginas.group(1) == "1"

if __name__ == "__main__":
    bib = leer_bib(BASE / "referencias.bib")
    solo = [int(x) for x in sys.argv[1:]]
    ok = 0
    for i, p in enumerate(POSTERES, start=1):   # numeración consecutiva 1-20
        p["ref_original"] = p["n"]; p["n"] = i
        if solo and p["n"] not in solo:
            continue
        ok += compilar(*construir(p, bib))
    print(f"\n{ok} pósteres compilados en una página.")
