#!/usr/bin/env python3
"""
Build the publication-grade XeLaTeX Typeset Edition (with Inline Figures 1-5 &
Tables 1-5) and synchronized web JSON for:
  Seizure Transcriptomics Workbench (Matthew S. Yorek, M.S., 10 December 2026)

Inputs:
  manuscript/seizure_manuscript.json
  docs/assets/figures/Figure_{1..5}_*.png

Outputs:
  manuscript/seizure_typeset.tex
  docs/assets/Seizure_Transcriptomics_Workbench_Typeset_Inline_Figures_Yorek.pdf
  docs/assets/data/seizure_inline_manuscript.json
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANUSCRIPT_JSON = ROOT / "manuscript" / "seizure_manuscript.json"
OUT_TEX = ROOT / "manuscript" / "seizure_typeset.tex"
OUT_PDF = ROOT / "docs" / "assets" / "Seizure_Transcriptomics_Workbench_Typeset_Inline_Figures_Yorek.pdf"
OUT_WEB_JSON = ROOT / "docs" / "assets" / "data" / "seizure_inline_manuscript.json"


def escape_latex_plain(s: str) -> str:
    """Escape LaTeX special characters on plain text before semantic formatting."""
    # Order matters: backslash first
    repl = [
        ("\\", r"\textbackslash{}"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("$", r"\$"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("^", r"\textasciicircum{}"),
        ("~", r"\textasciitilde{}"),
    ]
    for k, v in repl:
        s = s.replace(k, v)
    return s


def format_math_and_symbols_tex(s: str, link_citations: bool = True, link_refs_figs: bool = True) -> str:
    """Escape plain text and apply crisp mathematical, typographic, and link formatting."""
    # First protect inline hyperlinks we want to inject for Declarations/Availability
    placeholders = {}

    def put_ph(val: str) -> str:
        key = f"ZZZPH{len(placeholders)}ZZZ"
        placeholders[key] = val
        return key

    # Special inline equations from Methods -> Bayesian effect forecasting (verbatim math!)
    # Display the two core Bayesian model formulations cleanly while keeping every word verbatim.
    eq_p1 = "y | β, τ ∼ N(Xβ, V + τ²K), with β ∼ N(m, B) and τ ∼ HalfNormal(0.5)"
    if eq_p1 in s:
        s = s.replace(
            eq_p1,
            put_ph(
                r"$\mathbf{y} \mid \boldsymbol{\beta}, \tau \sim \mathcal{N}(\mathbf{X}\boldsymbol{\beta},\, \mathbf{V} + \tau^2 \mathbf{K})$, "
                r"with $\boldsymbol{\beta} \sim \mathcal{N}(\mathbf{m}, \mathbf{B})$ and "
                r"$\tau \sim \mathrm{HalfNormal}(0.5)$"
            ),
        )

    eq_p6a = "S = V + τ²K"
    if eq_p6a in s:
        s = s.replace(eq_p6a, put_ph(r"$\mathbf{S} = \mathbf{V} + \tau^2 \mathbf{K}$"))

    eq_p6b = "C = (B⁻¹ + XᵀS⁻¹X)⁻¹"
    if eq_p6b in s:
        s = s.replace(eq_p6b, put_ph(r"$\mathbf{C} = (\mathbf{B}^{-1} + \mathbf{X}^\top \mathbf{S}^{-1} \mathbf{X})^{-1}$"))

    eq_p6c = "a = C(B⁻¹m + XᵀS⁻¹y)"
    if eq_p6c in s:
        s = s.replace(eq_p6c, put_ph(r"$\mathbf{a} = \mathbf{C}(\mathbf{B}^{-1}\mathbf{m} + \mathbf{X}^\top \mathbf{S}^{-1}\mathbf{y})$"))

    # Additional math tokens
    math_tokens = [
        ("Normal(0, 1²)", r"$\mathcal{N}(0, 1^2)$"),
        ("N(0, 1²)", r"$\mathcal{N}(0, 1^2)$"),
        ("0.5²", r"$0.5^2$"),
        ("SE²", r"$\mathrm{SE}^2$"),
        ("10⁻⁶", r"$10^{-6}$"),
        ("10⁻⁷", r"$10^{-7}$"),
        ("max(3, p + 2)", r"$\max(3,\, p + 2)$"),
        ("−log10(source adjusted P)", r"$-\log_{10}(\text{source adjusted } P)$"),
        ("β1-integrins", r"$\beta_1$-integrins"),
        ("β1-integrin", r"$\beta_1$-integrin"),
        ("log2FC", r"$\log_2\text{FC}$"),
        ("log2 fold changes", r"$\log_2$ fold changes"),
        ("log2 fold change", r"$\log_2$ fold change"),
        ("log2 scale", r"$\log_2$ scale"),
        ("NeuN+", r"NeuN\textsuperscript{+}"),
        ("NEUN+", r"NEUN\textsuperscript{+}"),
        ("NeuN−", r"NeuN\textsuperscript{$-$}"),
        ("adjusted P < 0.05", r"adjusted $P < 0.05$"),
        ("adjusted P = 0.05", r"adjusted $P = 0.05$"),
        ("adjusted P values <0.05", r"adjusted $P$ values $< 0.05$"),
        ("P(decrease) = 1 − P(increase)", r"$P(\text{decrease}) = 1 - P(\text{increase})$"),
        ("P(direction) ≥ 0.90", r"$P(\text{direction}) \ge 0.90$"),
        ("P(increase) = 0.907", r"$P(\text{increase}) = 0.907$"),
        ("P(down)", r"$P(\text{down})$"),
        ("P(up)", r"$P(\text{up})$"),
        ("P(decrease)", r"$P(\text{decrease})$"),
        ("P(increase)", r"$P(\text{increase})$"),
        ("0.01 ≤ P < 0.05", r"$0.01 \le P < 0.05$"),
        ("0.001 ≤ P < 0.01", r"$0.001 \le P < 0.01$"),
        ("P ≥ 0.05", r"$P \ge 0.05$"),
        ("P < 0.001", r"$P < 0.001$"),
        ("P < 0.05", r"$P < 0.05$"),
        ("q = 0.217", r"$q = 0.217$"),
        ("q = 0.096", r"$q = 0.096$"),
        ("q = 0.0855", r"$q = 0.0855$"),
        ("q = 0.087", r"$q = 0.087$"),
        ("q = 0.101", r"$q = 0.101$"),
        ("q = 0.152", r"$q = 0.152$"),
        ("q = 0.0889", r"$q = 0.0889$"),
        ("q = 0.937", r"$q = 0.937$"),
        ("|effect/statistic|", r"$|\text{effect}/\text{statistic}|$"),
    ]
    for raw_tok, tex_tok in math_tokens:
        if raw_tok in s:
            s = s.replace(raw_tok, put_ph(tex_tok))

    # Only convert ASCII "NeuN-" when NOT followed by a letter (keeps NeuN-positive / NeuN-negative intact!)
    s = re.sub(r"NeuN-(?![A-Za-z])", lambda _: put_ph(r"NeuN\textsuperscript{$-$}"), s)

    # Specific portal links inside Availability of data and materials
    avail_links = [
        ("The study portal provides", r"The \href{https://yorekms.github.io/seizure-transcriptomics-workbench/}{study portal} provides"),
        ("The GitHub project contains", r"The \href{https://github.com/yorekms/seizure-transcriptomics-workbench}{GitHub project} contains"),
        ("The Workbench v0.7.4.3 source archive includes", r"The Workbench v0.7.4.3 \href{https://drive.google.com/file/d/1tjoOVatIW09pSgyDYWGAnPHAUf2SbsX1/view}{source archive} includes"),
    ]
    for raw_a, tex_a in avail_links:
        if raw_a in s:
            s = s.replace(raw_a, put_ph(tex_a))

    # Escape plain LaTeX chars
    s = escape_latex_plain(s)

    # Unicode math symbols -> clean LaTeX math symbols
    unicode_map = {
        "τ": r"$\tau$",
        "β": r"$\beta$",
        "∼": r"$\sim$",
        "≥": r"$\ge$",
        "≤": r"$\le$",
        "±": r"$\pm$",
        "×": r"$\times$",
        "∩": r"$\cap$",
        "−": r"$-$",
        "–": "--",
        "—": "---",
        "·": r"$\cdot$",
    }
    for u, rep in unicode_map.items():
        s = s.replace(u, rep)

    # Numeric comparisons / adjusted P = ...
    s = re.sub(r"\badjusted P\b", r"adjusted $P$", s)
    s = re.sub(r"\bP values\b", r"$P$ values", s)
    s = re.sub(r"\bP value\b", r"$P$ value", s)
    s = re.sub(r"\bP threshold\b", r"$P$ threshold", s)
    s = re.sub(r"\bwhere p includes\b", r"where $p$ includes", s)
    s = re.sub(r"\bMapUsable = 0\b", r"\\texttt{MapUsable = 0}", s)

    # Link internal Figures and Tables
    if link_refs_figs:
        s = re.sub(r"\b(Fig\.\s+)([1-5])\b", r"\\hyperref[fig:\2]{\1\2}", s)
        s = re.sub(r"\b(Figure\s+)([1-5])([A-E]?)\b", r"\\hyperref[fig:\2]{\1\2\3}", s)
        s = re.sub(r"\b(Table\s+)([1-5])\b(?!\s+analysis)", r"\\hyperref[tab:\2]{\1\2}", s)

    # Link bracketed numeric citations [12], [1, 2], [3--5], [12, 16, 17]
    if link_citations:
        def repl_cite(m):
            inner = m.group(1)
            # Only treat as citation if composed of numbers, commas, spaces, --
            if not re.fullmatch(r"[\d,\s\-]+", inner):
                return m.group(0)
            # Link each number or range start to ref-N
            parts = [p.strip() for p in inner.split(",")]
            linked = []
            for p in parts:
                if "--" in p:
                    a, b = p.split("--", 1)
                    if a.isdigit() and b.isdigit():
                        linked.append(f"\\hyperlink{{ref-{a}}}{{{a}}}--\\hyperlink{{ref-{b}}}{{{b}}}")
                    else:
                        linked.append(p)
                elif p.isdigit():
                    linked.append(f"\\hyperlink{{ref-{p}}}{{{p}}}")
                else:
                    linked.append(p)
            return "[" + ", ".join(linked) + "]"

        s = re.sub(r"\[([\d,\s\-]+)\]", repl_cite, s)

    # Restore placeholders
    for k, v in placeholders.items():
        s = s.replace(k, v)

    return s


def format_reference_tex(ref: dict) -> str:
    """Format a bibliography entry with clickable DOI, GEO, MathWorks, or NCBI Gene links."""
    txt = ref["text"]
    placeholders = {}

    def put_ph(val: str) -> str:
        key = f"ZZZREFPH{len(placeholders)}ZZZ"
        placeholders[key] = val
        return key

    # Link doi:10....
    def repl_doi(m):
        doi = m.group(1).rstrip(".")
        url = f"https://doi.org/{doi}"
        esc_doi = escape_latex_plain(doi)
        return put_ph(f"\\href{{{url}}}{{\\nolinkurl{{doi:{esc_doi}}}}}")

    txt = re.sub(r"doi:(10\.\S+)", repl_doi, txt)

    # Link GEO accessions in NCBI Gene Expression Omnibus entries
    if "NCBI Gene Expression Omnibus." in txt:
        def repl_geo(m):
            gse = m.group(1)
            return put_ph(f"\\href{{https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={gse}}}{{{gse}}}")
        txt = re.sub(r"\b(GSE\d+)\b", repl_geo, txt, count=1)

    if "rnaseqde documentation" in txt:
        txt = txt.replace(
            "rnaseqde documentation",
            put_ph(r"\href{https://www.mathworks.com/help/bioinfo/ref/rnaseqde.html}{rnaseqde documentation}"),
        )
    if "Gene ID 285636" in txt:
        txt = txt.replace(
            "Gene ID 285636",
            put_ph(r"\href{https://www.ncbi.nlm.nih.gov/gene/285636/}{Gene ID 285636}"),
        )

    txt = format_math_and_symbols_tex(txt, link_citations=False, link_refs_figs=False)
    for k, v in placeholders.items():
        txt = txt.replace(k, v)
    return txt


def format_table_cell_tex(cell: str, col_idx: int, tab_num: int) -> str:
    s = format_math_and_symbols_tex(cell, link_citations=True, link_refs_figs=True)
    # Bold gene symbols in first column of Tables 2, 4, 5-subtable
    if tab_num in (2, 4) and col_idx == 0:
        return f"\\textbf{{{s}}}"
    if tab_num == 3 and cell == "All unique candidates":
        return f"\\textbf{{{s}}}"
    if tab_num == 1 and col_idx == 0:
        # Link GEO accession if present at start
        m = re.match(r"^(GSE\d+)", cell)
        if m:
            gse = m.group(1)
            s = s.replace(gse, f"\\textbf{{\\href{{https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={gse}}}{{{gse}}}}}", 1)
        elif cell.startswith("Epilepsy19"):
            s = s.replace("Epilepsy19", r"\textbf{Epilepsy19}", 1)
    return s


def render_table_tex(tab: dict) -> str:
    tnum = tab["num"]
    title = format_math_and_symbols_tex(tab["title"], link_citations=False, link_refs_figs=False)
    caption = format_math_and_symbols_tex(tab["caption"], link_citations=True, link_refs_figs=True)

    lines = []
    if tnum == 1:
        # Longtable with title + caption INSIDE \endfirsthead so caption can NEVER orphan from rows!
        lines.append(r"\vspace{4pt}")
        lines.append(r"{\sffamily\fontsize{7.5pt}{9.6pt}\selectfont")
        lines.append(r"\renewcommand{\arraystretch}{1.22}")
        lines.append(r"\setlength{\tabcolsep}{4.5pt}")
        lines.append(
            r"\begin{longtable}{@{}p{1.60in}p{0.46in}p{1.20in}p{2.28in}p{0.84in}@{}}"
        )
        hdr = " & ".join(f"\\textbf{{\\color{{white}}{format_math_and_symbols_tex(c, False, False)}}}" for c in tab["columns"])
        lines.append(
            f"\\multicolumn{{5}}{{@{{}}p{{\\textwidth}}@{{}}}}{{\\phantomsection\\label{{tab:{tnum}}}"
            f"{{\\sffamily\\small\\bfseries\\color{{brandDark}}Table {tnum}. {title}.}}\\par\\vspace{{2pt}}"
            f"{{\\sffamily\\fontsize{{7.7pt}}{{10.0pt}}\\selectfont\\color{{inkMuted}}{caption}}}}} \\\\[6pt]"
        )
        lines.append(r"\toprule")
        lines.append(r"\rowcolor{brandDark} " + hdr + r" \\")
        lines.append(r"\midrule")
        lines.append(r"\endfirsthead")
        lines.append(f"\\multicolumn{{5}}{{@{{}}l}}{{\\sffamily\\fontsize{{7.8pt}}{{10pt}}\\selectfont\\bfseries\\color{{brandDark}}Table {tnum}. {title} (continued)}} \\\\[3pt]")
        lines.append(r"\toprule")
        lines.append(r"\rowcolor{brandDark} " + hdr + r" \\")
        lines.append(r"\midrule")
        lines.append(r"\endhead")
        lines.append(r"\midrule")
        lines.append(r"\multicolumn{5}{r@{}}{\sffamily\scriptsize\itshape\color{inkMuted}Continued on next page} \\")
        lines.append(r"\endfoot")
        lines.append(r"\bottomrule")
        lines.append(r"\endlastfoot")
        for idx, row in enumerate(tab["rows"]):
            bg = r"\rowcolor{brandSoft} " if idx % 2 == 1 else ""
            cells = " & ".join(format_table_cell_tex(c, ci, tnum) for ci, c in enumerate(row))
            lines.append(bg + cells + r" \\")
        lines.append(r"\end{longtable}")
        lines.append(r"\vspace{-8pt}")
        lines.append(
            f"{{\\sffamily\\fontsize{{7.5pt}}{{9.5pt}}\\selectfont\\color{{brandAccent}}"
            f"\\href{{{tab['source_url']}}}{{\\underline{{{tab['source_label']} (CSV)}}}}}}\\par\\vspace{{6pt}}}}"
        )
        return "\n".join(lines)

    # Tables 2, 3, 4, 5 fit cleanly on a single page -> keep together inside table[htbp] using tabularx (solid full-width bars!)
    lines.append(r"\begin{table}[htbp]")
    lines.append(r"\centering")
    lines.append(f"\\phantomsection\\label{{tab:{tnum}}}")
    lines.append(r"\begin{minipage}{\textwidth}")
    lines.append(f"{{\\sffamily\\small\\bfseries\\color{{brandDark}}Table {tnum}. {title}.}}\\par\\vspace{{2.5pt}}")
    lines.append(f"{{\\sffamily\\fontsize{{7.8pt}}{{10.2pt}}\\selectfont\\color{{inkMuted}}{caption}}}\\par\\vspace{{5pt}}")

    if tnum == 2:
        colspec = r">{\raggedright\arraybackslash}Xrrrrr"
        fs = r"\fontsize{8.1pt}{10.4pt}\selectfont"
        tsep = "7pt"
    elif tnum == 3:
        colspec = r">{\raggedright\arraybackslash}Xrrrrrr"
        fs = r"\fontsize{7.7pt}{9.8pt}\selectfont"
        tsep = "4.8pt"
    elif tnum == 4:
        colspec = r">{\raggedright\arraybackslash}Xlrrr"
        fs = r"\fontsize{8.1pt}{10.4pt}\selectfont"
        tsep = "9pt"
    elif tnum == 5:
        colspec = r"p{1.85in}rr>{\raggedright\arraybackslash}X"
        fs = r"\fontsize{8.1pt}{10.4pt}\selectfont"
        tsep = "6.5pt"

    lines.append(f"{{\\sffamily{fs}")
    lines.append(r"\renewcommand{\arraystretch}{1.24}")
    lines.append(f"\\setlength{{\\tabcolsep}}{{{tsep}}}")
    lines.append(f"\\begin{{tabularx}}{{\\textwidth}}{{{colspec}}}")
    hdr = " & ".join(f"\\textbf{{\\color{{white}}{format_math_and_symbols_tex(c, False, False)}}}" for c in tab["columns"])
    lines.append(r"\toprule")
    lines.append(r"\rowcolor{brandDark} " + hdr + r" \\")
    lines.append(r"\midrule")
    for idx, row in enumerate(tab["rows"]):
        is_total = (tnum == 3 and row[0] == "All unique candidates")
        if is_total:
            lines.append(r"\midrule")
            bg = r"\rowcolor{brandTint} "
            cells = " & ".join(f"\\textbf{{{format_math_and_symbols_tex(c, True, True)}}}" for c in row)
        else:
            bg = r"\rowcolor{brandSoft} " if idx % 2 == 1 else ""
            cells = " & ".join(format_table_cell_tex(c, ci, tnum) for ci, c in enumerate(row))
        lines.append(bg + cells + r" \\")
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabularx}")
    lines.append(r"}")

    # Optional Table 5 companion subtable (full-width tabularx, solid continuous header bar!)
    if "subtable" in tab:
        st = tab["subtable"]
        lines.append(r"\par\vspace{9pt}")
        lines.append(f"{{\\sffamily\\fontsize{{8.4pt}}{{10.5pt}}\\selectfont\\bfseries\\color{{brandDark}}{escape_latex_plain(st['title'])}}}\\par\\vspace{{2pt}}")
        lines.append(f"{{\\sffamily\\fontsize{{7.7pt}}{{10.0pt}}\\selectfont\\color{{inkMuted}}{format_math_and_symbols_tex(st['intro'], True, True)}}}\\par\\vspace{{4pt}}")
        lines.append(r"{\sffamily\fontsize{8.0pt}{10.2pt}\selectfont\renewcommand{\arraystretch}{1.24}\setlength{\tabcolsep}{7pt}")
        lines.append(r"\begin{tabularx}{\textwidth}{>{\raggedright\arraybackslash}Xrrrrrr}")
        shdr = " & ".join(f"\\textbf{{\\color{{white}}{format_math_and_symbols_tex(c, False, False)}}}" for c in st["columns"])
        lines.append(r"\toprule")
        lines.append(r"\rowcolor{brandAccent} " + shdr + r" \\")
        lines.append(r"\midrule")
        for idx, row in enumerate(st["rows"]):
            bg = r"\rowcolor{brandSoft} " if idx % 2 == 1 else ""
            cells = " & ".join(
                (f"\\textbf{{{format_math_and_symbols_tex(c, False, False)}}}" if ci == 0 else format_math_and_symbols_tex(c, False, False))
                for ci, c in enumerate(row)
            )
            lines.append(bg + cells + r" \\")
        lines.append(r"\bottomrule")
        lines.append(r"\end{tabularx}}")
        lines.append(r"\par\vspace{4pt}")
        lines.append(f"{{\\sffamily\\fontsize{{7.5pt}}{{9.8pt}}\\selectfont\\color{{inkMuted}}{format_math_and_symbols_tex(st['footnote'], False, False)}}}")
        links_tex = " $\\cdot$ ".join(
            f"\\href{{{u}}}{{\\underline{{{escape_latex_plain(lbl)}}}}}" for lbl, u in st["links"]
        )
        lines.append(r"\par\vspace{3pt}")
        lines.append(f"{{\\sffamily\\fontsize{{7.4pt}}{{9.6pt}}\\selectfont\\color{{brandAccent}}\\textbf{{Source tables and reproducibility:}} {links_tex}}}")
    elif "source_url" in tab:
        lines.append(r"\par\vspace{4pt}")
        lines.append(
            f"{{\\sffamily\\fontsize{{7.5pt}}{{9.5pt}}\\selectfont\\color{{brandAccent}}"
            f"\\href{{{tab['source_url']}}}{{\\underline{{{tab['source_label']} (CSV)}}}}}}"
        )

    lines.append(r"\end{minipage}")
    lines.append(r"\end{table}")
    return "\n".join(lines)


def format_legend_subpanels_tex(legend: str) -> str:
    """Format panel labels (A, B, C, D, E) nicely in bold inside figure legends."""
    s = format_math_and_symbols_tex(legend, link_citations=True, link_refs_figs=True)
    # Bold leading panel indicator or sentence-initial single-letter panel markers like "A. ", "B ", "D, E "
    s = re.sub(r"^([A-E](?:,\s*[A-E])?\.?)\s+", r"\\textbf{\1} ", s)
    s = re.sub(r"([.:;])\s+([A-E](?:,\s*[A-E])?)\s+(?=[A-Z])", r"\1 \\textbf{\2} ", s)
    return s


def render_figure_tex(fig: dict) -> str:
    fnum = fig["num"]
    img_abs = (ROOT / "docs" / fig["image"]).resolve()
    assert img_abs.exists(), f"Missing figure image: {img_abs}"
    title = format_math_and_symbols_tex(fig["title"], link_citations=False, link_refs_figs=False)
    legend = format_legend_subpanels_tex(fig["legend"])

    # Tune image max-height & caption size so dense multipanel figures + full legend ALWAYS fit cleanly on one page!
    if fnum == 1:
        max_h = "4.45in"
        float_spec = "htbp"
        leg_fs = r"\fontsize{8.0pt}{10.5pt}\selectfont"
    elif fnum == 2:
        max_h = "4.10in"
        float_spec = "p"
        leg_fs = r"\fontsize{7.7pt}{10.0pt}\selectfont"
    elif fnum == 3:
        max_h = "4.35in"
        float_spec = "p"
        leg_fs = r"\fontsize{7.7pt}{10.0pt}\selectfont"
    elif fnum == 4:
        max_h = "4.45in"
        float_spec = "htbp"
        leg_fs = r"\fontsize{8.0pt}{10.5pt}\selectfont"
    else:  # Fig 5 has a 3,580-character comprehensive legend!
        max_h = "4.20in"
        float_spec = "p"
        leg_fs = r"\fontsize{7.3pt}{9.3pt}\selectfont"

    return f"""\\begin{{figure}}[{float_spec}]
