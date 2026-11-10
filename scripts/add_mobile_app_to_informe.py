"""Add section 4.8 (Mobile Application for Monitoring, Querying, Reporting & Offline Alerting) to Grupo_5_-_Examen_Parcial_U2.docx."""

from pathlib import Path
import docx
from docx.shared import Inches

SENSOR_DIR = Path(r"c:\Users\Diego\Downloads\sensor")
REPO_DIR = SENSOR_DIR / "mep-glp-iot"


def update_informe_with_mobile_app() -> None:
    doc_path = REPO_DIR / "Grupo_5_-_Examen_Parcial_U2.docx"
    doc = docx.Document(str(doc_path))

    # Check if already added
    full_text = "\n".join(p.text for p in doc.paragraphs)
    if "4.8 Aplicación móvil de monitoreo" in full_text:
        print("[*] Mobile app section already present in Informe.")
        return

    # Find paragraph 175 (end of 4.7 Estado de la integración física) and insert 4.8 before CAPÍTULO V
    for p in doc.paragraphs:
        if p.text.strip().startswith("CAPÍTULO V."):
            h_mob = p.insert_paragraph_before("4.8 Aplicación móvil de monitoreo, consulta, reporte y configuración (MQTT / Respaldo Local BLE)")
            try:
                h_mob.style = "Heading 2"
            except Exception:
                pass
            p1 = p.insert_paragraph_before(
                "Siguiendo los lineamientos metodológicos del curso, se implementó la aplicación móvil del proyecto "
                "(directorio mobile_app/ e iniciador INICIAR_APP_MOVIL.bat) bajo una arquitectura Progressive Web App (PWA) "
                "multiplataforma compatible con dispositivos Android e iOS en tiempo real. La aplicación móvil no introduce "
                "operaciones ajenas al diseño experimental ni altera la lógica de seguridad, sino que permite consultar, "
                "monitorear en vivo (10 Hz), visualizar reportes de los 36 ensayos físicos y configurar los parámetros ya "
                "definidos en la plataforma (conmutación entre arquitecturas A1_CENTRALIZED y A2_EDGE, regímenes de red B1/B2/B3 "
                "y pruebas PING_RTT)."
            )
            p2 = p.insert_paragraph_before(
                "Para garantizar la entrega de alertas al usuario incluso cuando se interrumpe la conexión a Internet o cae "
                "el broker MQTT (condición B3), la aplicación móvil implementa un esquema de comunicación híbrido: (i) recepción "
                "primaria mediante MQTT/WebSockets desde EMQX cuando la red está disponible (B1 y B2), y (ii) canal directo local "
                "y soporte de emparejamiento Bluetooth Low Energy (Web Bluetooth API / enlace directo al nodo ESP32) como vía "
                "de respaldo sin Internet. De acuerdo con el criterio metodológico de separación de alcances, esta aplicación "
                "móvil se documenta en el presente informe técnico del proyecto para su demostración funcional en vivo, "
                "manteniendo el artículo científico (Paper JART) enfocado estrictamente en las métricas evaluadas (I1–I8)."
            )
            break

    for dest in [REPO_DIR / "Grupo_5_-_Examen_Parcial_U2.docx", SENSOR_DIR / "Grupo_5_-_Examen_Parcial_U2.docx"]:
        doc.save(str(dest))
    print("[+] Added Section 4.8 (Mobile App + BLE/Local Offline Alerting) to Grupo_5_-_Examen_Parcial_U2.docx")


if __name__ == "__main__":
    update_informe_with_mobile_app()
