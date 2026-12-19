import csv
import html
import io
import os
import urllib.request
from playwright.sync_api import sync_playwright

SHEET_CSV_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "1qLCUCc8P88gSvg_bKV_b1TVdRwv_EXWUu3poVmb6mRo/export?format=csv&gid=0"
)
OUTPUT_DIR = "redes"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def limpiar_campo(row, clave):
    return html.escape(str(row.get(clave) or "").strip())


def build_html(row, is_story=False):
    width = 1080
    height = 1920 if is_story else 1350
    pad_top = 240 if is_story else 90
    pad_bottom = 260 if is_story else 80
    title_size = 64 if is_story else 54
    card_font = 32 if is_story else 29
    gap_cards = 34 if is_story else 24

    categoria = limpiar_campo(row, "categoria")
    titulo = limpiar_campo(row, "titulo")
    punto_1 = limpiar_campo(row, "punto_1")
    punto_2 = limpiar_campo(row, "punto_2")
    punto_3 = limpiar_campo(row, "punto_3")

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {width}px;
    height: {height}px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: radial-gradient(circle at 50% 15%, #162a4d 0%, #0b1426 55%, #060b16 100%);
    color: #ffffff;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: {pad_top}px 72px {pad_bottom}px 72px;
  }}
  .header {{
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 20px;
  }}
  .handle {{
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #cbd5e1;
    font-size: 24px;
    font-weight: 600;
    padding: 8px 24px;
    border-radius: 999px;
  }}
  .badge {{
    background: #fbbf24;
    color: #0b1426;
    font-size: 24px;
    font-weight: 800;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    padding: 10px 26px;
    border-radius: 10px;
  }}
  h1 {{
    font-size: {title_size}px;
    font-weight: 900;
    line-height: 1.12;
    letter-spacing: -0.5px;
    max-width: 920px;
    margin-top: 6px;
  }}
  .cards {{
    display: flex;
    flex-direction: column;
    gap: {gap_cards}px;
    margin: auto 0;
  }}
  .card {{
    background: rgba(15, 29, 54, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 22px;
    padding: 32px 34px;
    display: flex;
    align-items: center;
    gap: 28px;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.25);
  }}
  .num {{
    min-width: 78px;
    height: 78px;
    background: #fbbf24;
    color: #0b1426;
    border-radius: 16px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 36px;
    font-weight: 900;
  }}
  .text {{
    font-size: {card_font}px;
    line-height: 1.35;
    color: #f1f5f9;
    font-weight: 500;
  }}
  .footer {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-top: 1px solid rgba(255, 255, 255, 0.12);
    padding-top: 28px;
  }}
  .cta {{
    border: 2px solid #fbbf24;
    color: #ffffff;
    font-size: 24px;
    font-weight: 800;
    padding: 12px 26px;
    border-radius: 12px;
    letter-spacing: 0.8px;
  }}
  .brand {{
    text-align: right;
  }}
  .brand-main {{
    font-size: 26px;
    font-weight: 900;
    color: #ffffff;
  }}
  .brand-main span {{
    color: #38bdf8;
  }}
  .brand-sub {{
    font-size: 16px;
    color: #94a3b8;
    letter-spacing: 1.5px;
    margin-top: 2px;
  }}
</style>
</head>
<body>
  <div class="header">
    <div class="handle">@jiu_jitsu.es</div>
    <div class="badge">{categoria}</div>
    <h1>{titulo}</h1>
  </div>

  <div class="cards">
    <div class="card">
      <div class="num">01</div>
      <div class="text">{punto_1}</div>
    </div>
    <div class="card">
      <div class="num">02</div>
      <div class="text">{punto_2}</div>
    </div>
    <div class="card">
      <div class="num">03</div>
      <div class="text">{punto_3}</div>
    </div>
  </div>

  <div class="footer">
    <div class="cta">JIU-JITSU.ES</div>
    <div class="brand">
      <div class="brand-main">JIU-JITSU<span>.ES</span></div>
      <div class="brand-sub">COMUNIDAD ONLINE</div>
    </div>
  </div>
</body>
</html>"""


def main():
    req = urllib.request.Request(SHEET_CSV_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        csv_text = resp.read().decode("utf-8")

    rows = list(csv.DictReader(io.StringIO(csv_text)))
    aprobados = [r for r in rows if r.get("estado", "").strip().upper() == "APROBADO"]

    if not aprobados:
        print("No hay filas con estado APROBADO.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        for row in aprobados:
            post_id = row["id"].strip().zfill(2)

            # Placa Feed (1080x1350)
            page.set_viewport_size({"width": 1080, "height": 1350})
            page.set_content(build_html(row, is_story=False))
            feed_path = os.path.join(OUTPUT_DIR, f"educativo-{post_id}.jpeg")
            page.screenshot(path=feed_path, type="jpeg", quality=92)

            # Placa Story (1080x1920)
            page.set_viewport_size({"width": 1080, "height": 1920})
            page.set_content(build_html(row, is_story=True))
            story_path = os.path.join(OUTPUT_DIR, f"educativo-{post_id}-story.jpeg")
            page.screenshot(path=story_path, type="jpeg", quality=92)

            print(f"Generadas placas para ID {post_id}")

        browser.close()


if __name__ == "__main__":
    main()
