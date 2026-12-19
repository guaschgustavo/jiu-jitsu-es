import html
import json
import os
import re
import unicodedata
from datetime import date

MESES_CORTOS = ["", "Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]

CIUDADES_TOP_5 = [
    {
        "slug": "madrid",
        "nombre": "Madrid",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Madrid | Mapa y Horarios",
        "descripcion": "Explora las academias de Jiu-Jitsu Brasileño (BJJ) y Grappling en Madrid por zona. Compara horarios, entrenamientos Gi y No-Gi y pide tu clase de prueba.",
        "lat": 40.4168,
        "lng": -3.7038,
        "zoom": 11,
        "match_provincias": ["madrid"],
        "match_ciudades": ["madrid", "las rozas", "las-rozas-de-madrid", "alcobendas", "mostoles", "leganes", "arganda", "arganda del rey"]
    },
    {
        "slug": "barcelona",
        "nombre": "Barcelona",
        "titulo": "Academias de BJJ en Barcelona | Jiu-Jitsu, Mapa y Clases",
        "descripcion": "Guía de academias de Brazilian Jiu-Jitsu (BJJ) y Grappling en Barcelona, Badalona, Sabadell y Terrassa. Mapa, horarios, open mats y clase de prueba.",
        "lat": 41.3874,
        "lng": 2.1686,
        "zoom": 11,
        "match_provincias": ["barcelona"],
        "match_ciudades": [
            "barcelona", "badalona", "sabadell", "terrassa",
            "castelldefels", "el papiol", "el-papiol",
            "llinars del valles", "llinars-del-valles",
            "hospitalet", "sant cugat", "mataro", "granollers"
        ]
    },
    {
        "slug": "valencia",
        "nombre": "Valencia",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Valencia | Mapa y Clases",
        "descripcion": "Directorio de academias de Jiu-Jitsu Brasileño (BJJ) y Grappling en Valencia. Consulta ubicaciones en el mapa, horarios, Gi/No-Gi y pide tu clase de prueba.",
        "lat": 39.4699,
        "lng": -0.3763,
        "zoom": 12,
        "match_provincias": ["valencia"],
        "match_ciudades": ["valencia", "quart de poblet", "quart-de-poblet"]
    },
    {
        "slug": "sevilla",
        "nombre": "Sevilla",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Sevilla | Mapa y Clases",
        "descripcion": "Directorio de academias de Jiu-Jitsu Brasileño (BJJ) y Grappling en Sevilla. Consulta ubicaciones en el mapa, horarios, Gi/No-Gi y pide tu clase de prueba.",
        "lat": 37.3891,
        "lng": -5.9845,
        "zoom": 12,
        "match_provincias": ["sevilla"],
        "match_ciudades": ["sevilla"]
    },
    {
        "slug": "malaga",
        "nombre": "Málaga",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Málaga | Mapa y Clases",
        "descripcion": "Encuentra academias de Jiu-Jitsu Brasileño (BJJ) en Málaga, Marbella y Fuengirola. Mapa actualizado, horarios para principiantes y clase de prueba.",
        "lat": 36.7213,
        "lng": -4.4214,
        "zoom": 10,
        "match_provincias": ["malaga"],
        "match_ciudades": ["malaga", "torremolinos", "marbella", "fuengirola", "antequera"]
    },
    {
        "slug": "zaragoza",
        "nombre": "Zaragoza",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Zaragoza | Mapa y Clases",
        "descripcion": "Directorio de academias de Jiu-Jitsu Brasileño (BJJ) y Grappling en Zaragoza. Consulta ubicaciones en el mapa, horarios, Gi/No-Gi y pide tu clase de prueba.",
        "lat": 41.6488,
        "lng": -0.8891,
        "zoom": 12,
        "match_provincias": ["zaragoza"],
        "match_ciudades": ["zaragoza"]
    },
    {
        "slug": "bilbao",
        "nombre": "Bilbao",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Bilbao | Mapa y Clases",
        "descripcion": "Directorio de academias de Jiu-Jitsu Brasileño (BJJ) y Grappling en Bilbao, Barakaldo y Getxo. Ubicaciones en el mapa, horarios y clase de prueba.",
        "lat": 43.2630,
        "lng": -2.9350,
        "zoom": 11,
        "match_provincias": ["vizcaya", "bizkaia"],
        "match_ciudades": ["bilbao", "barakaldo", "getxo", "portugalete", "santurtzi", "leioa", "mungia", "zamudio"]
    },
    {
        "slug": "alicante",
        "nombre": "Alicante",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Alicante | Mapa y Clases",
        "descripcion": "Descubre las escuelas de Jiu-Jitsu Brasileño (BJJ) en Alicante, Elche y Benidorm. Mapa interactivo, horarios Gi/No-Gi y clase de prueba.",
        "lat": 38.3452,
        "lng": -0.4810,
        "zoom": 10,
        "match_provincias": ["alicante", "alacant"],
        "match_ciudades": ["alicante", "elche", "benidorm", "san vicente del raspeig", "san-vicente-del-raspeig", "torrevieja", "altea", "mutxamel"]
    },
    {
        "slug": "murcia",
        "nombre": "Murcia",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Murcia | Mapa y Clases",
        "descripcion": "Directorio de academias de Jiu-Jitsu Brasileño (BJJ) y Grappling en Murcia y Cartagena. Ubicaciones en el mapa, horarios y pide tu clase de prueba.",
        "lat": 37.9922,
        "lng": -1.1307,
        "zoom": 11,
        "match_provincias": ["murcia"],
        "match_ciudades": ["murcia", "cartagena", "molina de segura", "molina-de-segura", "alcantarilla", "archena", "villanueva del rio segura"]
    },
    {
        "slug": "mallorca",
        "nombre": "Mallorca",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Mallorca | Mapa y Clases",
        "descripcion": "Directorio de academias de Jiu-Jitsu Brasileño (BJJ) y Grappling en Palma de Mallorca. Ubicaciones en el mapa, horarios, open mats y clase de prueba.",
        "lat": 39.5696,
        "lng": 2.6502,
        "zoom": 10,
        "match_provincias": ["islas baleares - mallorca", "mallorca"],
        "match_ciudades": ["palma de mallorca", "palma-de-mallorca", "mallorca", "calvia", "inca", "manacor", "marratxi", "llucmajor"]
    },
    {
        "slug": "granada",
        "nombre": "Granada",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Granada | Mapa y Clases",
        "descripcion": "Directorio de academias de Jiu-Jitsu Brasileño (BJJ) y Grappling en Granada. Consulta ubicaciones en el mapa, horarios, Gi/No-Gi y pide tu clase de prueba.",
        "lat": 37.1773,
        "lng": -3.5986,
        "zoom": 12,
        "match_provincias": ["granada"],
        "match_ciudades": ["granada", "armilla", "maracena"]
    },
    {
        "slug": "salamanca",
        "nombre": "Salamanca",
        "titulo": "Academias de BJJ y Jiu-Jitsu en Salamanca | Mapa y Clases",
        "descripcion": "Directorio de academias de Jiu-Jitsu Brasileño (BJJ) y Grappling en Salamanca. Consulta ubicaciones en el mapa, horarios, Gi/No-Gi y pide tu clase de prueba.",
        "lat": 40.9701,
        "lng": -5.6635,
        "zoom": 12,
        "match_provincias": ["salamanca"],
        "match_ciudades": ["salamanca"]
    }
]


def normalizar_texto(texto):
    texto = str(texto or "").strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-z0-9\s-]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def contiene_termino(texto_norm, termino):
    term_norm = normalizar_texto(termino).replace("-", " ")
    if not term_norm:
        return False
    base = texto_norm.replace("-", " ")
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(term_norm)}(?![a-z0-9])", base))


