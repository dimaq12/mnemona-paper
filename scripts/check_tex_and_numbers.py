#!/usr/bin/env python3
"""Lint the manuscript and match every number in it against data/*.json.

Checks
  (a) structure: \\begin/\\end nesting, brace balance, inline-math balance,
      \\ref/\\eqref -> \\label, \\cite -> references.bib, \\includegraphics files,
      non-ASCII characters;
  (b) numbers: every numeric token in the document body is matched against the
      numbers contained in data/*.json (values, plus x100 for percentages, plus
      numbers that occur inside keys/strings such as model sizes), at the
      precision printed in the manuscript;
  (c) term screen: optional list of forbidden terms read from a local, untracked
      file (default: .private_terms.txt at the repo root, one term per line).

Usage:  python scripts/check_tex_and_numbers.py [--verbose] [--terms FILE]
Exit status is non-zero if a structural error or a forbidden term is found.
"""
import argparse
import glob
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "paper", "mnemona_preprint.tex")
BIB = os.path.join(ROOT, "paper", "references.bib")


def strip_comments(s):
    return re.sub(r"(?<!\\)%.*", "", s)


# ------------------------------------------------------------------ structure
def check_structure(src):
    errs = []
    body = strip_comments(src)
    # environments
    stack = []
    for m in re.finditer(r"\\(begin|end)\{([^}]+)\}", body):
        kind, env = m.group(1), m.group(2)
        line = body.count("\n", 0, m.start()) + 1
        if kind == "begin":
            stack.append((env, line))
        else:
            if not stack:
                errs.append(f"line {line}: \\end{{{env}}} without \\begin")
            elif stack[-1][0] != env:
                errs.append(f"line {line}: \\end{{{env}}} closes \\begin{{{stack[-1][0]}}} (line {stack[-1][1]})")
                stack.pop()
            else:
                stack.pop()
    for env, line in stack:
        errs.append(f"line {line}: \\begin{{{env}}} never closed")
    # braces
    depth = 0
    t = re.sub(r"\\[{}]", "", body)
    for i, ch in enumerate(t):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                errs.append(f"line {t.count(chr(10), 0, i) + 1}: unmatched '}}'")
                depth = 0
    if depth:
        errs.append(f"{depth} unclosed '{{'")
    # inline math per paragraph
    doc = body.split("\\begin{document}", 1)[-1]
    for k, para in enumerate(re.split(r"\n\s*\n", doc)):
        n = len(re.findall(r"(?<!\\)\$", para))
        if n % 2:
            errs.append(f"paragraph {k}: odd number of '$' ({n}): {para.strip()[:70]!r}")
    # refs / labels
    labels = set(re.findall(r"\\label\{([^}]+)\}", body))
    for r in re.findall(r"\\(?:eq)?ref\{([^}]+)\}", body):
        if r not in labels:
            errs.append(f"\\ref to undefined label {r!r}")
    unused = labels - set(re.findall(r"\\(?:eq)?ref\{([^}]+)\}", body))
    # cites
    bib = open(BIB).read()
    keys = set(re.findall(r"@\w+\{([^,]+),", bib))
    cited = set()
    for grp in re.findall(r"\\cite[pt]?\*?(?:\[[^\]]*\])?\{([^}]+)\}", body):
        for k in grp.split(","):
            cited.add(k.strip())
    for k in sorted(cited - keys):
        errs.append(f"\\cite of missing bib key {k!r}")
    # bib brace balance
    if bib.count("{") != bib.count("}"):
        errs.append("references.bib: unbalanced braces")
    # graphics
    for g in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", body):
        if not os.path.exists(os.path.join(ROOT, "paper", g)):
            errs.append(f"missing figure file {g}")
    # non-ascii
    for i, line in enumerate(src.splitlines(), 1):
        bad = [c for c in line if ord(c) > 127]
        if bad:
            errs.append(f"line {i}: non-ASCII characters {''.join(sorted(set(bad)))!r}")
    # math-only tokens used in text mode (greek macros, _ and ^, unescaped %)
    greek = re.compile(r"\\(Delta|Upsilon|tau|alpha|rho|sigma|beta|mu|gamma|nu|xi|varphi|Phi|ell|theta|times|approx|le|ge|to|sqrt|ln|oplus|ominus|Rightarrow|mathrm|cos|Phibar|frac)\b")
    strip_args = re.compile(r"\\(label|ref|eqref|cite[pt]?|includegraphics|url|bibliography\w*|texorpdfstring|newcommand)"
                            r"(\[[^\]]*\])?(\{[^}]*\})+")
    in_env = False
    start = src.index("\\begin{document}")
    for i, line in enumerate(src.splitlines(), 1):
        if src.count("\n", 0, start) + 1 > i:
            continue
        if re.search(r"\\begin\{(equation|align)", line):
            in_env = True
        if not in_env and not line.lstrip().startswith("%"):
            t = re.sub(r"(?<!\\)\$[^$]*(?<!\\)\$", "", line)
            t = strip_args.sub("", t)
            if greek.search(t) or re.search(r"(?<!\\)[_^]", t):
                errs.append(f"line {i}: math token outside math mode: {t.strip()[:80]!r}")
        if re.search(r"\\end\{(equation|align)", line):
            in_env = False
    info = {"labels": len(labels), "unreferenced_labels": sorted(unused), "cites": len(cited),
            "bib_entries": len(keys), "uncited_bib": sorted(keys - cited)}
    return errs, info


