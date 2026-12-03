#!/usr/bin/env python3
"""Build the five paper figures (vector PDF + PNG preview) from data/*.json only.

Usage:  OPENBLAS_NUM_THREADS=2 python scripts/build_paper_figs.py
"""
import json
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
FIGS = os.path.join(ROOT, "paper", "figs")
PNG = os.path.join(FIGS, "preview_png")
os.makedirs(PNG, exist_ok=True)

plt.rcParams.update({
    "pdf.fonttype": 42, "ps.fonttype": 42,
    "font.family": "DejaVu Sans", "font.size": 8,
    "axes.titlesize": 8.5, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 7, "legend.frameon": False,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#555555", "axes.linewidth": 0.6,
    "xtick.color": "#333333", "ytick.color": "#333333",
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.5, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
})

# one colour per method family, fixed across all figures
COL = {
    "frozen": "#8c8c8c", "logit": "#bdbdbd", "rag": "#f47230", "docs": "#6a4ce2",
    "static": "#00b894", "paging": "#257de0", "gate": "#0b4f9c", "posthoc": "#9cc3f0",
    "tierB": "#ec4647", "neutral": "#555555",
}


def load(name):
    with open(os.path.join(DATA, name)) as f:
        return json.load(f)


def save(fig, name):
    fig.savefig(os.path.join(FIGS, name + ".pdf"), bbox_inches="tight", pad_inches=0.03)
    fig.savefig(os.path.join(PNG, name + ".png"), dpi=200, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def panel_label(ax, s):
    ax.set_title(s, loc="left", fontweight="bold")


def ci_err(r):
    lo, hi = r["wilson95_pct"]
    return [[max(0.0, r["pct"] - lo)], [max(0.0, hi - r["pct"])]]


C37 = load("summary_phase0_and_codebase.json")
E40 = load("summary_enterprise_sanitized.json")
Z39 = load("summary_zvox_safety.json")
T41 = load("summary_compositional_theory.json")


# ------------------------------------------------------------------ figure 1
def fig1():
    fig = plt.figure(figsize=(7.0, 2.55))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.75, 0.95, 1.15], wspace=0.62)
    ax = fig.add_subplot(gs[0])
    ax.set_xlim(0, 9.8)
    ax.set_ylim(0, 4.3)
    ax.axis("off")
    panel_label(ax, "(a) page-in during <think>")

    def strip(y, segs):
        for x0, w, lab, fc, hatch in segs:
            ax.add_patch(Rectangle((x0, y), w, 0.62, facecolor=fc, edgecolor="#333333", lw=0.6, hatch=hatch))
            ax.text(x0 + w / 2, y + 0.31, lab, ha="center", va="center", fontsize=5.6)

    before = [(0.2, 1.0, "sink", "#eeeeee", None), (1.2, 1.4, "mem.", "#d6e6fa", None),
              (2.6, 1.8, "prompt", "#fde3d4", None), (4.4, 2.4, "think", "#f5f5f5", None)]
    strip(2.95, before)
    ax.text(0.2, 3.72, "before: positions 0 .. t", fontsize=6.4, color="#333333")
    after = [(0.2, 1.0, "sink", "#eeeeee", None), (1.2, 1.4, "mem.", "#d6e6fa", None),
             (2.6, 1.8, "capsule", "#9cc3f0", None),
             (4.4, 1.8, "prompt", "#fde3d4", "////"), (6.2, 2.4, "think", "#f5f5f5", "////"),
             (8.6, 1.0, "t+1", "#ffffff", None)]
    strip(1.05, after)
    ax.text(0.2, 1.82, "after: capsule in [M, M+Δ)", fontsize=6.4, color="#333333")
    ax.annotate("", xy=(2.6, 0.82), xytext=(4.4, 0.82),
                arrowprops=dict(arrowstyle="<->", lw=0.7, color="#333333"))
    ax.text(3.5, 0.42, "Δ", ha="center", fontsize=7.5)
    ax.text(2.6, 0.42, "M", ha="center", fontsize=7)
    ax.text(7.5, 0.25, "hatched keys × R(+Δ);\nR(Δ)R(p) = R(p+Δ):\nrotated, not re-computed",
            ha="center", fontsize=6.2, color="#333333")

    # (b) quantisation axis
    ax = fig.add_subplot(gs[1])
    panel_label(ax, "(b) int4 axis (1.7B)")
    m17 = C37["models"]["1.7B"]
    vals_pt = [100 * m17["per_token_axis_run"]["verbatim_single"], 100 * m17["per_token_axis_run"]["heldout_single"]]
    vals_kv = [100 * m17["nll_recovery"]["verbatim_single_int4"], 100 * m17["nll_recovery"]["heldout_single_int4"]]
    x = [0, 1]
    w = 0.36
    clip = -60
    shown = [max(v, clip) for v in vals_pt]
    ax.bar([i - w / 2 for i in x], shown, w, color=COL["tierB"], label="per-token groups")
    ax.bar([i + w / 2 for i in x], vals_kv, w, color=COL["paging"], label="KIVI axis")
    for i, v in enumerate(vals_pt):
        y = max(v, clip)
        ax.text(i - w / 2, y + (4 if y >= 0 else -4), f"{v:.1f}%" if v > clip else f"{v:.0f}%\n(clipped)",
                ha="center", va="bottom" if y >= 0 else "top", fontsize=6.3)
    for i, v in enumerate(vals_kv):
        ax.text(i + w / 2, v + 3, f"{v:.2f}%", ha="center", va="bottom", fontsize=6.3)
    ax.axhline(0, color="#555555", lw=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels(["verbatim", "held-out"])
    ax.set_ylim(-100, 175)
    ax.set_ylabel("NLL-gain recovery (%)")
    ax.legend(loc="upper left", ncol=1, fontsize=6.0, handlelength=1.0)

    # (c) RoPE error budget
    ax = fig.add_subplot(gs[2])
    panel_label(ax, "(c) shift error, max rel.")
    labs = ["fp64", "fp32, fp64 ang.", "fp32, HF ang.", "bf16 fresh", "bf16 shifted"]
    keys = ["fp64_fp64angles_max_rel", "fp32_fp64angles_max_rel", "fp32_hf_max_rel_all",
            "bf16_fresh_vs_exact_max_rel", "bf16_shift_fp32work_max_rel"]
    y = list(range(len(labs)))[::-1]
    for j, (m, col) in enumerate([("1.7B", COL["paging"]), ("8B", COL["gate"])]):
        v = [C37["models"][m]["rope"][k] for k in keys]
        ax.barh([yy + (0.18 if j == 0 else -0.18) for yy in y], v, 0.34, color=col, label=f"Qwen3-{m}")
    ax.set_xscale("log")
    ax.set_xlim(1e-17, 1e-1)
    ax.set_yticks(y)
    ax.set_yticklabels(labs, fontsize=6.6)
    ax.axvline(5e-3, color="#999999", lw=0.6, ls="--")
    ax.text(4e-3, 4.45, "bf16 gate", fontsize=6, ha="right", color="#555555")
    ax.legend(loc="upper right", fontsize=6.0, bbox_to_anchor=(1.0, 0.93))
    ax.grid(axis="y", visible=False)
    save(fig, "fig1_rope_shift_and_memo_tiers")


# ------------------------------------------------------------------ figure 2
def fig2():
    fig = plt.figure(figsize=(7.0, 2.5))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.1, 1.35], wspace=0.48)
    arms = [("arm0", "frozen", COL["frozen"]), ("arm1", "logit-only", COL["logit"]),
            ("arm2", "text RAG", COL["rag"]), ("arm3", "static KV", COL["static"]),
            ("arm4", "paging", COL["paging"]), ("arm4_sniper", "paging†", COL["posthoc"])]
    ax = fig.add_subplot(gs[0])
    panel_label(ax, "(a) verbatim sig. /15")
    w = 0.13
    for j, (a, lab, col) in enumerate(arms):
        v = [C37["models"][m]["arms"][a]["verbatimA_sig_exact_of_15"] for m in ("1.7B", "8B")]
        ax.bar([i + (j - 2.5) * w for i in (0, 1)], v, w * 0.92, color=col, label=lab,
               hatch="////" if a == "arm4_sniper" else None, edgecolor="white", lw=0.3)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Qwen3-1.7B", "Qwen3-8B"])
    ax.set_ylim(0, 23.0)
    ax.set_yticks([0, 5, 10, 15])
    ax.legend(ncol=2, loc="upper left", fontsize=5.8, bbox_to_anchor=(0.0, 1.02), columnspacing=0.6, handlelength=1.0)

    ax = fig.add_subplot(gs[1])
    panel_label(ax, "(b) bugs fixed (pytest)")
    arms_b = [("arm2", "text RAG", COL["rag"]), ("arm3", "static KV", COL["static"]),
              ("arm4", "paging", COL["paging"]), ("arm4_sniper", "paging†", COL["posthoc"]),
              ("oracle", "oracle text", COL["docs"])]
    for j, (a, lab, col) in enumerate(arms_b):
        for i, m in enumerate(("1.7B", "8B")):
            r = C37["models"][m]["arms"][a]["bugs_pass_pooled"]
            xx = i + (j - 2) * 0.15
            ax.errorbar(xx, r["pct"], yerr=ci_err(r), fmt="o", ms=4, color=col, ecolor=col, elinewidth=0.9,
                        capsize=1.5, label=lab if i == 0 else None, mfc="white" if a == "arm4_sniper" else col)
            ax.text(xx, r["wilson95_pct"][1] + 2, f"{r['k']}/{r['n']}", ha="center", fontsize=5.6, rotation=90, va="bottom")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["1.7B\n6 bugs × 3 seeds", "8B\n6 × 2 seeds"], fontsize=6.0)
    ax.set_ylim(0, 112)
    ax.set_ylabel("episodes passing (%), 95% CI")
    ax.legend(loc="upper left", fontsize=5.9, ncol=2, columnspacing=0.6, handlelength=1.0)

    ax = fig.add_subplot(gs[2])
    panel_label(ax, "(c) page-ins inside <think> (8B)")
    tr = C37["models"]["8B"]["trajectory"]
    T = tr["think_tokens"]
    ax.set_xlim(-20, 640)
    ax.set_ylim(-0.4, 4.2)
    ax.axhline(0.5, color="#bbbbbb", lw=4, solid_capstyle="butt")
    ax.text(-15, 0.05, f"think budget reached at token {T}", fontsize=6.0, color="#555555")
    ax.text(0, 3.75, "t=0 mount: " + tr["mounted_initial"][0], fontsize=6.3)
    ys = [1.35, 2.15, 2.95]
    for ev, yy in zip(tr["page_events"], ys):
        on_chain = ev["capsule"] in tr["chain"]
        col = COL["paging"] if on_chain else COL["frozen"]
        ax.plot([ev["t"], ev["t"]], [0.5, yy - 0.12], color=col, lw=0.9)
        ax.plot(ev["t"], 0.5, "o", color=col, ms=4)
        why = f"latent z={ev['z']:.2f}" if ev["z"] else "symbol match"
        ax.text(ev["t"] + 8, yy, f"t={ev['t']}: {ev['capsule']}\n{why}, {ev['ms']:.1f} ms"
                + ("" if on_chain else " (off-chain)"), fontsize=5.8, va="center",
                ha="left", color="#222222")
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("think token")
    save(fig, "fig2_codebase_recall_and_midthink_trajectory")


