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
        "lat": 40.4168,
        "lng": -3.7038,
        "zoom": 11,
        "match_provincias": ["madrid"],
        "match_ciudades": ["madrid", "las rozas", "las-rozas-de-madrid", "alcobendas", "mostoles", "leganes", "arganda", "arganda del rey"],
        "zonas": "Chamartín, Malasaña, Retiro, Tetuán, Delicias, Las Rozas, Alcobendas y Móstoles",
        "intro_local": "Madrid concentra la mayor densidad de tatamis de España, con escuelas consolidadas en zonas como Chamartín, Malasaña, Retiro, Tetuán y Delicias, además de opciones en el área metropolitana (Las Rozas, Alcobendas y Móstoles). Es además sede habitual de grandes citas como el Madrid Spring Open IBJJF, Kimura Cup, Polaris Open y Grappling Industries."
    },
    {
        "slug": "barcelona",
        "nombre": "Barcelona",
        "lat": 41.3874,
        "lng": 2.1686,
        "zoom": 11,
        "match_provincias": ["barcelona"],
        "match_ciudades": [
            "barcelona", "badalona", "sabadell", "terrassa",
            "castelldefels", "el papiol", "el-papiol",
            "llinars del valles", "llinars-del-valles",
            "hospitalet", "sant cugat", "mataro", "granollers"
        ],
        "zonas": "Eixample, Poblenou, Sants, Gràcia, Badalona, Sabadell y Terrassa",
        "intro_local": "Barcelona es uno de los polos europeos del Brazilian Jiu-Jitsu y el Grappling, con academias repartidas entre Eixample, Poblenou, Sants y Gràcia, además de clubes en Badalona, Sabadell y Terrassa. La provincia acoge durante el año el Barcelona International Open IBJJF, la Cataluña BJJ Cup y varios opens en el área metropolitana."
    },
    {
        "slug": "valencia",
        "nombre": "Valencia",
        "lat": 39.4699,
        "lng": -0.3763,
        "zoom": 12,
        "match_provincias": ["valencia"],
        "match_ciudades": ["valencia", "quart de poblet", "quart-de-poblet"],
        "zonas": "Camins al Grau, Centro, Patraix y Quart de Poblet",
        "intro_local": "La escena de Jiu-Jitsu Brasileño en Valencia destaca por su ritmo de competición y sus open mats semanales en barrios como Camins al Grau, el centro y Patraix, junto a escuelas en Quart de Poblet. Además, el Velódromo Luis Puig es sede habitual de paradas del circuito AJP Tour en España."
    },
    {
        "slug": "sevilla",
        "nombre": "Sevilla",
        "lat": 37.3891,
        "lng": -5.9845,
        "zoom": 12,
        "match_provincias": ["sevilla"],
        "match_ciudades": ["sevilla"],
        "zonas": "Los Remedios, Nervión y Sevilla Norte",
        "intro_local": "En Sevilla puedes entrenar Jiu-Jitsu Brasileño (Gi y No-Gi) con grupos tanto para principiantes como para competidores en zonas como Los Remedios, Nervión y el norte de la ciudad. Consulta en el mapa las escuelas verificadas y contacta por WhatsApp para coordinar tu primera clase de prueba."
    },
    {
        "slug": "malaga",
        "nombre": "Málaga",
        "lat": 36.7213,
        "lng": -4.4214,
        "zoom": 10,
        "match_provincias": ["malaga"],
        "match_ciudades": ["malaga", "torremolinos", "marbella", "fuengirola", "antequera"],
        "zonas": "Málaga capital, Torremolinos, Marbella, Fuengirola y Antequera",
        "intro_local": "Málaga y la Costa del Sol combinan escuelas locales con tatamis muy frecuentados por practicantes internacionales durante todo el año. Encontrarás academias de BJJ, No-Gi y MMA tanto en Málaga capital como en Torremolinos, Fuengirola, Marbella y Antequera."
    },
    {
        "slug": "zaragoza",
        "nombre": "Zaragoza",
        "lat": 41.6488,
        "lng": -0.8891,
        "zoom": 12,
        "match_provincias": ["zaragoza"],
        "match_ciudades": ["zaragoza"],
        "zonas": "Delicias, Universidad y centro de Zaragoza",
        "intro_local": "Zaragoza cuenta con una comunidad de BJJ y Grappling muy activa, con academias consolidadas en zonas como Delicias y el entorno de Fernando el Católico. Revisa sus horarios de mañanas, tardes y open mats de sábado para empezar desde cero o sumarte a rodar si estás de paso."
    },
    {
        "slug": "bilbao",
        "nombre": "Bilbao",
        "lat": 43.2630,
        "lng": -2.9350,
        "zoom": 11,
        "match_provincias": ["vizcaya", "bizkaia"],
        "match_ciudades": ["bilbao", "barakaldo", "getxo", "portugalete", "santurtzi", "leioa", "mungia", "zamudio"],
        "zonas": "Bilbao centro, Leioa y Mungia (Bizkaia)",
        "intro_local": "En Bilbao y Bizkaia la oferta de Jiu-Jitsu Brasileño abarca tanto el centro de la capital como localidades cercanas como Leioa y Mungia. Es una zona con fuerte tradición competitiva en el norte de España y torneos regulares en el País Vasco."
    },
    {
        "slug": "alicante",
        "nombre": "Alicante",
        "lat": 38.3452,
        "lng": -0.4810,
        "zoom": 10,
        "match_provincias": ["alicante", "alacant"],
        "match_ciudades": ["alicante", "elche", "benidorm", "san vicente del raspeig", "san-vicente-del-raspeig", "torrevieja", "altea", "mutxamel"],
        "zonas": "Alicante capital, San Vicente del Raspeig y Elche",
        "intro_local": "Alicante es una referencia nacional en deportes de contacto, Grappling y BJJ, con academias de primer nivel en Alicante capital, San Vicente del Raspeig y Elche. Además, la provincia alberga torneos abiertos en sedes como Altea y Mutxamel."
    },
    {
        "slug": "murcia",
        "nombre": "Murcia",
        "lat": 37.9922,
        "lng": -1.1307,
        "zoom": 11,
        "match_provincias": ["murcia"],
        "match_ciudades": ["murcia", "cartagena", "molina de segura", "molina-de-segura", "alcantarilla", "archena", "villanueva del rio segura"],
        "zonas": "Murcia centro y Cartagena",
        "intro_local": "La Región de Murcia ofrece academias de Jiu-Jitsu Brasileño y Grappling en Murcia capital y Cartagena, acompañadas por un calendario local muy activo con torneos abiertos en municipios como Archena y Villanueva del Río Segura."
    },
    {
        "slug": "mallorca",
        "nombre": "Mallorca",
        "lat": 39.5696,
        "lng": 2.6502,
        "zoom": 10,
        "match_provincias": ["islas baleares - mallorca", "mallorca"],
        "match_ciudades": ["palma de mallorca", "palma-de-mallorca", "mallorca", "calvia", "inca", "manacor", "marratxi", "llucmajor"],
        "zonas": "Palma de Mallorca y alrededores",
        "intro_local": "Palma de Mallorca cuenta con escuelas verificadas de BJJ y Grappling abiertas tanto a residentes como a viajeros que buscan un drop-in o open mat en la isla. Consulta su ubicación exacta en el mapa y contacta directamente para confirmar horarios de Gi y No-Gi."
    },
    {
        "slug": "granada",
        "nombre": "Granada",
        "lat": 37.1773,
        "lng": -3.5986,
        "zoom": 12,
        "match_provincias": ["granada"],
        "match_ciudades": ["granada", "armilla", "maracena"],
        "zonas": "Camino de Ronda y centro de Granada",
        "intro_local": "Granada ofrece entrenamientos de Jiu-Jitsu Brasileño (Gi y No-Gi) en pleno Camino de Ronda, con ambiente cercano para principiantes y preparación para los torneos andaluces y nacionales que se celebran en la provincia."
    },
    {
        "slug": "salamanca",
        "nombre": "Salamanca",
        "lat": 40.9701,
        "lng": -5.6635,
        "zoom": 12,
        "match_provincias": ["salamanca"],
        "match_ciudades": ["salamanca"],
        "zonas": "Avenida de Portugal y centro de Salamanca",
        "intro_local": "En Salamanca puedes iniciarte o continuar tu entrenamiento de Brazilian Jiu-Jitsu y Grappling en un entorno ideal tanto para locales como para estudiantes universitarios. Consulta la ficha verificada para pedir tu clase de prueba."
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


def construir_seo_ciudad(cfg, num_academias, num_torneos):
    nombre = cfg["nombre"]
    zonas = cfg.get("zonas", nombre)

    if num_academias == 1:
        titulo = f"BJJ en {nombre}: Academia Verificada | Mapa y Clase de Prueba"
        desc = f"Dónde entrenar Jiu-Jitsu Brasileño (BJJ) y Grappling en {nombre} ({zonas}). Mapa interactivo, horarios Gi y No-Gi y contacto directo."
    else:
        titulo = f"BJJ en {nombre}: {num_academias} Academias Verificadas | Mapa y Horarios"
        extra_torneos = f" y {num_torneos} próximos torneos" if num_torneos > 1 else (" y próximo torneo local" if num_torneos == 1 else "")
        desc = f"Compara {num_academias} academias de Jiu-Jitsu Brasileño (BJJ) y Grappling en {nombre} ({zonas}). Mapa, horarios Gi/No-Gi, clase de prueba{extra_torneos}."

    return titulo, desc


def generar_html_ciudad(cfg, academias_ciudad, torneos_ciudad, total_torneos_vigentes=0):
    nombre = cfg["nombre"]
    slug = cfg["slug"]
    url_canonica = f"https://jiu-jitsu.es/{slug}/"
    titulo_seo, desc_seo = construir_seo_ciudad(cfg, len(academias_ciudad), len(torneos_ciudad))
    intro_local = cfg.get("intro_local", "")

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
        tel = contacto.get("telefono", "")
        web = contacto.get("web", "")

        if wa:
            btn_contacto = f'<a href="https://wa.me/{wa}" target="_blank" rel="noopener" class="px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition">WhatsApp</a>'
        elif tel:
            tel_limpio = re.sub(r"\s+", "", tel)
            btn_contacto = f'<a href="tel:{html.escape(tel_limpio)}" class="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold border border-slate-700 transition">📞 {html.escape(tel)}</a>'
        else:
            btn_contacto = ""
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
            {btn_contacto}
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

    otras_ciudades = "".join(
        f'<a href="/{c["slug"]}/" class="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 hover:border-amber-500/50 text-xs font-semibold text-slate-300 hover:text-amber-400 transition">BJJ en {c["nombre"]}</a>'
        for c in CIUDADES_TOP_5 if c["slug"] != slug
    )

    texto_conteo = "1 academia verificada" if len(academias_ciudad) == 1 else f"{len(academias_ciudad)} academias verificadas"

    schema_json = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {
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
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": f"¿Puedo probar una clase gratis de BJJ en {nombre}?",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": f"La mayoría de las academias de {nombre} en JIU-JITSU.ES ofrecen una primera clase de prueba sin compromiso para principiantes."
                        }
                    },
                    {
                        "@type": "Question",
                        "name": f"¿Necesito kimono (Gi) el primer día para entrenar en {nombre}?",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": "No hace falta comprar un Gi antes de empezar; muchas escuelas prestan kimono o te permiten probar en clase de No-Gi (Grappling) con ropa deportiva."
                        }
                    }
                ]
            }
        ]
    }, ensure_ascii=False)

    bloque_intro_local = (
        f'<section class="bg-slate-900/50 border border-slate-800/80 rounded-2xl p-5 mb-8 text-sm text-slate-300 leading-relaxed">'
        f'<p>{html.escape(intro_local)}</p>'
        f'</section>'
    ) if intro_local else ""

    return f"""<!DOCTYPE html>
<html lang="es" class="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(titulo_seo)}</title>
  <meta name="description" content="{html.escape(desc_seo)}">
  <link rel="canonical" href="{url_canonica}">
  <!-- Open Graph / WhatsApp / Instagram Preview -->
  <meta property="og:type" content="website">
  <meta property="og:locale" content="es_ES">
  <meta property="og:site_name" content="JIU-JITSU.ES">
  <meta property="og:title" content="{html.escape(titulo_seo)}">
  <meta property="og:description" content="{html.escape(desc_seo)}">
  <meta property="og:url" content="{url_canonica}">
  <meta property="og:image" content="https://jiu-jitsu.es/og-image.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="JIU-JITSU.ES — Academias y Torneos de BJJ en {html.escape(nombre)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(titulo_seo)}">
  <meta name="twitter:description" content="{html.escape(desc_seo)}">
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
    <p class="text-slate-400 text-sm sm:text-base max-w-3xl mb-6">
      Encuentra dónde entrenar Gi, No-Gi y Grappling en {nombre} y su área metropolitana. Actualmente listamos <strong class="text-white">{texto_conteo}</strong> con ubicación exacta y contacto directo.
    </p>

    {bloque_intro_local}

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




def generar_html_en(academias, torneos):
    hoy = date.today().isoformat()
    torneos_vigentes = sorted(
        [t for t in torneos if str(t.get("fecha", "")) >= hoy],
        key=lambda x: x.get("fecha", "9999-12-31")
    )
    total_ac = len(academias)
    total_to = len(torneos_vigentes)

    # Top cities with live counts
    ciudades_cards = []
    for cfg in CIUDADES_TOP_5:
        n_ac = len(filtrar_academias(academias, cfg))
        label = "1 academy" if n_ac == 1 else f"{n_ac} academies"
        ciudades_cards.append(
            f'<a href="/{cfg["slug"]}/" class="bg-slate-900/90 border border-slate-800 hover:border-amber-500/50 rounded-xl p-4 transition flex flex-col justify-between">'
            f'<span class="text-base font-bold text-white">{html.escape(cfg["nombre"])}</span>'
            f'<span class="text-xs text-amber-400 font-semibold mt-1">{label} →</span>'
            f'</a>'
        )

    # Featured academies (premium first, then top rated, max 9)
    destacadas = sorted(
        academias,
        key=lambda x: (not x.get("destacada_premium", False), -(x.get("rating", {}).get("resenas_count", 0)))
    )[:9]

    ac_cards = []
    for a in destacadas:
        nom = html.escape(a.get("nombre", ""))
        ciudad = html.escape(a.get("ciudad", "Spain"))
        dir_txt = html.escape(a.get("direccion", ""))
        contacto = a.get("contacto", {})
        wa = contacto.get("whatsapp", "")
        tel = contacto.get("telefono", "")
        web = contacto.get("web", "")
        mods = "".join(
            f'<span class="text-[11px] px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">{html.escape(m)}</span>'
            for m in a.get("modalidades", [])
        )
        if wa:
            btn_c = f'<a href="https://wa.me/{wa}" target="_blank" rel="noopener" class="px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition">WhatsApp</a>'
        elif tel:
            tel_clean = re.sub(r"\s+", "", tel)
            btn_c = f'<a href="tel:{html.escape(tel_clean)}" class="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold border border-slate-700 transition">📞 Call</a>'
        else:
            btn_c = ""
        btn_w = f'<a href="{html.escape(web)}" target="_blank" rel="noopener" class="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-amber-400 text-xs font-bold border border-slate-700 transition">Website ↗</a>' if web else ""

        ac_cards.append(f"""
        <article class="bg-slate-900/90 border border-slate-800 rounded-xl p-5 flex flex-col justify-between hover:border-amber-500/40 transition">
          <div>
            <span class="text-xs font-bold uppercase px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20">{ciudad}</span>
            <h3 class="text-lg font-bold text-white mt-2 mb-1">{nom}</h3>
            <p class="text-xs text-slate-400 mb-3">📍 {dir_txt}</p>
            <div class="flex flex-wrap gap-1.5 mb-4">{mods}</div>
          </div>
          <div class="pt-3 border-t border-slate-800 flex items-center gap-2">{btn_c}{btn_w}</div>
        </article>
        """)

    # Upcoming tournaments (next 6)
    to_cards = []
    for t in torneos_vigentes[:6]:
        to_cards.append(f"""
        <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-5 flex flex-col justify-between">
          <div>
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold uppercase px-2 py-0.5 rounded bg-amber-500/10 text-amber-400">{html.escape(t.get("circuito", "BJJ"))}</span>
              <span class="text-xs text-slate-300">📅 {html.escape(str(t.get("fecha", "")))}</span>
            </div>
            <h3 class="text-base font-bold text-white mb-1">{html.escape(t.get("nombre", ""))}</h3>
            <p class="text-xs text-slate-400 mb-3">📍 {html.escape(t.get("ciudad", "Spain"))}</p>
          </div>
          <a href="{html.escape(t.get("enlace", "https://jiu-jitsu.es/#torneos"))}" target="_blank" rel="noopener" class="text-xs font-bold text-amber-400 hover:text-amber-300">Event Details &amp; Registration ↗</a>
        </div>
        """)

    marcadores = [
        {
            "nombre": a.get("nombre", ""),
            "ciudad": a.get("ciudad", ""),
            "direccion": a.get("direccion", ""),
            "lat": a["coordenadas"]["lat"],
            "lng": a["coordenadas"]["lng"],
        }
        for a in academias
        if a.get("coordenadas") and a["coordenadas"].get("lat") and a["coordenadas"].get("lng")
    ]

    titulo = f"Spanish Jiu-Jitsu (BJJ) Guide: {total_ac} Academies, Open Mats & Tournaments in Spain"
    desc = f"Visiting or living in Spain? Explore {total_ac} verified Brazilian Jiu-Jitsu (BJJ) & Grappling academies across Madrid, Barcelona, Valencia, Malaga, Mallorca & Ibiza, plus {total_to} upcoming tournaments."

    schema_en = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "name": titulo,
                "url": "https://jiu-jitsu.es/en/",
                "inLanguage": "en",
                "description": desc
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": "Can I drop in for a BJJ class or Open Mat while visiting Spain?",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": "Yes. Most Spanish Jiu-Jitsu academies welcome travelers for drop-in classes and Saturday Open Mats. Message the gym via WhatsApp or Instagram in advance to confirm schedule and mat fee."
                        }
                    },
                    {
                        "@type": "Question",
                        "name": "Do BJJ academies in Spain offer No-Gi and English-friendly classes?",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": "Yes, nearly all major academies in Madrid, Barcelona, Valencia, Malaga, Mallorca, and Ibiza run both Gi and No-Gi schedules, and many coaches speak English."
                        }
                    },
                    {
                        "@type": "Question",
                        "name": "Where can I find upcoming BJJ tournaments in Spain?",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": "JIU-JITSU.ES tracks upcoming IBJJF, AJP Tour, Smoothcomp, ADCC, and Spain BJJ Tour competitions across Spain, updated automatically every week."
                        }
                    }
                ]
            }
        ]
    }, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(titulo)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <link rel="canonical" href="https://jiu-jitsu.es/en/">
  <link rel="alternate" hreflang="es" href="https://jiu-jitsu.es/">
  <link rel="alternate" hreflang="en" href="https://jiu-jitsu.es/en/">
  <link rel="alternate" hreflang="x-default" href="https://jiu-jitsu.es/">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="en_US">
  <meta property="og:site_name" content="JIU-JITSU.ES">
  <meta property="og:title" content="{html.escape(titulo)}">
  <meta property="og:description" content="{html.escape(desc)}">
  <meta property="og:url" content="https://jiu-jitsu.es/en/">
  <meta property="og:image" content="https://jiu-jitsu.es/og-image.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(titulo)}">
  <meta name="twitter:description" content="{html.escape(desc)}">
  <meta name="twitter:image" content="https://jiu-jitsu.es/og-image.jpg">
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%230b0f19'/%3E%3Ctext x='50%25' y='54%25' dominant-baseline='middle' text-anchor='middle' font-family='Arial,sans-serif' font-weight='800' font-size='26' fill='%23f59e0b'%3EBJJ%3C/text%3E%3C/svg%3E">
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script type="application/ld+json">{schema_en}</script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Oswald:wght@600;700&display=swap" rel="stylesheet">
</head>
<body style="font-family: 'Inter', sans-serif;" class="bg-slate-950 text-slate-100 min-h-screen flex flex-col">

  <header class="border-b border-slate-800 bg-slate-950/90 sticky top-0 z-50 backdrop-blur">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
      <a href="/en/" class="flex flex-col items-center leading-none">
        <span style="font-family: 'Oswald', sans-serif;" class="text-3xl font-bold tracking-tight text-white">JIU-JITSU<span class="text-sky-500">.ES</span></span>
        <span class="text-[10px] font-semibold tracking-[0.22em] text-slate-400 uppercase mt-1">SPAIN BJJ DIRECTORY</span>
      </a>
      <nav class="flex items-center gap-4 text-xs sm:text-sm font-semibold text-slate-300">
        <a href="#map-spain" class="hover:text-amber-400 transition">Map</a>
        <a href="#cities" class="hover:text-amber-400 transition">Cities</a>
        <a href="#tournaments" class="hover:text-amber-400 transition">Tournaments</a>
        <a href="/" class="px-2.5 py-1 rounded bg-slate-900 border border-slate-700 hover:border-amber-500 text-amber-400 transition">Español</a>
      </nav>
    </div>
  </header>

  <main class="max-w-6xl mx-auto px-4 py-10 flex-1 w-full">
    <span class="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold uppercase tracking-wider bg-amber-500/10 text-amber-400 border border-amber-500/20 mb-4">
      🥋 Spanish Jiu-Jitsu &amp; Grappling Directory
    </span>
    <h1 class="text-3xl sm:text-5xl font-black text-white mb-4 leading-tight">
      Where to Train <span class="text-amber-400">Brazilian Jiu-Jitsu (BJJ)</span> in Spain
    </h1>
    <p class="text-slate-400 text-sm sm:text-base max-w-3xl mb-8">
      Whether you are traveling for a drop-in, moving to Spain, or looking for a weekend Open Mat, browse <strong class="text-white">{total_ac} verified BJJ &amp; Grappling academies</strong> and <strong class="text-white">{total_to} upcoming tournaments</strong> across Madrid, Barcelona, Valencia, Malaga, Seville, Mallorca, Ibiza, and the Canary Islands.
    </p>

    <section id="map-spain" class="mb-12">
      <div id="mapa-spain-en" class="w-full h-80 sm:h-96 rounded-2xl border border-slate-800 z-10"></div>
    </section>

    <section id="cities" class="mb-12">
      <h2 class="text-2xl font-bold text-white mb-5">Browse BJJ Academies by City</h2>
      <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3">
        {"".join(ciudades_cards)}
      </div>
    </section>

    <section class="mb-12">
      <div class="flex items-end justify-between mb-5 gap-4">
        <h2 class="text-2xl font-bold text-white">Featured Spanish BJJ Academies</h2>
        <a href="/#directorio" class="text-xs font-bold text-amber-400 hover:underline">View all {total_ac} gyms →</a>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {"".join(ac_cards)}
      </div>
    </section>

    <section id="tournaments" class="mb-12">
      <div class="flex items-end justify-between mb-5 gap-4">
        <h2 class="text-2xl font-bold text-white">Upcoming BJJ &amp; Grappling Tournaments in Spain</h2>
        <a href="/#torneos" class="text-xs font-bold text-amber-400 hover:underline">Full calendar ({total_to}) →</a>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {"".join(to_cards)}
      </div>
    </section>

    <section class="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 mb-10">
      <h2 class="text-lg font-bold text-white mb-3">Drop-In &amp; Training FAQ in Spain</h2>
      <div class="space-y-3 text-sm text-slate-400">
        <p><strong class="text-slate-200">Can I drop in for a class or Open Mat?</strong> Yes — most academies in Spain welcome visiting grapplers. Send a quick WhatsApp message to confirm class times, Gi/No-Gi days, and drop-in fees.</p>
        <p><strong class="text-slate-200">Are classes friendly for English speakers?</strong> In major hubs like Madrid, Barcelona, Valencia, Malaga, Mallorca, and Ibiza, many head coaches and training partners speak English.</p>
        <p><strong class="text-slate-200">Need IBJJF weight divisions?</strong> <a href="/#guias" class="text-amber-400 underline">Check our interactive IBJJF Gi &amp; No-Gi weight calculator</a>.</p>
      </div>
    </section>
  </main>

  <footer class="border-t border-slate-800 py-6 text-center text-xs text-slate-500">
    © 2026 JIU-JITSU.ES — Spanish Jiu-Jitsu (BJJ) &amp; Grappling Directory · <a href="/" class="text-amber-400 hover:underline">Versión en Español</a>
  </footer>

  <script>
    const markers = {json.dumps(marcadores, ensure_ascii=False)};
    const map = L.map('mapa-spain-en').setView([40.2, -3.7], 6);
    L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
      attribution: '© OpenStreetMap contributors'
    }}).addTo(map);
    markers.forEach(m => {{
      L.marker([m.lat, m.lng]).addTo(map).bindPopup(`<b>${{m.nombre}}</b><br>${{m.ciudad}}<br><small>${{m.direccion}}</small>`);
    }});
  </script>
</body>
</html>
"""


def actualizar_sitemap():
    hoy = date.today().isoformat()
    urls = (
        ["https://jiu-jitsu.es/", "https://jiu-jitsu.es/en/"]
        + [f"https://jiu-jitsu.es/{c['slug']}/" for c in CIUDADES_TOP_5]
    )
    bloques = "\n".join(f"""  <url>
    <loc>{u}</loc>
    <lastmod>{hoy}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>{"1.0" if u == "https://jiu-jitsu.es/" else ("0.9" if u == "https://jiu-jitsu.es/en/" else "0.8")}</priority>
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

    os.makedirs("en", exist_ok=True)
    with open(os.path.join("en", "index.html"), "w", encoding="utf-8") as f:
        f.write(generar_html_en(academias, torneos))
    print(f"✅ Generado /en/index.html ({len(academias)} academias, {total_torneos_vigentes} torneos)")

    actualizar_sitemap()
    print(f"✅ sitemap.xml actualizado con /en/ y las {len(CIUDADES_TOP_5)} ciudades.")


if __name__ == "__main__":
    main()