\\centering
\\phantomsection\\label{{fig:{fnum}}}
\\begin{{tcolorbox}}[
  enhanced,
  colback=white,
  colframe=brandBorder,
  boxrule=0.6pt,
  arc=3pt,
  left=7pt, right=7pt, top=7pt, bottom=7pt,
  width=\\textwidth
]
\\begin{{center}}
\\includegraphics[width=\\linewidth,height={max_h},keepaspectratio]{{{img_abs.as_posix()}}}
\\end{{center}}
\\vspace{{3pt}}
{{\\color{{brandBorder}}\\hrule height 0.5pt}}
\\vspace{{5pt}}
{{\\sffamily\\fontsize{{8.8pt}}{{11pt}}\\selectfont\\bfseries\\color{{brandDark}}Figure {fnum}. {title}.}}\\par\\vspace{{3pt}}
{{\\sffamily{leg_fs}\\color{{inkBody}}{legend}}}
\\end{{tcolorbox}}
\\end{{figure}}"""


def build_latex(data: dict) -> str:
    meta = data["meta"]
    abst = data["abstract"]

    # Index figures and tables by placement key (sec_id, sub_id, para_index)
    placements = {}
    for fg in data["figures"]:
        pa = fg["place_after"]
        k = (pa["section"], pa["subsection"], pa["para_index"])
        placements.setdefault(k, []).append(("figure", fg))
    for tb in data["tables"]:
        pa = tb["place_after"]
        k = (pa["section"], pa["subsection"], pa["para_index"])
        placements.setdefault(k, []).append(("table", tb))

    kw_str = ", ".join(escape_latex_plain(k) for k in abst["keywords"])

    preamble = f"""%!TEX program = xelatex
