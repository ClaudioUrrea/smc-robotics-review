#!/usr/bin/env python3
"""Writes a copy of the revised manuscript in which added or modified text is set in blue.

Usage: python mark_changes.py Manuscript_submitted.tex Manuscript_revised.tex Manuscript_marked.tex
Both inputs are the self-contained files (one paragraph per line). New paragraphs, list items, tables, figures,
equations and references are colored whole; in modified paragraphs only the new words are colored. Deleted text is not shown."""
import sys, re, difflib
old = open(sys.argv[1], encoding="utf-8").read().split("\n"); new = open(sys.argv[2], encoding="utf-8").read().split("\n")
B = "{\\color{blue}"; CMD = ("\\begin", "\\end", "\\section", "\\subsection", "\\caption", "\\includegraphics", "\\centering", "\\toprule", "\\midrule", "\\bottomrule",
       "\\newcolumntype", "\\scriptsize", "\\small", "\\setlength", "\\label", "\\bibitem", "\\input", "\\footnotesize", "%", "\\reftitle", "\\vspace", "\\sloppy", " & \\multicolumn")
def balanced(t):
    d = 0
    for i, ch in enumerate(t):
        if ch in "{}" and (i == 0 or t[i-1] != "\\"):
            d += 1 if ch == "{" else -1
            if d < 0: return False
    return d == 0 and len(re.findall(r"(?<!\\)\$", t)) % 2 == 0 and t.count("``") == t.count("''")
def is_row(l): return l.rstrip().endswith("\\\\") and " & " in l
def whole(l):
    if not l.strip() or l.startswith(CMD) or is_row(l): return l
    if l.startswith("\\item "): return "\\item " + B + " " + l[6:] + "}"
    return B + " " + l + "}" if balanced(l) else l
def words(o, n):
    """Color the new words of line n with respect to line o; fall back to the whole line if a run cannot be wrapped safely."""
    if n.startswith(CMD) and not n.startswith("\\caption"): return n
    if is_row(n):
        oc = o.rstrip()[:-2].split(" & "); nc = n.rstrip()[:-2].split(" & ")
        if len(oc) != len(nc): return n
        return " & ".join(c if c == p or not balanced(c) else B + " " + c + "}" for c, p in zip(nc, oc)) + "\\\\"
    a = o.split(" "); b = n.split(" "); sm = difflib.SequenceMatcher(None, a, b, autojunk=False); out = []; ok = True
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        seg = " ".join(b[j1:j2])
        if tag == "equal" or not seg: out.append(seg) if seg else None; continue
        before = " ".join(b[:j1])
        if balanced(seg) and len(re.findall(r"(?<!\\)\$", before)) % 2 == 0 and not seg.startswith(("\\item", "\\abstract", "\\caption")):
            out.append(B + " " + seg + "}")
        else: ok = False; out.append(seg)
    if ok: return " ".join(x for x in out if x)
    w = whole(n); return w
# bibliography: color only the entries whose key is new (the list is renumbered, so a line diff would mislead)
ib_old = next(i for i, l in enumerate(old) if l.startswith("\\begin{thebibliography}")); ib_new = next(i for i, l in enumerate(new) if l.startswith("\\begin{thebibliography}"))
ie_new = next(i for i, l in enumerate(new) if l.startswith("\\end{thebibliography}"))
oldkeys = set(re.findall(r"\\bibitem\{([^}]*)\}", "\n".join(old[ib_old:])))
bib = []; key = None
for l in new[ib_new:ie_new]:
    m = re.match(r"\\bibitem\{([^}]*)\}", l)
    if m: key = m.group(1); bib.append(l); continue
    bib.append(B + " " + l + "}" if key and key not in oldkeys and l.strip() and balanced(l) else l)
tail = new[ie_new:]; old = old[:ib_old]; new = new[:ib_new]
res = []; math = 0; sm = difflib.SequenceMatcher(None, old, new, autojunk=False); nfull = nword = 0
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal": res += new[j1:j2]; continue
    if tag == "delete": continue
    blk = new[j1:j2]; oblk = old[i1:i2] if tag == "replace" else []
    env = 0
    for l in blk:
        m = None
        if oblk and l.strip():
            cand = difflib.get_close_matches(l, oblk, n=1, cutoff=0.45)
            m = cand[0] if cand else None
        if l.startswith(("\\begin{equation}", "\\begin{align}")): env += 1; res.append(l + ("\\color{blue}" if not m else "")); continue
        if l.startswith(("\\end{equation}", "\\end{align}")): env -= 1; res.append(l); continue
        if env: res.append(l); continue
        if l.startswith(("\\begin{table}", "\\begin{figure}")) and not m: res.append(l + "\\color{blue}"); nfull += 1; continue
        if m: res.append(words(m, l)); nword += 1
        else: res.append(whole(l)); nfull += l.strip() != ""
res += bib + tail
out = "\n".join(res).replace("\\begin{document}", "\\begin{document}\n\\noindent\\textcolor{blue}{\\textbf{Marked version: text added or modified in the revision is shown in blue.}}\\par\\medskip", 1)
open(sys.argv[3], "w", encoding="utf-8").write(out); print("lines colored whole:", nfull, "| lines with word-level marks:", nword)
