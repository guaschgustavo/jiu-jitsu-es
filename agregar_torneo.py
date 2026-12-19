import json
import os
import re
import unicodedata
from datetime import datetime


def slugify(text):
    t = unicodedata.normalize("NFD", str(text or "")).encode("ascii", "ignore").decode("utf-8")
    t = re.sub(r"[^a-zA-Z0-9\s-]", "", t).strip().lower()
    return re.sub(r"[\s-]+", "-", t)


def pedir_fecha_valida():
    while True:
        fecha = input("Fecha en formato AAAA-MM-DD (ej. 2027-04-10): ").strip()
        try:
            datetime.strptime(fecha, "%Y-%m-%d")
            return fecha
        except ValueError:
            print("⚠️ Fecha inválida. Usá el formato AAAA-MM-DD (por ejemplo 2027-04-10).")


def main():
    print("=" * 62)
    print(" 🏆 AGREGAR NUEVO TORNEO MANUALMENTE - JIU-JITSU.ES")
    print("=" * 62)
    nombre = input("Nombre del Torneo (ej. Copa Valencia BJJ): ").strip()
    if not nombre:
        print("❌ El nombre del torneo no puede quedar vacío.")
        return

    fecha = pedir_fecha_valida()
    ciudad = input("Ciudad (ej. Valencia): ").strip() or "España"
    recinto = input("Recinto / Pabellón (ej. Velódromo Luis Puig): ").strip() or "Sede en Smoothcomp Oficial"
    circuito = input("Circuito (IBJJF / AJP Tour / ADCC / AEBJJ / Smoothcomp / Open) [Open]: ").strip() or "Open"
    mods_raw = input("Modalidades separadas por coma [Gi, No-Gi]: ").strip()
    modalidades = [m.strip() for m in mods_raw.split(",") if m.strip()] if mods_raw else ["Gi", "No-Gi"]
    enlace = (
        input("Link de inscripción (Smoothcomp / IBJJF / AJP): ").strip()
        or "https://smoothcomp.com/es/events/upcoming?countries=ES"
    )
    if enlace and not enlace.startswith("http"):
        enlace = "https://" + enlace

    if os.path.exists("torneos.json"):
        with open("torneos.json", "r", encoding="utf-8") as f:
            torneos = json.load(f)
    else:
        torneos = []

    existentes_ids = {str(t.get("id", "")).strip() for t in torneos}
    base_id = f"manual-{slugify(nombre)[:32]}-{fecha}"
    nuevo_id = base_id
    sufijo = 2
    while nuevo_id in existentes_ids:
        nuevo_id = f"{base_id}-{sufijo}"
        sufijo += 1

    torneos.append({
        "id": nuevo_id,
        "nombre": nombre,
        "fecha": fecha,
        "ciudad": ciudad,
        "recinto": recinto,
        "circuito": circuito,
        "modalidades": modalidades,
        "enlace": enlace,
        "manual": True,
    })

    torneos.sort(key=lambda x: x.get("fecha", "9999-12-31"))

    with open("torneos.json", "w", encoding="utf-8") as f:
        json.dump(torneos, f, ensure_ascii=False, indent=2)

    if os.path.exists("index.html"):
        with open("index.html", "r", encoding="utf-8") as f:
            html = f.read()
        torneos_js_str = json.dumps(torneos, ensure_ascii=False)
        html_nuevo = re.sub(
            r"const FALLBACK_TORNEOS = \[.*?\];",
            lambda _: f"const FALLBACK_TORNEOS = {torneos_js_str};",
            html,
            flags=re.DOTALL,
        )
        with open("index.html", "w", encoding="utf-8") as f:
            f.write(html_nuevo)

    print(f"\n✅ Torneo '{nombre}' ({fecha}) agregado con bandera manual: true.")
    print("ℹ️ Se mantendrá intacto en torneos.json ante futuras corridas de actualizar_smoothcomp.py hasta que pase su fecha.")
    input("Presioná ENTER para salir...")


if __name__ == "__main__":
    main()