# ------------------------------------------------------------------ numbers
NUM_IN_JSON = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def harvest_json():
    vals = set()
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "*.json"))):
        txt = open(f).read()

        def walk(o):
            if isinstance(o, bool):
                return
            if isinstance(o, (int, float)):
                vals.add(abs(float(o)))
            elif isinstance(o, dict):
                for k, v in o.items():
                    for m in NUM_IN_JSON.findall(str(k)):
                        vals.add(abs(float(m)))
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
            elif isinstance(o, str):
                for m in NUM_IN_JSON.findall(o):
                    vals.add(abs(float(m)))
        walk(json.load(open(f)))
        _ = txt
    return sorted(vals)


SCI = re.compile(r"(?:(\d+(?:\.\d+)?)\s*\\times\s*)?10\^\{?(-?\d+)\}?")
PLAIN = re.compile(r"(?<![A-Za-z0-9_.\\])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(?![0-9])")


def body_for_numbers(src):
    s = strip_comments(src)
    s = s.split("\\begin{document}", 1)[1].replace("\\end{document}", "")
    for pat in [r"\\(?:label|ref|eqref|url|includegraphics|bibliography|bibliographystyle)\*?(?:\[[^\]]*\])?\{[^}]*\}",
                r"\\cite[pt]?\*?(?:\[[^\]]*\])?\{[^}]*\}",
                r"\\setlength\{[^}]*\}\{[^}]*\}", r"\\begin\{tabular\}\{[^}]*\}",
                r"\\begin\{(?:table|figure|algorithm)\*?\}\[[^\]]*\]",
                r"\\cmidrule\([a-z]*\)\{[^}]*\}", r"\\multicolumn\{\d+\}\{[^}]*\}",
                r"\\itemsep\d+pt", r"p\{0\.\d+\\columnwidth\}", r"\\\\\[[^\]]*\]",
                r"\\(?:hspace|vspace)\*?\{[^}]*\}", r"\\State\b|\\Require\b|\\For\b|\\EndFor\b"]:
        s = re.sub(pat, " ", s)
    return s


def tokens(s):
    out = []
    # scientific first, then blank them
    for m in SCI.finditer(s):
        mant, exp = m.group(1), int(m.group(2))
        if mant is None:
            val, dec = 10.0 ** exp, 0
            step = 10.0 ** exp * 0.5
        else:
            dec = len(mant.split(".")[1]) if "." in mant else 0
            val = float(mant) * 10.0 ** exp
            step = 0.5 * 10.0 ** (exp - dec)
        out.append((m.group(0), val, step, m.start()))
    s2 = SCI.sub(lambda m: " " * len(m.group(0)), s)
    for m in PLAIN.finditer(s2):
        ip, fp = m.group(1).replace(",", ""), m.group(2)
        val = float(ip + ("." + fp if fp else ""))
        dec = len(fp) if fp else 0
        out.append((m.group(0), val, 0.5 * 10.0 ** (-dec), m.start()))
    return sorted(out, key=lambda t: t[3])