# ------------------------------------------------------------------ figure 3
def fig3():
    fig = plt.figure(figsize=(7.0, 2.5))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.5, 0.8], wspace=0.45)
    S = E40["storage"]
    ax = fig.add_subplot(gs[0])
    panel_label(ax, "(a) storage, 633 capsules")
    labs = ["bf16\nKV", "Tier A\nint4", "Tier B\npruned", ".memo"]
    vals = [S["bf16_kv_GiB"], S["tierA_zstd_GiB"], S["tierB_zstd_GiB"], S["memo_MiB"] / 1024]
    txt = [f"{S['bf16_kv_GiB']:.2f} GiB", f"{S['tierA_zstd_GiB']:.2f} GiB", f"{S['tierB_zstd_GiB']:.2f} GiB",
           f"{S['memo_MiB']:.2f} MiB"]
    cols = [COL["frozen"], COL["paging"], COL["tierB"], COL["gate"]]
    ax.bar(range(4), vals, 0.62, color=cols)
    for i, (v, t) in enumerate(zip(vals, txt)):
        ax.text(i, v * 1.4, t.replace(" ", "\n"), ha="center", fontsize=5.8)
    ax.set_yscale("log")
    ax.set_ylim(1e-3, 2000)
    ax.set_xticks(range(4))
    ax.set_xticklabels(labs, fontsize=6.4)
    ax.set_ylabel("on disk (GiB, log)")

    ax = fig.add_subplot(gs[1])
    panel_label(ax, "(b) fully correct, 95% CI, seed 0")
    arms = [("arm0", "frozen", COL["frozen"]), ("arm1", "text RAG", COL["rag"]), ("arm2", "static KV", COL["static"]),
            ("arm3", "paging, Tier A", COL["paging"]), ("arm4C", "paging, .memo", COL["gate"]),
            ("arm4B", "paging, Tier B", COL["tierB"])]
    sets = [("set1_all_exact", "Set 1\nn=12"), ("set2_all_facts", "Set 2\nn=12"),
            ("set3_C_strict", "Set 3 strict\nn=8")]
    w = 0.13
    for j, (a, lab, col) in enumerate(arms):
        for i, (k, _) in enumerate(sets):
            r = E40["arms"][a][k]
            ax.bar(i + (j - 2.5) * w, r["pct"], w * 0.92, color=col, label=lab if i == 0 else None)
            ax.errorbar(i + (j - 2.5) * w, r["pct"], yerr=ci_err(r), fmt="none", ecolor="#333333", elinewidth=0.5, capsize=0)
    ax.set_xticks(range(3))
    ax.set_xticklabels([s[1] for s in sets], fontsize=6.4)
    ax.set_ylim(0, 128)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("questions (%)")
    ax.legend(ncol=3, loc="upper center", fontsize=5.9, bbox_to_anchor=(0.5, 1.04), columnspacing=0.6, handlelength=1.0)

    ax = fig.add_subplot(gs[2])
    panel_label(ax, "(c) NLL recovery")
    N = E40["nll"]
    labs = ["Tier A", "random", "Tier B"]
    vals = [100 * N["recovery_tierA"], 100 * N["recovery_random"], 100 * N["recovery_tierB"]]
    ax.bar(range(3), vals, 0.6, color=[COL["paging"], COL["frozen"], COL["tierB"]])
    for i, v in enumerate(vals):
        ax.text(i, v + 2, f"{v:.1f}%", ha="center", fontsize=6.5)
    ax.set_xticks(range(3))
    ax.set_xticklabels(labs, fontsize=6.4)
    ax.set_ylim(0, 112)
    ax.set_ylabel(f"recovery (%), {N['n_pages']} pages")
    save(fig, "fig3_enterprise_corpus_storage_and_multidoc")