\\documentclass[10pt,letterpaper]{{article}}

\\usepackage[
  letterpaper,
  left=0.80in,
  right=0.80in,
  top=0.82in,
  bottom=0.80in,
  headheight=14pt,
  headsep=16pt,
  footskip=22pt
]{{geometry}}

\\usepackage{{fontspec}}
\\usepackage{{unicode-math}}
\\defaultfontfeatures{{Ligatures=TeX}}
\\setmainfont{{TeX Gyre Pagella}}
\\setmathfont{{TeX Gyre Pagella Math}}
\\setsansfont[Scale=MatchLowercase]{{Inter}}
\\setmonofont[Scale=0.84]{{DejaVu Sans Mono}}

\\usepackage[protrusion=true]{{microtype}}
\\usepackage{{setspace}}
\\setstretch{{1.18}}
\\setlength{{\\parskip}}{{4.5pt}}
\\setlength{{\\parindent}}{{0pt}}
\\widowpenalty=10000
\\clubpenalty=10000
\\emergencystretch=1.8em

\\usepackage[table]{{xcolor}}
\\definecolor{{brandDark}}{{HTML}}{{0F3D4C}}
\\definecolor{{brandAccent}}{{HTML}}{{15635F}}
\\definecolor{{brandSoft}}{{HTML}}{{F2F8F8}}
\\definecolor{{brandTint}}{{HTML}}{{E1EFEF}}
\\definecolor{{brandBorder}}{{HTML}}{{C5D9DC}}
\\definecolor{{inkBody}}{{HTML}}{{1B2428}}
\\definecolor{{inkMuted}}{{HTML}}{{4C6068}}

