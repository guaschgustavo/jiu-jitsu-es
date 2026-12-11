import json
import os
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright

JSON_PATH = "torneos.json"
OUT_FEED = "redes/torneos.jpeg"
OUT_STORY = "redes/torneos-story.jpeg"

MESES = ["", "ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"]
MESES_LARGO = ["", "ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO",
               "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"]

def cargar_torneos_proximos():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    torneos = data if isinstance(data, list) else data.get("torneos", [])
    hoy = datetime.now().date()
    limite = hoy + timedelta(days=14)

    filtrados = []
    for t in torneos:
        fecha_str = t.get("fecha", "")[:10]
        try:
            fecha_dt = datetime.strptime(fecha_str, "%Y-%m-%d").date()
        except ValueError:
            continue
        if hoy <= fecha_dt <= limite:
            t["_dt"] = fecha_dt
            filtrados.append(t)

    filtrados.sort(key=lambda x: x["_dt"])
    return filtrados

def formatear_modalidad(t):
    mod = t.get("modalidad") or t.get("modalidades") or t.get("categorias") or ""
    if isinstance(mod, list):
        return " / ".join(mod)
    return str(mod)

def construir_html(torneos, es_story=False):
    max_items = 7 if es_story else 5
    visibles = torneos[:max_items]
    extra = len(torneos) - len(visibles)

    primer_dt = visibles[0]["_dt"]
    ultimo_dt = visibles[-1]["_dt"]
    rango_texto = (
        f"{primer_dt.day} AL {ultimo_dt.day} DE {MESES_LARGO[ultimo_dt.month]}"
        if primer_dt.month == ultimo_dt.month
        else f"{primer_dt.day} {MESES[primer_dt.month]} AL {ultimo_dt.day} {MESES[ultimo_dt.month]}"
    )

    cards_html = ""
    for t in visibles:
        dt = t["_dt"]
        nombre = t.get("nombre") or t.get("titulo") or "Torneo BJJ"
        ciudad = t.get("ciudad") or t.get("ubicacion") or t.get("lugar") or "España"
        mod = formatear_modalidad(t)
        detalle = f"{ciudad} • {mod}" if mod else ciudad

        cards_html += f"""
        <div class="card">
            <div class="date-box">
                <span class="day">{dt.day:02d}</span>
                <span class="month">{MESES[dt.month]}</span>
            </div>
            <div class="info">
                <div class="title">{nombre}</div>
                <div class="meta">📍 {detalle}</div>
            </div>
        </div>
        """

    palabra = "torneo" if extra == 1 else "torneos"
    extra_html = f'<div class="extra">+ {extra} {palabra} más en www.jiu-jitsu.es</div>' if extra > 0 else ""

    width, height = (1080, 1920) if es_story else (1080, 1080)
    pad_top = "140px" if es_story else "32px"
    pad_bottom = "130px" if es_story else "30px"
    card_pad = "22px 26px" if es_story else "12px 18px"
    gap_list = "18px" if es_story else "12px"
    title_size = "32px" if es_story else "25px"
    h1_size = "74px" if es_story else "64px"
    date_size = "86px" if es_story else "74px"

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Arial, sans-serif; }}
  body {{
    width: {width}px; height: {height}px;
    background: radial-gradient(circle at 80% 10%, #1d3557 0%, #0b1628 45%, #060c17 100%);
    color: #ffffff;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: {pad_top} 52px {pad_bottom} 52px;
    position: relative; overflow: hidden;
  }}
  .header {{ text-align: center; }}
  .handle {{
    display: inline-block; background: rgba(255,255,255,0.08);
    border: 1px solid rgba(255,255,255,0.18); border-radius: 999px;
    padding: 6px 24px; font-size: 22px; font-weight: 600; color: #e2e8f0; margin-bottom: 12px;
  }}
  h1 {{ font-size: {h1_size}; font-weight: 900; letter-spacing: 1px; line-height: 1.05; }}
  .sub-bar {{
    display: inline-block; margin-top: 10px;
    background: linear-gradient(90deg, #f5b700, #ffd166);
    color: #0b1628; font-weight: 900; font-size: 24px;
    padding: 8px 26px; border-radius: 8px; letter-spacing: 0.5px;
  }}
  .rango {{ margin-top: 10px; font-size: 21px; font-weight: 700; color: #cbd5e1; letter-spacing: 1px; }}
  .list {{ display: flex; flex-direction: column; gap: {gap_list}; margin: 16px 0; flex-grow: 1; justify-content: center; }}
  .card {{
    display: flex; align-items: center; gap: 20px;
    background: rgba(15, 30, 56, 0.85);
    border: 2px solid rgba(56, 139, 253, 0.35);
    border-radius: 16px; padding: {card_pad};
  }}
  .date-box {{
    min-width: 84px; height: {date_size}; border-radius: 12px;
    background: linear-gradient(180deg, #ffd166, #f5b700);
    color: #0b1628; display: flex; flex-direction: column;
    align-items: center; justify-content: center; flex-shrink: 0;
  }}
  .day {{ font-size: 36px; font-weight: 900; line-height: 1; }}
  .month {{ font-size: 18px; font-weight: 800; margin-top: 2px; }}
  .info {{ overflow: hidden; }}
  .title {{
    font-size: {title_size}; font-weight: 800; color: #ffffff;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .meta {{ font-size: 19px; color: #cbd5e1; margin-top: 4px; }}
  .extra {{ text-align: center; font-size: 20px; color: #ffd166; font-weight: 700; margin-top: 4px; }}
  .footer {{
    border-top: 2px solid rgba(255,255,255,0.12); padding-top: 16px;
    display: flex; justify-content: space-between; align-items: center;
  }}
  .url-box {{
    border: 2px solid #f5b700; border-radius: 10px; padding: 8px 24px;
    font-size: 26px; font-weight: 900; color: #ffffff; letter-spacing: 1px;
  }}
  .brand {{ font-size: 24px; font-weight: 900; text-align: right; }}
  .brand span {{ color: #38bdf8; }}
  .brand small {{ display: block; font-size: 13px; font-weight: 600; color: #94a3b8; letter-spacing: 1.5px; }}
</style>
</head>
<body>
  <div class="header">
    <div class="handle">@jiu_jitsu_es</div>
    <h1>AGENDA DE TORNEOS</h1>
    <div class="sub-bar">PRÓXIMAS FECHAS • JIU-JITSU EN ESPAÑA</div>
    <div class="rango">{rango_texto} • {ultimo_dt.year}</div>
  </div>
  <div class="list">
    {cards_html}
    {extra_html}
  </div>
  <div class="footer">
    <div class="url-box">WWW.JIU-JITSU.ES</div>
    <div class="brand">JIU-JITSU<span>.ES</span><small>COMUNIDAD ONLINE</small></div>
  </div>
</body>
</html>"""

def main():
    torneos = cargar_torneos_proximos()
    if not torneos:
        print("No hay torneos en los próximos 14 días. No se actualizan las placas.")
        return

    os.makedirs("redes", exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # 1. Placa Feed (1080x1080)
        page_feed = browser.new_page(viewport={"width": 1080, "height": 1080})
        page_feed.set_content(construir_html(torneos, es_story=False))
        page_feed.screenshot(path=OUT_FEED, type="jpeg", quality=92)

        # 2. Placa Story (1080x1920)
        page_story = browser.new_page(viewport={"width": 1080, "height": 1920})
        page_story.set_content(construir_html(torneos, es_story=True))
        page_story.screenshot(path=OUT_STORY, type="jpeg", quality=92)

        browser.close()
    print(f"Placas generadas con {len(torneos)} torneos.")

if __name__ == "__main__":
    main()
