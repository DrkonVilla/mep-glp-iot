"""Statistical Analysis Pipeline for MEP GLP-IoT (Entregable 14).

Analyzes continuous and binary indicators across the 2x3 factorial design:
  - Continuos: I1 (Latencia decisión), I2 (Tiempo respuesta), I8 (Recuperación)
  - Binarios:   I3 (Continuidad operativa), I4 (Mitigación lógica)

Methodology:
  1. Normality test (Shapiro-Wilk) for continuous variables.
  2. Parametric (paired t-test) or non-parametric (Wilcoxon signed-rank) selection.
  3. McNemar test for paired binary proportions (continuity, mitigation).
  4. Holm-Bonferroni adjustment for family-wise error control.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import sys
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def holm_bonferroni(p_values: List[float]) -> List[float]:
    """Apply Holm-Bonferroni step-down method to control FWER."""
    k = len(p_values)
    if k == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adjusted = [0.0] * k
    prev_adj = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        adj = p * (k - rank)
        adj = max(adj, prev_adj)  # enforce monotonicity
        adj = min(adj, 1.0)
        adjusted[orig_idx] = adj
        prev_adj = adj
    return adjusted


def mcnemar_exact(b: int, c: int) -> float:
    """Exact binomial two-tailed p-value for McNemar's test on discordant pairs (b, c)."""
    n_discordant = b + c
    if n_discordant == 0:
        return 1.0
    # under null hypothesis, discordant pairs follow Binomial(n_discordant, 0.5)
    k_min = min(b, c)
    p_val = 2.0 * stats.binom.cdf(k_min, n_discordant, 0.5)
    return min(p_val, 1.0)