\\usepackage{{graphicx}}
\\usepackage{{booktabs}}
\\usepackage{{longtable}}
\\usepackage{{tabularx}}
\\usepackage{{array}}
\\usepackage{{multicol}}
\\usepackage{{enumitem}}
\\usepackage{{needspace}}
\\usepackage{{lastpage}}
\\usepackage[most]{{tcolorbox}}
\\usepackage{{titlesec}}
\\usepackage{{fancyhdr}}
\\usepackage{{xurl}}
\\usepackage[
  colorlinks=true,
  linkcolor=brandAccent,
  citecolor=brandAccent,
  urlcolor=brandAccent,
  pdftitle={{{escape_latex_plain(meta['title'])}}},
  pdfauthor={{{escape_latex_plain(meta['author'])}}},
  pdfsubject={{Research Article - Typeset Edition with Inline Figures}}
]{{hyperref}}

% Section typography (eLife / PLOS Computational Biology style)
\\titleformat{{\\section}}
  {{\\needspace{{5\\baselineskip}}\\sffamily\\fontsize{{13pt}}{{16pt}}\\selectfont\\bfseries\\color{{brandDark}}}}
  {{}}{{0pt}}{{}}[\\vspace{{-4pt}}{{\\color{{brandBorder}}\\rule{{\\textwidth}}{{0.75pt}}}}]