def formatear_fecha_iso(fecha_iso):
    texto = str(fecha_iso or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", texto)
    if not m:
        return texto
    anio, mes, dia = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if 1 <= mes <= 12:
        return f"{dia:02d} {MESES_CORTOS[mes]} {anio}"
    return texto


def cargar_json(ruta):
    if not os.path.exists(ruta):
        return []
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def filtrar_academias(academias, cfg):
    provs_norm = {normalizar_texto(p) for p in cfg["match_provincias"]}
    ciudades_slug_norm = {normalizar_texto(c) for c in cfg["match_ciudades"]}

    resultado = []
    for a in academias:
        prov = normalizar_texto(a.get("provincia", ""))
        c_slug = normalizar_texto(a.get("ciudad_slug", ""))
        ciudad = normalizar_texto(a.get("ciudad", ""))
        if (
            prov in provs_norm
            or c_slug in ciudades_slug_norm
            or any(contiene_termino(ciudad, m) for m in cfg["match_ciudades"])
        ):
            resultado.append(a)
    # Ordenar: destacadas primero, luego por rating
    resultado.sort(key=lambda x: (not x.get("destacada_premium", False), -(x.get("rating", {}).get("valor", 0))))
    return resultado


def filtrar_torneos(torneos, cfg):
    hoy = date.today().isoformat()
    terminos = cfg["match_ciudades"] + cfg["match_provincias"]
    resultado = []
    for t in torneos:
        if str(t.get("fecha", "")) < hoy:
            continue
        texto = normalizar_texto(f"{t.get('ciudad', '')} {t.get('recinto', '')} {t.get('nombre', '')}")
        if any(contiene_termino(texto, m) for m in terminos):
            resultado.append(t)
    resultado.sort(key=lambda x: x.get("fecha", "9999-12-31"))
    return resultado


def generar_html_ciudad(cfg, academias_ciudad, torneos_ciudad, total_torneos_vigentes=0):
    nombre = cfg["nombre"]
    slug = cfg["slug"]
    url_canonica = f"https://jiu-jitsu.es/{slug}/"

    # Tarjetas de academias
    cards_html = []
    marcadores = []
    for a in academias_ciudad:
        nom = html.escape(a.get("nombre", ""))
        dir_txt = html.escape(a.get("direccion", ""))
        coach = html.escape(a.get("head_coach", "Instructor Certificado"))
        horarios = html.escape(a.get("horarios_resumen", "Consultar horarios"))
        mods = "".join(
            f'<span class="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">{html.escape(m)}</span>'
            for m in a.get("modalidades", [])
        )
        rating = a.get("rating", {}).get("valor", 4.9)
        contacto = a.get("contacto", {})
        wa = contacto.get("whatsapp", "")
        web = contacto.get("web", "")

        btn_wa = f'<a href="https://wa.me/{wa}" target="_blank" rel="noopener" class="px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition">WhatsApp</a>' if wa else ""
        btn_web = f'<a href="{html.escape(web)}" target="_blank" rel="noopener" class="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-amber-400 text-xs font-bold border border-slate-700 transition">Web / Info ↗</a>' if web else ""

        cards_html.append(f"""
        <article class="bg-slate-900/90 border border-slate-800 rounded-xl p-5 flex flex-col justify-between hover:border-amber-500/40 transition">
          <div>
            <div class="flex items-center justify-between gap-2 mb-2">
              <span class="text-xs font-bold uppercase px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20">{html.escape(a.get("ciudad", nombre))}</span>
              <span class="text-xs font-semibold text-amber-400">★ {rating}</span>
            </div>
            <h3 class="text-lg font-bold text-white mb-1">{nom}</h3>
            <p class="text-xs text-slate-400 mb-2">🥋 Coach: {coach}</p>
            <p class="text-xs text-slate-400 mb-3">📍 {dir_txt}</p>
            <p class="text-xs text-slate-500 mb-3">🕒 {horarios}</p>
            <div class="flex flex-wrap gap-1.5 mb-4">{mods}</div>
          </div>
          <div class="pt-3 border-t border-slate-800 flex items-center gap-2">
            {btn_wa}
            {btn_web}
          </div>
        </article>
        """)

        coords = a.get("coordenadas", {})
        if coords.get("lat") and coords.get("lng"):
            marcadores.append({
                "nombre": a.get("nombre", ""),
                "lat": coords["lat"],
                "lng": coords["lng"],
                "direccion": a.get("direccion", "")
            })

    # Tarjetas de torneos locales
    if torneos_ciudad:
        tarjetas_torneos = []
        for t in torneos_ciudad:
            ciudad_t = str(t.get("ciudad") or nombre).strip()
            recinto_t = str(t.get("recinto") or "").strip()
            if recinto_t and normalizar_texto(ciudad_t) not in normalizar_texto(recinto_t):
                ubicacion_t = f"{ciudad_t} · {recinto_t}"
            else:
                ubicacion_t = recinto_t or ciudad_t
            fecha_legible = formatear_fecha_iso(t.get("fecha", ""))
            tarjetas_torneos.append(f"""
        <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-5 flex flex-col justify-between">
          <div>
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold uppercase px-2 py-0.5 rounded bg-amber-500/10 text-amber-400">{html.escape(t.get("circuito", "BJJ"))}</span>
              <span class="text-xs text-slate-300">📅 {html.escape(fecha_legible)}</span>
            </div>
            <h3 class="text-base font-bold text-white mb-1">{html.escape(t.get("nombre", ""))}</h3>
            <p class="text-xs text-slate-400 mb-3">📍 {html.escape(ubicacion_t)}</p>
          </div>
          <a href="{html.escape(t.get("enlace", "https://jiu-jitsu.es/#torneos"))}" target="_blank" rel="noopener" class="text-xs font-bold text-amber-400 hover:text-amber-300">Calendario Oficial ↗</a>
        </div>
        """)
        torneos_html = "".join(tarjetas_torneos)
    else:
        cta_torneos = (
            f"Ver los {total_torneos_vigentes} torneos en toda España →"
            if total_torneos_vigentes > 0
            else "Ver todos los torneos en España →"
        )
        torneos_html = f'<p class="text-sm text-slate-400 col-span-full">No hay torneos confirmados próximamente en {nombre}. <a href="/#torneos" class="text-amber-400 underline">{cta_torneos}</a></p>'

    # Enlaces a las otras ciudades
    otras_ciudades = "".join(
        f'<a href="/{c["slug"]}/" class="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 hover:border-amber-500/50 text-xs font-semibold text-slate-300 hover:text-amber-400 transition">BJJ en {c["nombre"]}</a>'
        for c in CIUDADES_TOP_5 if c["slug"] != slug
    )

    texto_conteo = "1 academia verificada" if len(academias_ciudad) == 1 else f"{len(academias_ciudad)} academias verificadas"

    schema_json = json.dumps({
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"Academias de Jiu-Jitsu Brasileño en {nombre}",
        "url": url_canonica,
        "numberOfItems": len(academias_ciudad),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "name": a.get("nombre", ""),
                "url": a.get("contacto", {}).get("web") or url_canonica
            }
            for i, a in enumerate(academias_ciudad)
        ]
    }, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="es" class="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(cfg["titulo"])}</title>
  <meta name="description" content="{html.escape(cfg["descripcion"])}">
  <link rel="canonical" href="{url_canonica}">
  <!-- Open Graph / WhatsApp / Instagram Preview -->
  <meta property="og:type" content="website">
  <meta property="og:locale" content="es_ES">
  <meta property="og:site_name" content="JIU-JITSU.ES">
  <meta property="og:title" content="{html.escape(cfg["titulo"])}">
  <meta property="og:description" content="{html.escape(cfg["descripcion"])}">
  <meta property="og:url" content="{url_canonica}">
  <meta property="og:image" content="https://jiu-jitsu.es/og-image.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="JIU-JITSU.ES — Academias y Torneos de BJJ en {html.escape(nombre)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(cfg["titulo"])}">
  <meta name="twitter:description" content="{html.escape(cfg["descripcion"])}">
  <meta name="twitter:image" content="https://jiu-jitsu.es/og-image.jpg">
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%230b0f19'/%3E%3Ctext x='50%25' y='54%25' dominant-baseline='middle' text-anchor='middle' font-family='Arial,sans-serif' font-weight='800' font-size='26' fill='%23f59e0b'%3EBJJ%3C/text%3E%3C/svg%3E">
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script type="application/ld+json">{schema_json}</script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Oswald:wght@600;700&display=swap" rel="stylesheet">
</head>
<body style="font-family: 'Inter', sans-serif;" class="bg-slate-950 text-slate-100 min-h-screen flex flex-col">

  <header class="border-b border-slate-800 bg-slate-950/90 sticky top-0 z-50 backdrop-blur">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
      <a href="/" class="flex flex-col items-center leading-none group">
        <span style="font-family: 'Oswald', sans-serif;" class="text-3xl font-bold tracking-tight text-white">JIU-JITSU<span class="text-sky-500">.ES</span></span>
        <span class="text-[10px] font-semibold tracking-[0.22em] text-slate-400 uppercase mt-1">COMUNIDAD ONLINE</span>
      </a>
      <nav class="flex items-center gap-4 text-xs sm:text-sm font-semibold text-slate-300">
        <a href="/" class="hover:text-amber-400 transition">Directorio España</a>
        <a href="/#torneos" class="hover:text-amber-400 transition">Torneos</a>
        <a href="/#guias" class="hover:text-amber-400 transition">Pesos IBJJF</a>
      </nav>
    </div>
  </header>

  <main class="max-w-6xl mx-auto px-4 py-10 flex-1 w-full">
    <nav class="text-xs text-slate-400 mb-4">
      <a href="/" class="hover:text-amber-400">Inicio</a> / <span class="text-slate-200">Academias BJJ en {nombre}</span>
    </nav>

    <h1 class="text-3xl sm:text-4xl font-black text-white mb-3">
      Academias de Jiu-Jitsu Brasileño (BJJ) en <span class="text-amber-400">{nombre}</span>
    </h1>
    <p class="text-slate-400 text-sm sm:text-base max-w-3xl mb-8">
      Encuentra dónde entrenar Gi, No-Gi y Grappling en {nombre} y su área metropolitana. Actualmente listamos <strong class="text-white">{texto_conteo}</strong> con ubicación exacta y contacto directo.
    </p>

    <section class="mb-10">
      <div id="mapa-ciudad" class="w-full h-80 sm:h-96 rounded-2xl border border-slate-800 z-10"></div>
    </section>

    <section class="mb-12">
      <h2 class="text-2xl font-bold text-white mb-5">Listado de Academias en {nombre}</h2>
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {"".join(cards_html)}
      </div>
    </section>

    <section class="mb-12">
      <h2 class="text-2xl font-bold text-white mb-5">Próximos Torneos de BJJ en {nombre}</h2>
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {torneos_html}
      </div>
    </section>

    <section class="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 mb-10">
      <h2 class="text-lg font-bold text-white mb-3">Preguntas frecuentes sobre entrenar BJJ en {nombre}</h2>
      <div class="space-y-3 text-sm text-slate-400">
        <p><strong class="text-slate-200">¿Puedo probar una clase gratis?</strong> La mayoría de las academias de {nombre} en nuestro directorio ofrecen una primera clase de prueba sin compromiso para principiantes.</p>
        <p><strong class="text-slate-200">¿Necesito kimono (Gi) el primer día?</strong> No hace falta comprar un Gi antes de empezar; muchas escuelas prestan kimono o te permiten probar en clase de No-Gi (Grappling) con ropa deportiva.</p>
        <p><strong class="text-slate-200">¿Falta tu academia en {nombre}?</strong> <a href="/" class="text-amber-400 underline">Envíanos los datos gratis desde la portada de JIU-JITSU.ES</a>.</p>
      </div>
    </section>

    <section class="border-t border-slate-800 pt-8">
      <h3 class="text-sm font-bold text-slate-300 mb-3">Explorar otras ciudades de España:</h3>
      <div class="flex flex-wrap gap-2">
        {otras_ciudades}
        <a href="/" class="px-3 py-1.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs font-bold text-amber-400 hover:bg-amber-500/20 transition">Ver mapa completo de España →</a>
      </div>
    </section>
  </main>

  <footer class="border-t border-slate-800 py-6 text-center text-xs text-slate-500">
    © 2026 JIU-JITSU.ES — Directorio Oficial de Jiu-Jitsu Brasileño y Grappling en España
  </footer>

  <script>
    const marcadores = {json.dumps(marcadores, ensure_ascii=False)};
    const map = L.map('mapa-ciudad').setView([{cfg["lat"]}, {cfg["lng"]}], {cfg["zoom"]});
    L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
      attribution: '© OpenStreetMap contributors'
    }}).addTo(map);
    marcadores.forEach(m => {{
      L.marker([m.lat, m.lng]).addTo(map).bindPopup(`<b>${{m.nombre}}</b><br>${{m.direccion}}`);
    }});
  </script>