def in_math(s, pos):
    pre = s[:pos]
    n = len(re.findall(r"(?<!\\)\$", pre))
    disp = pre.count("\\begin{equation") + pre.count("\\begin{align") - pre.count("\\end{equation") - pre.count("\\end{align")
    return n % 2 == 1 or disp > 0


def match(val, step, pool):
    tol = step * (1 + 1e-9) + 1e-15
    for v in pool:
        if abs(v - val) <= tol or abs(100 * v - val) <= tol:
            return True
    return False


def check_numbers(src, verbose=False):
    pool = harvest_json()
    s = body_for_numbers(src)
    toks = tokens(s)
    res = {"total": 0, "matched": 0, "strong_total": 0, "strong_matched": 0,
           "math_total": 0, "math_matched": 0, "unmatched": []}
    for raw, val, step, pos in toks:
        ok = match(val, step, pool)
        weak = (val == int(val) and val < 10 and step >= 0.5)
        res["total"] += 1
        res["matched"] += ok
        if in_math(s, pos):
            res["math_total"] += 1
            res["math_matched"] += ok
        if not weak:
            res["strong_total"] += 1
            res["strong_matched"] += ok
        if not ok:
            ctx = s[max(0, pos - 40):pos + 25].replace("\n", " ")
            res["unmatched"].append((raw, ctx))
    return res


# ------------------------------------------------------------------ terms
def check_terms(term_file):
    if not term_file or not os.path.exists(term_file):
        return None, []
    terms = [t.strip() for t in open(term_file) if t.strip() and not t.startswith("#")]
    hits = []
    me = os.path.abspath(__file__)
    files = [p for p in glob.glob(os.path.join(ROOT, "**", "*"), recursive=True)
             if os.path.isfile(p) and "/.git/" not in p and os.path.abspath(p) != me
             and os.path.abspath(p) != os.path.abspath(term_file)
             and p.rsplit(".", 1)[-1] in ("tex", "bib", "md", "py", "sh", "json", "txt", "cff")]
    for p in files:
        txt = open(p, encoding="utf-8", errors="replace").read().lower()
        for t in terms:
            if t.lower() in txt:
                hits.append((os.path.relpath(p, ROOT), t))
    return len(terms), hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--terms", default=os.path.join(ROOT, ".private_terms.txt"))
    a = ap.parse_args()
    src = open(TEX).read()
    errs, info = check_structure(src)
    print("== (a) structure")
    print(f"   labels {info['labels']}, citations {info['cites']} of {info['bib_entries']} bib entries")
    if info["uncited_bib"]:
        print("   uncited bib entries:", ", ".join(info["uncited_bib"]))
    if info["unreferenced_labels"]:
        print("   labels never referenced:", ", ".join(info["unreferenced_labels"]))
    print("   errors:", len(errs))
    for e in errs:
        print("     -", e)
    r = check_numbers(src, a.verbose)
    print("== (b) numbers vs data/*.json")
    print(f"   all numeric tokens : {r['matched']}/{r['total']} matched ({100 * r['matched'] / r['total']:.1f}%)")
    print(f"   excluding integers <10 : {r['strong_matched']}/{r['strong_total']} "
          f"({100 * r['strong_matched'] / max(1, r['strong_total']):.1f}%)")
    print(f"   inside math        : {r['math_matched']}/{r['math_total']}")
    for raw, ctx in r["unmatched"]:
        print(f"     unmatched {raw!r}: ...{ctx}...")
    n_terms, hits = check_terms(a.terms)
    print("== (c) term screen")
    if n_terms is None:
        print("   no term file found; skipped")
    else:
        print(f"   {n_terms} terms, {len(hits)} hits")
        for h in hits:
            print("     -", h)
    bad = bool(errs) or bool(hits)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