\\titlespacing*{{\\section}}{{0pt}}{{15pt}}{{7pt}}

\\titleformat{{\\subsection}}
  {{\\needspace{{4\\baselineskip}}\\sffamily\\fontsize{{10.6pt}}{{13.5pt}}\\selectfont\\bfseries\\color{{brandAccent}}}}
  {{}}{{0pt}}{{}}
\\titlespacing*{{\\subsection}}{{0pt}}{{11pt}}{{4pt}}

% Running headers and footers
\\pagestyle{{fancy}}
\\fancyhf{{}}
\\renewcommand{{\\headrulewidth}}{{0.4pt}}
\\renewcommand{{\\headrule}}{{\\hbox to\\headwidth{{\\color{{brandBorder}}\\leaders\\hrule height \\headrulewidth\\hfill}}}}
\\fancyhead[L]{{\\sffamily\\fontsize{{7.8pt}}{{9pt}}\\selectfont\\bfseries\\color{{brandAccent}}SEIZURE TRANSCRIPTOMICS WORKBENCH}}
\\fancyhead[R]{{\\sffamily\\fontsize{{7.8pt}}{{9pt}}\\selectfont\\color{{inkMuted}}TYPESET EDITION (INLINE FIGURES) $\\cdot$ 10 DECEMBER 2026}}
\\fancyfoot[L]{{\\sffamily\\fontsize{{7.8pt}}{{9pt}}\\selectfont\\color{{inkMuted}}Yorek (2026) $\\cdot$ Revised Preprint $\\cdot$ \\href{{https://yorekms.github.io/seizure-transcriptomics-workbench/}}{{Study Portal}}}}
\\fancyfoot[R]{{\\sffamily\\fontsize{{7.8pt}}{{9pt}}\\selectfont\\bfseries\\color{{brandDark}}Page \\thepage\\ of \\pageref{{LastPage}}}}

\\fancypagestyle{{firstpage}}{{
  \\fancyhf{{}}
  \\renewcommand{{\\headrulewidth}}{{0pt}}
  \\fancyfoot[L]{{\\sffamily\\fontsize{{7.8pt}}{{9pt}}\\selectfont\\color{{inkMuted}}Open Access ({escape_latex_plain(meta['license'])}) $\\cdot$ \\href{{{meta['portal_url']}}}{{\\nolinkurl{{yorekms.github.io/seizure-transcriptomics-workbench}}}}}}
  \\fancyfoot[R]{{\\sffamily\\fontsize{{7.8pt}}{{9pt}}\\selectfont\\bfseries\\color{{brandDark}}Page \\thepage\\ of \\pageref{{LastPage}}}}
}}

\\color{{inkBody}}
\\begin{{document}}
\\thispagestyle{{firstpage}}

% --- JOURNAL MASTHEAD ---
\\vspace*{{-14pt}}
{{\\color{{brandAccent}}\\rule{{\\textwidth}}{{2.4pt}}}}\\par\\vspace{{5pt}}
{{\\sffamily\\fontsize{{8pt}}{{10pt}}\\selectfont
  \\textbf{{\\color{{brandAccent}}RESEARCH ARTICLE}}
  \\quad\\textcolor{{brandBorder}}{{|}}\\quad
  \\textcolor{{inkMuted}}{{REVISED PREPRINT $\\cdot$ TYPESET EDITION WITH INLINE FIGURES}}
  \\hfill
  \\textbf{{\\color{{brandDark}}10 DECEMBER 2026}}
}}\\par\\vspace{{10pt}}

{{\\raggedright\\sffamily\\fontsize{{17.2pt}}{{21.8pt}}\\selectfont\\bfseries\\color{{brandDark}}
  {escape_latex_plain(meta['title'])}\\par}}\\vspace{{7pt}}

{{\\sffamily\\fontsize{{10.8pt}}{{13.5pt}}\\selectfont\\bfseries\\color{{inkBody}}
  {escape_latex_plain(meta['author'])}
}}\\par\\vspace{{2pt}}

{{\\raggedright\\sffamily\\fontsize{{8.4pt}}{{11.2pt}}\\selectfont\\color{{inkMuted}}
  {escape_latex_plain(meta['affiliation'])}\\par\\vspace{{1.5pt}}
  \\textbf{{Correspondence:}} \\href{{mailto:qeq4cs@virginia.edu}}{{qeq4cs@virginia.edu}} (personal: \\href{{mailto:yorekms@gmail.com}}{{yorekms@gmail.com}})
  \\quad$\\cdot$\\quad
  \\textbf{{ORCID:}} \\href{{https://orcid.org/{meta['orcid']}}}{{{meta['orcid']}}}\\par\\vspace{{1.5pt}}
  \\textbf{{Study Portal:}} \\href{{{meta['portal_url']}}}{{yorekms.github.io/seizure-transcriptomics-workbench}}
  \\quad$\\cdot$\\quad
  \\textbf{{GitHub:}} \\href{{{meta['github_url']}}}{{github.com/yorekms/seizure-transcriptomics-workbench}}\\par
}}\\vspace{{8pt}}

% --- ABSTRACT BOX ---
\\begin{{tcolorbox}}[
  enhanced,
  colback=brandSoft,
  colframe=brandBorder,
  borderline west={{3pt}}{{0pt}}{{brandAccent}},
  boxrule=0.5pt,
  arc=3pt,
  left=10pt, right=10pt, top=7.5pt, bottom=7.5pt
]
{{\\sffamily\\fontsize{{10.2pt}}{{12.5pt}}\\selectfont\\bfseries\\color{{brandDark}}Abstract}}\\par\\vspace{{4pt}}
{{\\fontsize{{9.1pt}}{{12.2pt}}\\selectfont
  \\textbf{{\\sffamily\\color{{brandAccent}}Background.}} {format_math_and_symbols_tex(abst['background'], False, False)}\\par\\vspace{{3.5pt}}
  \\textbf{{\\sffamily\\color{{brandAccent}}Results.}} {format_math_and_symbols_tex(abst['results'], False, False)}\\par\\vspace{{3.5pt}}
  \\textbf{{\\sffamily\\color{{brandAccent}}Conclusions.}} {format_math_and_symbols_tex(abst['conclusions'], False, False)}\\par\\vspace{{5pt}}
  {{\\color{{brandBorder}}\\hrule height 0.4pt}}\\vspace{{3.5pt}}
  {{\\sffamily\\fontsize{{8.0pt}}{{10.5pt}}\\selectfont\\color{{inkMuted}}\\textbf{{\\color{{brandDark}}Keywords:}} {kw_str}.}}
}}
\\end{{tcolorbox}}
\\vspace{{2pt}}
"""

    body_parts = [preamble]

    for sec in data["sections"]:
        sid = sec["id"]
        if sid == "supplementary-material":
            body_parts.append(r"\section*{Supplementary material}")
            body_parts.append(r"\addcontentsline{toc}{section}{Supplementary material}")
            body_parts.append(r"{\sffamily\fontsize{8.8pt}{12pt}\selectfont\begin{itemize}[leftmargin=1.4em,itemsep=3pt,topsep=3pt]")
            for sf in data["supplementary_files"]:
                body_parts.append(
                    f"  \\item \\textbf{{\\color{{brandDark}}{escape_latex_plain(sf['file'])}}} — "
                    f"\\href{{{sf['url']}}}{{{format_math_and_symbols_tex(sf['title'], False, False)}}}"
                )
            body_parts.append(r"\end{itemize}}")
            continue

        body_parts.append(f"\\section*{{{escape_latex_plain(sec['title'])}}}")
        body_parts.append(f"\\addcontentsline{{toc}}{{section}}{{{escape_latex_plain(sec['title'])}}}")

        for pi, p in enumerate(sec["paragraphs"]):
            body_parts.append(format_math_and_symbols_tex(p) + "\n")
            for kind, obj in placements.get((sid, None, pi), []):
                body_parts.append(render_figure_tex(obj) if kind == "figure" else render_table_tex(obj))

        for sub in sec["subsections"]:
            subid = sub["id"]
            body_parts.append(f"\\subsection*{{{escape_latex_plain(sub['title'])}}}")
            body_parts.append(f"\\addcontentsline{{toc}}{{subsection}}{{{escape_latex_plain(sub['title'])}}}")
            for pi, p in enumerate(sub["paragraphs"]):
                body_parts.append(format_math_and_symbols_tex(p) + "\n")
                for kind, obj in placements.get((sid, subid, pi), []):
                    body_parts.append(render_figure_tex(obj) if kind == "figure" else render_table_tex(obj))

    # Flush floats cleanly before References
    body_parts.append(r"\clearpage")
    body_parts.append(r"\section*{References}")
    body_parts.append(r"\addcontentsline{toc}{section}{References}")
    body_parts.append(r"\setlength{\columnsep}{16pt}")
    body_parts.append(r"\setlength{\columnseprule}{0.35pt}")
    body_parts.append(r"\def\columnseprulecolor{\color{brandBorder}}")
    body_parts.append(r"\begin{multicols}{2}")
    body_parts.append(r"{\fontsize{7.8pt}{10.0pt}\selectfont\raggedright\interlinepenalty=10000")
    body_parts.append(r"\begin{list}{}{\setlength{\leftmargin}{1.75em}\setlength{\itemindent}{-1.75em}\setlength{\itemsep}{2.6pt}\setlength{\parsep}{0pt}\setlength{\topsep}{0pt}}")
    for ref in data["references"]:
        n = ref["num"]
        rtex = format_reference_tex(ref)
        body_parts.append(f"  \\item \\hypertarget{{ref-{n}}}{{\\textbf{{\\sffamily\\color{{brandDark}}{n}.}}}} {rtex}")
    body_parts.append(r"\end{list}}")
    body_parts.append(r"\end{multicols}")

    # Compact Supplementary Figures S1-S5 Legends Index at the end
    body_parts.append(r"\clearpage")
    body_parts.append(r"\section*{Supplementary Figure Legends (S1--S5)}")
    body_parts.append(r"\addcontentsline{toc}{section}{Supplementary Figure Legends (S1--S5)}")
    body_parts.append(
        r"{\sffamily\fontsize{8.3pt}{11pt}\selectfont\color{inkMuted}"
        r"Complete high-resolution plates for Supplementary Figures S1--S5 (including S3A and S3B) are available in "
        r"\href{https://yorekms.github.io/seizure-transcriptomics-workbench/assets/supplements/Seizure_Supplement_1_Figures_S1_to_S5.pdf}{\underline{Supplementary File 1 (PDF)}} "
        r"on the \href{https://yorekms.github.io/seizure-transcriptomics-workbench/}{\underline{study portal}}.}\par\vspace{6pt}"
    )
    for sf in data["supplementary_figures"]:
        stitle = format_math_and_symbols_tex(sf["title"], False, False)
        sleg = format_legend_subpanels_tex(sf["legend"])
        body_parts.append(
            f"\\needspace{{6\\baselineskip}}\n"
            f"\\begin{{tcolorbox}}[enhanced,breakable,colback=brandSoft,colframe=brandBorder,boxrule=0.4pt,arc=2pt,left=8pt,right=8pt,top=6pt,bottom=6pt]\n"
            f"{{\\sffamily\\fontsize{{8.6pt}}{{10.8pt}}\\selectfont\\bfseries\\color{{brandDark}}Supplementary Figure {sf['num']}. {stitle}.}}\\par\\vspace{{2.5pt}}\n"
            f"{{\\fontsize{{8.2pt}}{{10.8pt}}\\selectfont\\color{{inkBody}}{sleg}}}\n"
            f"\\end{{tcolorbox}}\n\\vspace{{3pt}}"
        )

    body_parts.append(r"\end{document}")
    return "\n\n".join(body_parts)


def compile_pdf():
    build_dir = ROOT / "manuscript" / "_build"
    build_dir.mkdir(parents=True, exist_ok=True)
    for run in (1, 2):
        cmd = [
            "xelatex",
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-output-directory={build_dir.as_posix()}",
            OUT_TEX.as_posix(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print(f"XeLaTeX failed on pass {run}!")
            print(res.stdout[-3000:])
            print(res.stderr[-1500:])
            raise SystemExit(1)
        print(f"XeLaTeX pass {run} succeeded.")
    built_pdf = build_dir / "seizure_typeset.pdf"
    shutil.copy2(built_pdf, OUT_PDF)
    print(f"Copied typeset PDF -> {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB)")

    # Print page count & warnings summary
    log_text = (build_dir / "seizure_typeset.log").read_text(errors="ignore")
    overfull = re.findall(r"Overfull \\hbox.*", log_text)
    print(f"Overfull hbox warnings: {len(overfull)}")
    for w in overfull[:12]:
        print(" ", w)
    info = subprocess.check_output(["pdfinfo", OUT_PDF.as_posix()], text=True)
    for ln in info.splitlines():
        if ln.startswith(("Pages:", "File size:", "Page size:")):
            print(" ", ln)


def main():
    data = json.loads(MANUSCRIPT_JSON.read_text(encoding="utf-8"))
    tex = build_latex(data)
    OUT_TEX.write_text(tex, encoding="utf-8")
    print(f"Wrote {OUT_TEX} ({len(tex):,} chars)")

    # Export clean compact JSON for the browser Inline Figures tab
    OUT_WEB_JSON.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {OUT_WEB_JSON} ({OUT_WEB_JSON.stat().st_size / 1024:.1f} KB)")

    compile_pdf()


if __name__ == "__main__":
    main()