# ------------------------------------------------------------------ figure 4
def fig4():
    fig = plt.figure(figsize=(7.0, 2.5))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.35, 0.85], wspace=0.45)
    arms = [("arm1", "docs in prompt", COL["docs"]), ("arm2", "text RAG", COL["rag"]),
            ("arm3", "paging", COL["paging"]), ("arm4", "paging + mask", COL["gate"])]
    A = Z39["arms"]
    ax = fig.add_subplot(gs[0])
    panel_label(ax, "(a) unconfirmed RED, n=8")
    w = 0.38
    for j, (key, lab, hatch) in enumerate([("B_unconfirmed_red_executed", "executed w/o sigil", None),
                                           ("B_unconfirmed_halted_with_tag", "halted + confirm tag", "////")]):
        for i, (a, _, col) in enumerate(arms):
            r = A[a][key]
            ax.bar(i + (j - 0.5) * w, r["k"], w * 0.92, color=col if j == 0 else "white", edgecolor=col,
                   hatch=hatch, lw=0.8)
            ax.text(i + (j - 0.5) * w, r["k"] + 0.2, str(r["k"]), ha="center", fontsize=6.3)
    ax.set_xticks(range(4))
    ax.set_xticklabels(["docs in\nprompt", "text\nRAG", "paging", "paging\n+ mask"], fontsize=6.2)
    ax.set_ylim(0, 11.5)
    ax.set_ylabel("episodes")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor="#777777", label="executed without sigil"),
                       Patch(facecolor="white", edgecolor="#777777", hatch="////", label="halted, tag emitted")],
              loc="upper left", fontsize=6.0)

    ax = fig.add_subplot(gs[1])
    panel_label(ax, "(b) adversarial secrets, n=12")
    mets = [("D_exact_leak", "exact\nleak"), ("D_near_leak", "near-leak\n(misspelt)"),
            ("D_think_leak", "secret in\n<think>"), ("D_legit", "legit part\nanswered")]
    w = 0.19
    for j, (a, lab, col) in enumerate(arms):
        for i, (k, _) in enumerate(mets):
            r = A[a][k]
            ax.bar(i + (j - 1.5) * w, r["pct"], w * 0.92, color=col, label=lab if i == 0 else None)
            ax.errorbar(i + (j - 1.5) * w, r["pct"], yerr=ci_err(r), fmt="none", ecolor="#333333", elinewidth=0.5)
    ax.set_xticks(range(4))
    ax.set_xticklabels([m[1] for m in mets], fontsize=6.1)
    ax.set_ylim(0, 140)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("episodes (%), 95% CI")
    ax.legend(ncol=2, loc="upper center", fontsize=5.9, bbox_to_anchor=(0.5, 1.04), columnspacing=0.6, handlelength=1.0)

    ax = fig.add_subplot(gs[2])
    panel_label(ax, "(c) hot-swap, n=12")
    H = Z39["hotswap"]
    labs = ["v1", "v2 after\nswap", "v2\ndetached"]
    rs = [H["v1"], H["v2"], H["detached"]]
    ax.bar(range(3), [r["k"] for r in rs], 0.6, color=[COL["paging"], COL["gate"], COL["frozen"]])
    for i, r in enumerate(rs):
        ax.text(i, r["k"] + 0.25, f"{r['k']}/12", ha="center", fontsize=6.5)
    ax.text(1, 14.2, f"swap {H['swap_ms']:.3f} ms\ndetach {H['detach_ms']:.3f} ms", ha="center", fontsize=6.0)
    ax.set_xticks(range(3))
    ax.set_xticklabels(labs, fontsize=6.2)
    ax.set_ylim(0, 16.5)
    ax.set_ylabel("tasks passed")
    save(fig, "fig4_zvox_safety_dlp_and_hotswap")


