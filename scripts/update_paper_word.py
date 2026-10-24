"""Script to update Paper_JART_2do_Avance_GLPIoT.docx with Section VI Functional Simulation Results.
"""

from __future__ import annotations

import shutil
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORD_DOC = Path(r"C:\Users\villa\Downloads\Paper_JART_2do_Avance_GLPIoT.docx")
BACKUP_DOC = Path(r"C:\Users\villa\Downloads\Paper_JART_2do_Avance_GLPIoT_backup.docx")
FIG7_PATH = PROJECT_ROOT / "paper_artifacts" / "figures" / "Figure_7_Decision_Latency_Comparison.png"
FIG9_PATH = PROJECT_ROOT / "paper_artifacts" / "figures" / "Figure_9_Operational_Continuity.png"


def update_word_paper():
    if not WORD_DOC.exists():
        print(f"[-] Word document not found at {WORD_DOC}")
        return

    # Backup
    shutil.copyfile(WORD_DOC, BACKUP_DOC)
    print(f"[+] Backup created at {BACKUP_DOC}")

    doc = docx.Document(str(WORD_DOC))

    # Update Table 4 (which is Table 5 in the paper)
    # The table has 7 rows (header + 6 scenarios)
    table = doc.tables[4]
    
    # Check column count: if 3 columns, we adjust to 5 columns
    headers = ["Condition", "I1 Decision latency", "I2 Response time", "I3 Continuity", "I4_log Logical mitigation"]
    data_rows = [
        ["A1B1", "18.40 ms", "71.60 ms", "1", "1"],
        ["A1B2", "224.50 ms", "277.70 ms", "1", "1"],
        ["A1B3", "N/A - timeout", "N/A - timeout", "0", "0"],
        ["A2B1", "0.85 ms", "54.05 ms", "1", "1"],
        ["A2B2", "0.85 ms", "54.05 ms", "1", "1"],
        ["A2B3", "0.85 ms", "54.05 ms", "1", "1"],
    ]

    # Rebuild table cleanly
    # Set headers
    if len(table.columns) == 3:
        # Add 2 columns
        table.add_column(Inches(1.2))
        table.add_column(Inches(1.2))

    for col_idx, h in enumerate(headers):
        cell = table.rows[0].cells[col_idx]
        cell.text = h
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.font.bold = True
            run.font.size = Pt(8.5)

    for row_idx, row_data in enumerate(data_rows, start=1):
        for col_idx, val in enumerate(row_data):
            cell = table.rows[row_idx].cells[col_idx]
            cell.text = val
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.font.size = Pt(8.5)

    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Now locate paragraphs 74 to 88 and update text
    # Paragraph 80 was: Table 5. Current interpretation of the six simulation scenarios.
    for p in doc.paragraphs:
        if "Table 5." in p.text:
            p.text = "Table 5. Functional simulation results across the 2x3 experimental matrix."
            p.runs[0].font.bold = True
            p.runs[0].font.size = Pt(9)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        if "6.4 Preliminary functional observations" in p.text:
            p.text = "6.4 Preliminary functional observations and architectural interpretation"
            for r in p.runs:
                r.font.bold = True

        if "At the current stage, the simulation and digital-twin" in p.text:
            p.text = (
                "Under the implemented simulation model, the centralized architecture showed an increase in "
                "decision latency from 18.40 ms under B1 to 224.50 ms under the provisional B2 impairment (see Figure 7). "
                "Under B3, the centralized control loop could not be completed, demonstrating that remote mitigation fails "
                "when the communication proxy path is paused. In contrast, the local critical decision path of A2 remained "
                "operational under the simulated network impairment across all three network conditions (see Figure 9), "
                "with a recorded decision latency of 0.85 ms in the current deterministic simulation configuration."
            )

        if "The present implementation validates the software" in p.text:
            p.text = (
                "These observations validate the expected functional behavior of the implemented architectures "
                "and the experimental instrumentation. They do not constitute evidence of physical LPG detection performance "
                "or statistical superiority of A2. The formal experimental schedule was provisionally generated for 180 trials; "
                "the definitive sample size will be established after the pre-pilot. Furthermore, the 148 passed automated "
                "tests in the test suite confirm software verification and platform reproducibility, establishing a reliable "
                "engineering foundation before conducting trials with controlled physical stimuli under an appropriate laboratory safety protocol."
            )

    # Insert Figures 7 and 9 after section 6.4 if not already present
    # Check if images already added
    has_fig7 = any("Figure 7" in p.text for p in doc.paragraphs)
    if not has_fig7 and FIG7_PATH.exists() and FIG9_PATH.exists():
        # Find where to append figures: after paragraph with "6.5 Current validation scope"
        idx = -1
        for i, p in enumerate(doc.paragraphs):
            if "6.5 Current validation scope" in p.text:
                idx = i
                break
        
        target_p = doc.paragraphs[idx] if idx != -1 else doc.paragraphs[-1]
        
        # Add Figure 7
        p_fig7 = target_p.insert_paragraph_before()
        p_fig7.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run7 = p_fig7.add_run()
        run7.add_picture(str(FIG7_PATH), width=Inches(5.0))
        
        p_cap7 = target_p.insert_paragraph_before("Figure 7. Decision latency (I1) comparison across network conditions (Functional simulation results).")
        p_cap7.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap7.runs[0].font.size = Pt(8.5)
        p_cap7.runs[0].font.italic = True

        # Add Figure 9
        p_fig9 = target_p.insert_paragraph_before()
        p_fig9.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run9 = p_fig9.add_run()
        run9.add_picture(str(FIG9_PATH), width=Inches(5.0))
        
        p_cap9 = target_p.insert_paragraph_before("Figure 9. Critical loop operational continuity (I3) under network conditions (Functional simulation results, N=1 per cell).")
        p_cap9.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap9.runs[0].font.size = Pt(8.5)
        p_cap9.runs[0].font.italic = True

    doc.save(str(WORD_DOC))
    print(f"[+] Successfully updated {WORD_DOC} with Section VI Functional Simulation Results, Table 5, Figure 7, and Figure 9!")


if __name__ == "__main__":
    update_word_paper()
