"""Generate all 4 JART publication figures at true 600 DPI using matplotlib
and update the docx manuscript with the 600 DPI images.
"""

from __future__ import annotations

import io
from pathlib import Path
import zipfile

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PROJECT_ROOT / "paper_artifacts" / "figures_600dpi"
OUT_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#244062"
GOLD = "#d49b29"
LIGHT_BLUE = "#e8f0fe"
LIGHT_YELLOW = "#fef9e7"
LIGHT_GREEN = "#e6f4ea"
BORDER_GRAY = "#cbd5e1"
TEXT_DARK = "#1e293b"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Helvetica"]


def generate_figure_1():
    """Figure 1. Architectural flowchart for A1 and A2."""
    fig, ax = plt.subplots(figsize=(10, 3.8), dpi=600)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 42)
    ax.axis("off")

    def draw_box(x, y, w, h, text, bg, border, font_size=8.5, bold=True):
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.3,rounding_size=1.2",
            facecolor=bg,
            edgecolor=border,
            linewidth=1.2,
            zorder=3,
        )
        ax.add_patch(box)
        ax.text(
            x + w / 2,
            y + h / 2,
            text,
            ha="center",
            va="center",
            fontsize=font_size,
            fontweight="bold" if bold else "normal",
            color=TEXT_DARK,
            zorder=4,
            multialignment="center",
        )

    def draw_arrow(x1, y1, x2, y2):
        ax.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops=dict(
                arrowstyle="-|>",
                color="#475569",
                lw=1.5,
                mutation_scale=14,
            ),
            zorder=2,
        )

    # A1 Header
    ax.text(
        50,
        38.5,
        "A1: network-dependent logical loop (return command via MQTT)",
        ha="center",
        va="center",
        fontsize=10.5,
        fontweight="bold",
        color=NAVY,
    )

    # A1 Row
    y_a1 = 25
    h_box = 8.5
    w_box = 13.5

    a1_boxes = [
        (4, y_a1, w_box, h_box, "MQ-2 / MQ-5\nADC channels", LIGHT_BLUE, "#7ba4d5"),
        (20, y_a1, w_box, h_box, "ESP32\ntelemetry", LIGHT_BLUE, "#7ba4d5"),
        (36, y_a1, w_box, h_box, "Network\nproxy", LIGHT_YELLOW, "#f5c042"),
        (52, y_a1, w_box, h_box, "EMQX\nbroker", LIGHT_BLUE, "#7ba4d5"),
        (68, y_a1, w_box, h_box, "Centralized\nservice", LIGHT_BLUE, "#7ba4d5"),
        (84, y_a1, w_box, h_box, "ESP32\nGPIO26", LIGHT_GREEN, "#57b878"),
    ]

    for x, y, w, h, txt, bg, bc in a1_boxes:
        draw_box(x, y, w, h, txt, bg, bc)

    for i in range(len(a1_boxes) - 1):
        x1 = a1_boxes[i][0] + w_box
        x2 = a1_boxes[i + 1][0]
        y_mid = y_a1 + h_box / 2
        draw_arrow(x1, y_mid, x2, y_mid)

    # A2 Header
    ax.text(
        50,
        1.5,
        "A2: local critical loop; MQTT remains asynchronous for telemetry",
        ha="center",
        va="center",
        fontsize=10.5,
        fontweight="bold",
        color=NAVY,
    )

    # A2 Row
    y_a2 = 8
    w_a2 = 18.5
    a2_boxes = [
        (18, y_a2, 20.0, h_box, "ESP32 sensor +\nfirmware stimulus", LIGHT_BLUE, "#7ba4d5"),
        (42, y_a2, 20.0, h_box, "Local FSM\nedge decision", LIGHT_GREEN, "#57b878"),
        (66, y_a2, 22.0, h_box, "GPIO26 logical\ncontrol command", LIGHT_GREEN, "#57b878"),
    ]

    for x, y, w, h, txt, bg, bc in a2_boxes:
        draw_box(x, y, w, h, txt, bg, bc)

    draw_arrow(a2_boxes[0][0] + 20.0, y_a2 + h_box / 2, a2_boxes[1][0], y_a2 + h_box / 2)
    draw_arrow(a2_boxes[1][0] + 20.0, y_a2 + h_box / 2, a2_boxes[2][0], y_a2 + h_box / 2)

    fig.tight_layout()
    out_path = OUT_DIR / "Figure_1_Architecture_Flow.png"
    fig.savefig(out_path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[+] Generated Figure 1 at 600 DPI: {out_path}")
    return out_path


def generate_figure_2():
    """Figure 2. Uncalibrated MQ-2/MQ-5 baseline trace (seconds 50 to 90)."""
    df = pd.read_csv(PROJECT_ROOT / "entregables" / "baseline.csv")
    fig, ax = plt.subplots(figsize=(8.5, 3.4), dpi=600)

    ax.plot(df["elapsed_s"], df["mq2_raw"], label="MQ-2 / GPIO34", color=NAVY, lw=1.1)
    ax.plot(df["elapsed_s"], df["mq5_raw"], label="MQ-5 / GPIO35", color=GOLD, lw=1.1)

    ax.set_xlim(48, 91)
    ax.set_ylim(735, 875)
    ax.set_xlabel("Capture timestamp, seconds elapsed", fontsize=9.5, color=TEXT_DARK)
    ax.set_ylabel("Uncalibrated ADC counts", fontsize=9.5, color=TEXT_DARK)
    ax.tick_params(colors=TEXT_DARK, labelsize=8.5)
    ax.grid(True, ls=":", lw=0.6, color="#e2e8f0")
    ax.legend(loc="lower left", fontsize=8.5, framealpha=0.9, edgecolor="#cbd5e1")

    fig.tight_layout()
    out_path = OUT_DIR / "Figure_2_Baseline_Trace.png"
    fig.savefig(out_path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[+] Generated Figure 2 at 600 DPI: {out_path}")
    return out_path


def generate_figure_3():
    """Figure 3. Recorded I1 means on normal and impaired links."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.5, 3.8), dpi=600)

    # B1 Subplot
    b1_a1 = 36.21
    b1_a2_ms = 0.0455
    ax1.bar(["Centralized A1", "Edge A2"], [b1_a1, b1_a2_ms], color=[NAVY, GOLD], width=0.55, edgecolor="#1e293b", lw=0.6)
    ax1.set_title("B1: normal link", fontsize=10, fontweight="bold", color=TEXT_DARK)
    ax1.set_ylabel("Decision latency, ms", fontsize=9.5, color=TEXT_DARK)
    ax1.set_ylim(0, 38)
    ax1.tick_params(colors=TEXT_DARK, labelsize=8.5)
    ax1.grid(True, axis="y", ls=":", lw=0.6, color="#e2e8f0")
    ax1.text(1, 1.2, "45.5 µs", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=TEXT_DARK)

    # B2 Subplot
    b2_a1 = 660.15
    b2_a2_ms = 0.0455
    ax2.bar(["Centralized A1", "Edge A2"], [b2_a1, b2_a2_ms], color=[NAVY, GOLD], width=0.55, edgecolor="#1e293b", lw=0.6)
    ax2.set_title("B2: impaired link", fontsize=10, fontweight="bold", color=TEXT_DARK)
    ax2.set_ylabel("Decision latency, ms", fontsize=9.5, color=TEXT_DARK)
    ax2.set_ylim(0, 700)
    ax2.tick_params(colors=TEXT_DARK, labelsize=8.5)
    ax2.grid(True, axis="y", ls=":", lw=0.6, color="#e2e8f0")
    ax2.text(1, 18.0, "45.5 µs", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=TEXT_DARK)

    fig.tight_layout()
    out_path = OUT_DIR / "Figure_3_Decision_Latency.png"
    fig.savefig(out_path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[+] Generated Figure 3 at 600 DPI: {out_path}")
    return out_path


def generate_figure_4():
    """Figure 4. Completion within the 1000-ms window (I3)."""
    fig, ax = plt.subplots(figsize=(8.5, 3.8), dpi=600)

    conds = ["B1", "B2", "B3"]
    x = np.arange(len(conds))
    w = 0.32

    a1_pcts = [100.0, 100.0, 0.0]
    a2_pcts = [100.0, 100.0, 100.0]

    ax.bar(x - w / 2, a1_pcts, w, label="Centralized A1", color=NAVY, edgecolor="#1e293b", lw=0.6)
    ax.bar(x + w / 2, a2_pcts, w, label="Edge A2", color=GOLD, edgecolor="#1e293b", lw=0.6)

    ax.set_xticks(x)
    ax.set_xticklabels(conds, fontsize=9.5, color=TEXT_DARK)
    ax.set_ylim(0, 110)
    ax.set_ylabel("Completed logical alert loops (%)", fontsize=9.5, color=TEXT_DARK)
    ax.tick_params(colors=TEXT_DARK, labelsize=8.5)
    ax.grid(True, axis="y", ls=":", lw=0.6, color="#e2e8f0")
    ax.legend(loc="upper right", fontsize=8.5, framealpha=0.9, edgecolor="#cbd5e1")

    fig.tight_layout()
    out_path = OUT_DIR / "Figure_4_Operational_Continuity.png"
    fig.savefig(out_path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[+] Generated Figure 4 at 600 DPI: {out_path}")
    return out_path


def update_docx_with_600dpi_figures(f1, f2, f3, f4):
    """Replace image1..4 inside JART_GLPIoT_Revision_Gomez_COI_Confirmado.docx with 600 DPI images."""
    docx_path = PROJECT_ROOT / "docs" / "manuscritos" / "JART_GLPIoT_Revision_Gomez_COI_Confirmado.docx"
    backup_path = docx_path.with_suffix(".docx.bak")
    if not backup_path.exists():
        backup_path.write_bytes(docx_path.read_bytes())

    replacement_map = {
        "word/media/image1.png": f1.read_bytes(),
        "word/media/image2.png": f2.read_bytes(),
        "word/media/image3.png": f3.read_bytes(),
        "word/media/image4.png": f4.read_bytes(),
    }

    tmp_docx = docx_path.with_name("temp_updated.docx")
    with zipfile.ZipFile(docx_path, "r") as zin:
        with zipfile.ZipFile(tmp_docx, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename in replacement_map:
                    zout.writestr(item, replacement_map[item.filename])
                else:
                    zout.writestr(item, zin.read(item.filename))

    tmp_docx.replace(docx_path)
    print(f"[+] Updated {docx_path} with 600 DPI figures.")


def main():
    f1 = generate_figure_1()
    f2 = generate_figure_2()
    f3 = generate_figure_3()
    f4 = generate_figure_4()
    update_docx_with_600dpi_figures(f1, f2, f3, f4)

    # Also verify the DPIs in generated files
    for p in [f1, f2, f3, f4]:
        im = Image.open(p)
        print(f"Verified {p.name}: size={im.size}, dpi={im.info.get('dpi')}")


if __name__ == "__main__":
    main()