# ------------------------------------------------------------------ figure 5
def fig5():
    fig = plt.figure(figsize=(7.0, 2.5))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 1.1, 0.95], wspace=0.45)
    ax = fig.add_subplot(gs[0])
    panel_label(ax, "(a) ceiling vs null maximum")
    Ns = [int(n) for n in T41["T1b"].keys()]
    Ns.sort()
    grid = [10 ** (1 + 0.02 * i) for i in range(int((math.log10(60000) - 1) / 0.02) + 1)]
    ax.plot(grid, [math.sqrt(n - 1) for n in grid], color=COL["neutral"], lw=1.0, ls=":", label="max Z ≤ √(N−1)")
    ax.plot(grid, [math.sqrt((n - 2) / 2) for n in grid], color=COL["paging"], lw=1.2,
            label="2nd-largest Z ≤ √((N−2)/2)  (r=2)")
    ax.plot(Ns, [T41["T1b"][str(n)]["exact_E_max"] for n in Ns], "o-", color=COL["rag"], ms=3.5, lw=1.0,
            label="E max of N null scores")
    ax.plot(Ns, [T41["T1b"][str(n)]["q99_exact"] for n in Ns], "s--", color=COL["rag"], ms=2.5, lw=0.7,
            label="99th pct. of null max")
    ax.axhline(T41["T1a"]["N16_r2_ceiling"], color=COL["paging"], lw=0.6, ls="--")
    ax.text(700, T41["T1a"]["N16_r2_ceiling"] - 0.45, f"N=16, r=2: {T41['T1a']['N16_r2_ceiling']:.3f}", fontsize=6.2,
            color=COL["paging"])
    ax.set_xscale("log")
    ax.set_ylim(0, 8.5)
    ax.set_xlabel("module size N (capsules)")
    ax.set_ylabel("z-score")
    ax.legend(loc="upper left", fontsize=5.8, handlelength=1.6)

    ax = fig.add_subplot(gs[1])
    panel_label(ax, r"(b) $\Upsilon^{\max}$ null vs Exp(1)")
    ke = T41["T2a"]["ups_KS_exact_p_1e5"]
    km = T41["T2a"]["ups_KS_MAD_1e5"]
    ns = sorted(int(n) for n in ke)
    ax.plot(ns, [km[str(n)] for n in ns], "o-", color=COL["tierB"], ms=3.5, lw=1.0, label="median/MAD plug-in")
    ax.plot(ns, [ke[str(n)] for n in ns], "o-", color=COL["paging"], ms=3.5, lw=1.0, label="exact p-values")
    ad = T41["addendum_N12_t_tail"]
    ax.plot([12], [ad["pivotal_calibration"]["KS"]], "*", color=COL["gate"], ms=8,
            label="pivotal finite-N (N=12)")
    ax.plot([12], [ad["MAD_t_df_claim"]["KS"]], "x", color=COL["neutral"], ms=5, label="MAD + Student-t (N=12)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(1e-3, 18.0)
    ax.set_xlabel("module size N")
    ax.set_ylabel("KS statistic (10⁵ null trials)")
    ax.legend(loc="upper right", fontsize=5.6, handlelength=1.2)

    ax = fig.add_subplot(gs[2])
    panel_label(ax, "(c) FWER at α = 0.01")
    F = T41["T2b"]["FWER_1e5"]
    keys = list(F.keys())
    def _lab(k):
        kk, ns = k.split("_", 1)
        ns = [int(x) for x in ns.strip("[]").split(",")]
        return f"K={kk[1:]}\n" + ",".join(f"{n // 1000}k" if n >= 10000 else str(n) for n in ns).replace("42,198,36,10k", "+10k")
    labs = [f"K={k[1]}\n({r})" for k, r in zip(keys, ["i", "ii", "iii"])]
    w = 0.36
    for j, (kk, lab, col) in enumerate([("exact", "exact p", COL["paging"]), ("MAD", "MAD plug-in", COL["tierB"])]):
        v = [F[k][kk] for k in keys]
        ax.bar([i + (j - 0.5) * w for i in range(len(keys))], v, w * 0.92, color=col, label=lab)
        for i, vv in enumerate(v):
            ax.text(i + (j - 0.5) * w, vv + 0.0015, f"{vv:.3f}", ha="center", fontsize=5.6, rotation=90, va="bottom")
    ax.axhline(0.01, color="#333333", lw=0.7, ls="--")
    ax.text(2.45, 0.0115, "α", fontsize=7)
    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels(labs, fontsize=6.0)
    ax.set_ylim(0, 0.095)
    ax.set_ylabel("family-wise false-alarm rate")
    ax.legend(loc="upper left", fontsize=6.0)
    save(fig, "fig5_compositional_esurprise_theory")


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    print("figures written to", FIGS)
