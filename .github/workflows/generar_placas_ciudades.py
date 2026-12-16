import json
import os
import glob
from PIL import Image, ImageDraw, ImageFont
from generar_ciudades import CIUDADES_TOP_5, cargar_json, filtrar_academias

# Colores oficiales de JIU-JITSU.ES
BG_DARK = (11, 15, 25)        # #0b0f19
CARD_BG = (15, 23, 42)        # #0f172a
BORDER = (51, 65, 85)         # #334155
AMBER = (245, 158, 11)        # #f59e0b
AMBER_LIGHT = (251, 191, 36)  # #fbbf24
AMBER_BG = (45, 32, 16)
SKY = (14, 165, 233)          # #0ea5e9
WHITE = (248, 250, 252)       # #f8fafc
SLATE_300 = (203, 213, 225)
SLATE_400 = (148, 163, 184)

def buscar_fuente(preferidas):
    for p in preferidas:
        if os.path.exists(p):
            return p
    encontradas = glob.glob("/usr/share/fonts/**/*.ttf", recursive=True)
    return encontradas[0] if encontradas else None

FONT_BOLD = buscar_fuente([
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf"
])
FONT_REG = buscar_fuente([
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/arial.ttf"
])
FONT_SYM = buscar_fuente([
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    FONT_BOLD
])

def fnt(path, size):
    return ImageFont.truetype(path, size) if path else ImageFont.load_default()

def acortar(texto, max_len):
    texto = str(texto or "").strip()
    return texto if len(texto) <= max_len else texto[:max_len - 1].rstrip() + "…"