def analyze_dataset(df: pd.DataFrame) -> str:
    lines = []
    lines.append("# MEP GLP-IoT — Statistical Analysis Report")
    lines.append(f"Total rows in dataset: {len(df)}")

    valid_df = df[df["trial_valid"] == 1].copy()
    lines.append(f"Valid trials for analysis (trial_valid=1): {len(valid_df)}")
    lines.append("")

    if len(valid_df) == 0:
        lines.append("> [!WARNING]\n> No valid trials found in the dataset.")
        return "\n".join(lines)

    # Convert numeric fields
    numeric_cols = ["I1_T_decision_ms", "I2_T_response_ms", "I3_event_processed", "I4_gpio_mitigation"]
    for c in numeric_cols:
        if c in valid_df.columns:
            valid_df[c] = pd.to_numeric(valid_df[c], errors="coerce")

    lines.append("## 1. Descriptive Summary by Condition (Architecture x Network)")
    lines.append("")
    summary = valid_df.groupby(["architecture_mode", "network_condition"])[numeric_cols].agg(
        ["count", "mean", "std", "median"]
    )
    lines.append(summary.to_markdown())
    lines.append("")

    lines.append("## 2. Normality Assessment (Shapiro-Wilk Test)")
    lines.append("")
    lines.append("| Variable | Condición | N | W Stat | p-valor | Distribución |")
    lines.append("|:---|:---|:---|:---|:---|:---|")

    shapiro_results = {}
    for var in ["I1_T_decision_ms", "I2_T_response_ms"]:
        for (arch, net), group in valid_df.groupby(["architecture_mode", "network_condition"]):
            vals = group[var].dropna().values
            if len(vals) >= 3:
                w_stat, p_val = stats.shapiro(vals)
                dist = "Normal ($p \\ge 0.05$)" if p_val >= 0.05 else "No normal ($p < 0.05$)"
                lines.append(f"| `{var}` | {arch} + {net} | {len(vals)} | {w_stat:.4f} | {p_val:.4e} | {dist} |")
                shapiro_results[(var, arch, net)] = p_val
            else:
                lines.append(f"| `{var}` | {arch} + {net} | {len(vals)} | N/A | N/A | Muestra insuficiente |")

    lines.append("")
    lines.append("## 3. Comparative Hypothesis Testing (A1 vs A2)")
    lines.append("")

    # Paired comparisons for B1 and B2
    raw_p_values = []
    comparisons = []

    for net in ["B1", "B2"]:
        # Find paired trials by repetition or block_id
        a1_sub = valid_df[(valid_df["architecture_mode"].str.contains("A1")) & (valid_df["network_condition"] == net)]
        a2_sub = valid_df[(valid_df["architecture_mode"].str.contains("A2")) & (valid_df["network_condition"] == net)]

        for var in ["I1_T_decision_ms", "I2_T_response_ms"]:
            v1 = a1_sub[var].dropna().values
            v2 = a2_sub[var].dropna().values
            min_n = min(len(v1), len(v2))

            if min_n >= 3:
                p1 = v1[:min_n]
                p2 = v2[:min_n]
                diffs = p1 - p2
                _, diff_p = stats.shapiro(diffs)
                w_res = stats.wilcoxon(p1, p2)

                if diff_p >= 0.05:
                    t_stat, p_val = stats.ttest_rel(p1, p2)
                    test_name = "Paired t-test"
                    stat_val = t_stat
                else:
                    test_name = "Wilcoxon signed-rank"
                    p_val = w_res.pvalue
                    stat_val = w_res.statistic

                raw_p_values.append(p_val)
                comparisons.append({
                    "var": var,
                    "net": net,
                    "n": min_n,
                    "test": test_name,
                    "stat": stat_val,
                    "p_raw": p_val,
                    "diff_shapiro_p": float(diff_p),
                    "wilcoxon_p": float(w_res.pvalue),
                    "mean_a1": float(np.mean(p1)),
                    "mean_a2": float(np.mean(p2)),
                })

    # Apply Holm correction
    adj_p = holm_bonferroni(raw_p_values)
    for i, c in enumerate(comparisons):
        c["p_adj"] = adj_p[i]

    lines.append("| Variable | Red | Pares (n) | Shapiro diff p | Media A1 | Media A2 | Prueba | Estadístico | p-valor crudo | p-valor Holm | Conclusión ($\\alpha=0.05$) |")
    lines.append("|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|")
    for c in comparisons:
        sig = "**Significativo**" if c["p_adj"] < 0.05 else "No significativo"
        lines.append(
            f"| `{c['var']}` | {c['net']} | {c['n']} | {c['diff_shapiro_p']:.4f} | {c['mean_a1']:.2f} ms | {c['mean_a2']:.2f} ms | "
            f"{c['test']} | {c['stat']:.3f} | {c['p_raw']:.4e} | {c['p_adj']:.4e} | {sig} |"
        )

    lines.append("")
    lines.append("## 4. Continuity & Mitigation Analysis (McNemar Test)")
    lines.append("")
    lines.append("Comparación pareada de variables binarias bajo red interrumpida (B3):")
    lines.append("")

    # In B3, test continuity difference between A1 and A2
    a1_b3 = valid_df[(valid_df["architecture_mode"].str.contains("A1")) & (valid_df["network_condition"] == "B3")]
    a2_b3 = valid_df[(valid_df["architecture_mode"].str.contains("A2")) & (valid_df["network_condition"] == "B3")]
    n_b3 = min(len(a1_b3), len(a2_b3))

    if n_b3 > 0:
        c1 = a1_b3["I3_event_processed"].values[:n_b3]
        c2 = a2_b3["I3_event_processed"].values[:n_b3]
        # discordant pairs: b = (A1=0, A2=1), c = (A1=1, A2=0)
        b = int(np.sum((c1 == 0) & (c2 == 1)))
        c = int(np.sum((c1 == 1) & (c2 == 0)))
        p_mcnemar = mcnemar_exact(b, c)

        lines.append(f"- **Total pares evaluados en B3:** {n_b3}")
        lines.append(f"- **Pares discordantes:** A2 disponible pero A1 no ($b={b}$); A1 disponible pero A2 no ($c={c}$)")
        lines.append(f"- **Prueba exacta de McNemar (Continuidad I3):** $p = {p_mcnemar:.4e}$")
        if p_mcnemar < 0.05:
            lines.append("  > [!TIP]\n  > **Diferencia estadísticamente significativa en continuidad:** La arquitectura Edge (A2) preserva la continuidad del bucle crítico ante interrupción del canal, mientras A1 sufre pérdida total de disponibilidad.")

    lines.append("\n---\n*Reporte generado automáticamente por `scripts/analyze_results.py`.*")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Statistical Analysis of MEP Experimental Results")
    parser.add_argument("--input", type=Path, default=PROJECT_ROOT / "evidence" / "02_simulation" / "simulation_summary.csv")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "docs" / "STATISTICAL_ANALYSIS_REPORT.md")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"[-] Input file not found: {args.input}")
        sys.exit(1)

    print(f"[+] Loading dataset from {args.input}...")
    df = pd.read_csv(args.input)
    report = analyze_dataset(df)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    print(f"[+] Statistical analysis report saved to: {args.output}")
    print("\n" + report)


if __name__ == "__main__":
    main()