</body>
</html>
"""


def actualizar_sitemap():
    hoy = date.today().isoformat()
    urls = ["https://jiu-jitsu.es/"] + [f"https://jiu-jitsu.es/{c['slug']}/" for c in CIUDADES_TOP_5]
    bloques = "\n".join(f"""  <url>
    <loc>{u}</loc>
    <lastmod>{hoy}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>{"1.0" if u == "https://jiu-jitsu.es/" else "0.8"}</priority>
  </url>""" for u in urls)

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{bloques}
</urlset>
"""
    with open("sitemap.xml", "w", encoding="utf-8") as f:
        f.write(xml)


def main():
    academias = cargar_json("academias.json")
    torneos = cargar_json("torneos.json")
    hoy = date.today().isoformat()
    total_torneos_vigentes = sum(1 for t in torneos if str(t.get("fecha", "")) >= hoy)

    for cfg in CIUDADES_TOP_5:
        os.makedirs(cfg["slug"], exist_ok=True)
        ac_ciudad = filtrar_academias(academias, cfg)
        to_ciudad = filtrar_torneos(torneos, cfg)
        html_out = generar_html_ciudad(cfg, ac_ciudad, to_ciudad, total_torneos_vigentes=total_torneos_vigentes)
        with open(os.path.join(cfg["slug"], "index.html"), "w", encoding="utf-8") as f:
            f.write(html_out)
        print(f"✅ Generado /{cfg['slug']}/index.html ({len(ac_ciudad)} academias, {len(to_ciudad)} torneos)")

    actualizar_sitemap()
    print(f"✅ sitemap.xml actualizado con las {len(CIUDADES_TOP_5)} ciudades.")


if __name__ == "__main__":
    main()