def dibujar_header(draw, W, badge_texto):
    # Logo JIU-JITSU.ES respetando margen superior de Instagram (y >= 190)
    f_logo = fnt(FONT_BOLD, 64)
    t1, t2 = "JIU-JITSU", ".ES"
    w1 = draw.textlength(t1, font=f_logo)
    w2 = draw.textlength(t2, font=f_logo)
    sx = (W - (w1 + w2)) // 2
    draw.text((sx, 195), t1, font=f_logo, fill=WHITE)
    draw.text((sx + w1, 195), t2, font=f_logo, fill=SKY)
    draw.text((W // 2, 282), "COMUNIDAD ONLINE", font=fnt(FONT_BOLD, 22), fill=SLATE_400, anchor="mm")

    # Píldora superior
    f_pill = fnt(FONT_BOLD, 26)
    pw = draw.textlength(badge_texto, font=f_pill) + 68
    px0 = (W - pw) // 2
    draw.rounded_rectangle([px0, 330, px0 + pw, 392], radius=31, fill=AMBER_BG, outline=AMBER, width=2)
    draw.text((W // 2, 361), badge_texto, font=f_pill, fill=AMBER_LIGHT, anchor="mm")

def dibujar_footer(draw, W, H, texto_pie):
    # Respeta margen inferior de la barra de respuesta de Instagram (y <= H - 270)
    draw.text((W // 2, H - 335), "@jiu_jitsu.es", font=fnt(FONT_BOLD, 30), fill=SKY, anchor="mm")
    draw.text((W // 2, H - 282), texto_pie, font=fnt(FONT_REG, 26), fill=SLATE_300, anchor="mm")

def generar_historia_1(cfg):
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), BG_DARK)
    d = ImageDraw.Draw(img)
    nombre_mayus = cfg["nombre"].upper()

    dibujar_header(d, W, f"{nombre_mayus}  ·  ESPAÑA")

    d.text((W // 2, 500), "¿ENTRENAS BJJ", font=fnt(FONT_BOLD, 82), fill=WHITE, anchor="mm")
    d.text((W // 2, 595), "O GRAPPLING", font=fnt(FONT_BOLD, 82), fill=WHITE, anchor="mm")
    d.text((W // 2, 690), f"EN {nombre_mayus}?", font=fnt(FONT_BOLD, 84), fill=AMBER_LIGHT, anchor="mm")

    d.text((W // 2, 790), "Estamos actualizando el mapa oficial", font=fnt(FONT_REG, 34), fill=SLATE_300, anchor="mm")
    d.text((W // 2, 838), f"de tatamis en {cfg['nombre']}.", font=fnt(FONT_REG, 34), fill=SLATE_300, anchor="mm")

    # Zona central libre (y: 920 a 1360) para pegar el sticker nativo ENCUESTA de Instagram
    dibujar_footer(d, W, H, "Siguiente historia: ver todas las academias >>")
    return img

def generar_historia_2(cfg, academias_ciudad):
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), BG_DARK)
    d = ImageDraw.Draw(img)
    nombre_mayus = cfg["nombre"].upper()
    total = len(academias_ciudad)

    dibujar_header(d, W, "DIRECTORIO VERIFICADO")

    titulo_num = f"{total} ACADEMIA DE BJJ" if total == 1 else f"{total} ACADEMIAS DE BJJ"
    d.text((W // 2, 470), titulo_num, font=fnt(FONT_BOLD, 74), fill=WHITE, anchor="mm")
    d.text((W // 2, 555), f"EN {nombre_mayus}", font=fnt(FONT_BOLD, 82), fill=AMBER_LIGHT, anchor="mm")

    y = 635
    for a in academias_ciudad[:3]:
        nom = acortar(a.get("nombre", ""), 34)
        dir_txt = acortar(a.get("direccion", ""), 46)
        mods = " / ".join(a.get("modalidades", ["Gi", "No-Gi"])[:3])
        rat = a.get("rating", {}).get("valor", 4.9)

        d.rounded_rectangle([90, y, W - 90, y + 175], radius=24, fill=CARD_BG, outline=BORDER, width=2)
        d.rounded_rectangle([W - 235, y + 24, W - 120, y + 68], radius=12, fill=BG_DARK, outline=AMBER, width=2)
        d.text((W - 177, y + 46), f"★ {rat}", font=fnt(FONT_SYM, 24), fill=AMBER_LIGHT, anchor="mm")

        d.text((130, y + 48), nom, font=fnt(FONT_BOLD, 33), fill=WHITE, anchor="lm")
        d.text((130, y + 102), f"{dir_txt} · {mods}", font=fnt(FONT_REG, 24), fill=SLATE_400, anchor="lm")
        d.text((130, y + 142), "Clase de prueba disponible · WhatsApp directo", font=fnt(FONT_BOLD, 22), fill=SKY, anchor="lm")
        y += 196

    if total > 3:
        d.text((W // 2, y + 18), f"+ {total - 3} academias más disponibles en el mapa", font=fnt(FONT_BOLD, 26), fill=AMBER_LIGHT, anchor="mm")

    # Zona libre (y: 1270 a 1520) para sticker ENLACE (jiu-jitsu.es/ciudad/) y @menciones
    dibujar_footer(d, W, H, f"Ver mapa completo: jiu-jitsu.es/{cfg['slug']}/")
    return img

def generar_historia_3(cfg):
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), BG_DARK)
    d = ImageDraw.Draw(img)
    nombre_mayus = cfg["nombre"].upper()

    dibujar_header(d, W, "PARA PROFESORES Y CLUBES")

    d.text((W // 2, 490), "¿FALTA TU ACADEMIA", font=fnt(FONT_BOLD, 74), fill=WHITE, anchor="mm")
    d.text((W // 2, 580), f"EN {nombre_mayus}?", font=fnt(FONT_BOLD, 82), fill=AMBER_LIGHT, anchor="mm")

    d.rounded_rectangle([90, 670, W - 90, 1140], radius=28, fill=CARD_BG, outline=BORDER, width=2)
    beneficios = [
        ("1. Alta 100% gratuita", "Tu escuela visible en el mapa nacional de España."),
        ("2. Contacto sin intermediarios", "Botón directo a tu WhatsApp, Instagram y web."),
        ("3. Alumnos cerca de tu tatami", "Recibe consultas de clase de prueba cada semana."),
    ]
    by = 735
    for titulo_b, desc_b in beneficios:
        d.text((135, by), "✓", font=fnt(FONT_SYM, 34), fill=AMBER_LIGHT, anchor="lm")
        d.text((185, by), titulo_b, font=fnt(FONT_BOLD, 34), fill=AMBER_LIGHT, anchor="lm")
        d.text((185, by + 48), desc_b, font=fnt(FONT_REG, 27), fill=SLATE_300, anchor="lm")
        by += 135

    # Zona libre (y: 1200 a 1420) para sticker ENLACE (jiu-jitsu.es)
    dibujar_footer(d, W, H, "O escríbenos por DM a @jiu_jitsu.es")
    return img

def main():
    academias = cargar_json("academias.json")
    os.makedirs("redes/ciudades", exist_ok=True)

    for cfg in CIUDADES_TOP_5:
        carpeta = os.path.join("redes", "ciudades", cfg["slug"])
        os.makedirs(carpeta, exist_ok=True)
        ac_ciudad = filtrar_academias(academias, cfg)

        generar_historia_1(cfg).save(os.path.join(carpeta, "historia_1_encuesta.png"), optimize=True)
        generar_historia_2(cfg, ac_ciudad).save(os.path.join(carpeta, "historia_2_directorio.png"), optimize=True)
        generar_historia_3(cfg).save(os.path.join(carpeta, "historia_3_alta.png"), optimize=True)
        print(f"✅ Placas generadas para {cfg['nombre']} en {carpeta}/")

if __name__ == "__main__":
    main()
