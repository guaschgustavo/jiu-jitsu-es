from datetime import datetime, timedelta, timezone
import html as html_lib
import json
import os
import re
import time
import unicodedata
import urllib.parse
import requests

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ARCHIVO_JSON = "torneos.json"
ARCHIVO_HTML = "index.html"
DIAS_GRACIA_PASADOS = 1
RECINTO_FALLBACK = "Sede en Smoothcomp Oficial"
MAX_BLOQUEOS_SEGUIDOS = 2
PAUSA_PLAYWRIGHT_SEG = 0.8

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}

MESES_MAP = {
    "jan": "01", "ene": "01", "feb": "02", "mar": "03", "apr": "04", "abr": "04",
    "may": "05", "jun": "06", "jul": "07", "aug": "08", "ago": "08", "sep": "09",
    "set": "09", "oct": "10", "nov": "11", "dec": "12", "dic": "12",
}

PALABRAS_BJJ = (
    "bjj", "jiu jitsu", "jiu-jitsu", "jiujitsu",
    "grappling", "submission", "no-gi", "nogi", "adcc", "ibjjf", "ajp"
)

PALABRAS_EXCLUIDAS = (
    "judo", "sanda", "mma", "kickboxing", "kick boxing",
    "muay thai", "muaythai", "boxeo", "boxing", "karate", "kyokushin",
    "shotokan", "kata", "kumite", "ifk", "taekwondo",
    "wushu", "unionwushu", "duan bing", "duanbing", "tuishou",
    "kung fu", "kungfu", "tai chi", "taichi", "sambo",
    "kempo", "kenpo", "aikido", "hapkido", "krav maga",
    "savate", "capoeira", "sumo", "pencak", "silat",
    "wrestling", "lucha libre", "lucha olimpica", "grecorromana",
)

# IDs puntuales de Smoothcomp excluidos manualmente (eventos que no son BJJ)
IDS_EXCLUIDOS = {
    "37321",  # Campeonato Nacional Duan Bing y Tuishou Unionwushu® 2027 (wushu)
    "35839",  # IFK European Championship 2027 (karate kyokushin)
}

STOPWORDS_NOMBRE = {
    "de", "del", "la", "las", "el", "los", "y", "e", "en", "a", "al",
    "challenge", "liga", "bjj", "gi", "no", "nogi", "spain",
    "tour", "championship", "international", "open", "oficial",
}

MENORES_TITULO = {"de", "del", "la", "las", "el", "los", "y", "e", "en", "a", "al", "con"}
SIGLAS_UPPER = {
    "bjj", "adcc", "ibjjf", "ajp", "gsls", "ifk", "uws",
    "d-bjj", "iiexpo", "mma", "fijjd", "aebjj", "aejjb",
}
CAPITALIZACION_EXACTA = {
    "no-gi": "No-Gi",
    "nogi": "No-Gi",
    "gi": "Gi",
    "kids": "Kids",
    "jiu-jitsu": "Jiu-Jitsu",
}
ROMANO_RE = re.compile(r"^(?:x{1,3}(?:ix|iv|v?i{0,3})|ix|iv|v?i{2,3})$", re.IGNORECASE)

TEXTOS_NO_RECINTO = (
    "zona horaria", "time zone", "ver alojamientos", "view accommodations",
    "mostrar lista", "show list", "ubicacion", "location", "alojamiento",
    "accommodation", "smoothcomp oficial", "spain", "espana", "contacto",
    "contact", "telefono", "phone", "email", "map", "mapa", "buscar", "search",
    "informacion", "information", "cerrar", "close", "inscribirse", "register",
    "participantes", "participants", "llaves", "brackets", "combates", "matches",
    "horario", "schedule", "resultados", "results", "reglamento", "rules",
    "organizador", "organizer", "compartir", "share", "volver", "back", "menu",
    "iniciar sesion", "login", "ver mas", "see more", "venue", "sede",
    "ver mapa", "abrir en google maps", "open in google maps", "como llegar",
    "directions", "europe madrid", "atlantic canary", "just a moment",
    "attention required", "access denied", "cloudflare",
)


def limpiar_texto(texto):
    if not texto:
        return ""
    limpio = html_lib.unescape(str(texto)).replace("\\/", "/").strip()
    limpio = re.sub(r"\s+", " ", limpio)
    return limpio


def decodificar_json_str(valor):
    if not valor:
        return ""
    try:
        return json.loads(f'"{valor}"')
    except Exception:
        return str(valor).encode("utf-8").decode("unicode_escape", errors="ignore")


def normalizar_titulo(texto):
    texto = limpiar_texto(texto)
    if not texto:
        return ""
    letras = [c for c in texto if c.isalpha()]
    if letras and (sum(1 for c in letras if c.isupper()) / len(letras)) > 0.75:
        palabras = texto.lower().split()
        res = []
        for i, p in enumerate(palabras):
            m = re.match(r"^([(\[|:,.-]*)(.+?)([)\]|:,.-]*)$", p)
            pref, nucleo, suf = m.groups() if m else ("", p, "")
            if nucleo in CAPITALIZACION_EXACTA:
                res.append(f"{pref}{CAPITALIZACION_EXACTA[nucleo]}{suf}")
            elif nucleo in SIGLAS_UPPER or (len(nucleo) >= 2 and ROMANO_RE.match(nucleo)):
                res.append(f"{pref}{nucleo.upper()}{suf}")
            elif re.fullmatch(r"\d+[ªºa-z]{1,2}", nucleo):
                res.append(f"{pref}{nucleo}{suf}")
            elif i > 0 and p in MENORES_TITULO and res[-1] != "|":
                res.append(p)
            else:
                res.append(f"{pref}{nucleo.capitalize()}{suf}")
        texto = " ".join(res)
    else:
        for k, v in (("bjj", "BJJ"), ("ibjjf", "IBJJF"), ("ajp", "AJP"), ("adcc", "ADCC")):
            texto = re.sub(rf"\b{k}\b", v, texto, flags=re.IGNORECASE)
        texto = re.sub(r"\bno-gi\b", "No-Gi", texto, flags=re.IGNORECASE)
    return texto


def normalizar_texto(texto):
    texto = limpiar_texto(texto).lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"\([^)]*\)", " ", texto)
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def tokens_clave(texto):
    base = normalizar_texto(texto)
    return {
        p for p in base.split()
        if p not in STOPWORDS_NOMBRE and not re.fullmatch(r"20\d{2}", p) and len(p) > 1
    }


def extraer_event_id(enlace):
    m_id = re.search(r"/event/(\d+)", str(enlace or ""))
    return m_id.group(1) if m_id else None


def coincide_evento(ev_a, ev_b):
    """Detecta si dos entradas representan el mismo torneo.
    - Si ambas tienen event_id de Smoothcomp igual -> mismo torneo.
    - Si ambas tienen event_id distinto -> solo si comparten misma fecha y exactamente los mismos tokens clave.
    - Si al menos una no tiene event_id -> admite coincidencia flexible (nombre incluido o alta superposición) en la misma fecha.
    """
    id_a = extraer_event_id(ev_a.get("enlace"))
    id_b = extraer_event_id(ev_b.get("enlace"))
    if id_a and id_b and id_a == id_b:
        return True

    nom_a = normalizar_texto(ev_a.get("nombre"))
    nom_b = normalizar_texto(ev_b.get("nombre"))
    if not nom_a or not nom_b:
        return False

    fecha_a = str(ev_a.get("fecha") or "")[:10]
    fecha_b = str(ev_b.get("fecha") or "")[:10]
    misma_fecha = bool(fecha_a and fecha_b and fecha_a == fecha_b)

    if nom_a == nom_b and (misma_fecha or not fecha_a or not fecha_b):
        return True

    if misma_fecha:
        tok_a = tokens_clave(ev_a.get("nombre"))
        tok_b = tokens_clave(ev_b.get("nombre"))
        if id_a and id_b and id_a != id_b:
            return bool(tok_a and tok_a == tok_b)
        if nom_a in nom_b or nom_b in nom_a:
            return True
        if tok_a and tok_b:
            comunes = len(tok_a & tok_b)
            min_len = min(len(tok_a), len(tok_b))
            union = len(tok_a | tok_b)
            if comunes >= 2 and (comunes / min_len >= 0.8 or comunes / union >= 0.65):
                return True

    return False


def es_evento_bjj_grappling(nombre, circuito=""):
    texto = f"{nombre or ''} {circuito or ''}".lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    if any(re.search(rf"\b{re.escape(p)}\b", texto) for p in PALABRAS_BJJ):
        return True
    if any(re.search(rf"\b{re.escape(p)}\b", texto) for p in PALABRAS_EXCLUIDAS):
        return False
    return True


def partes_ciudad_normalizadas(ciudad):
    partes = set()
    if not ciudad:
        return partes
    norm_full = normalizar_texto(ciudad)
    if norm_full:
        partes.update({norm_full, f"{norm_full} spain", f"{norm_full} espana"})
    for trozo in re.split(r"[,;/\-()]+", str(ciudad)):
        n = normalizar_texto(trozo)
        if n:
            partes.update({n, f"{n} spain", f"{n} espana"})
    return partes


def es_recinto_valido(candidato, ciudad=""):
    limpio = limpiar_texto(candidato)
    if len(limpio) < 3 or len(limpio) > 120:
        return False
    if any(ch in limpio for ch in ("{", "}", "<", ">", ";")):
        return False
    if not any(ch.isalpha() for ch in limpio):
        return False
    norm = normalizar_texto(limpio)
    if not norm or "smoothcomp oficial" in limpio.lower():
        return False
    if norm in ("spain", "espana"):
        return False
    if norm in partes_ciudad_normalizadas(ciudad):
        return False
    if any(norm == p or norm.startswith(f"{p} ") for p in TEXTOS_NO_RECINTO):
        return False
    return True


def cargar_cache_recintos():
    """Conserva recintos reales ya guardados en torneos.json para evitar re-consultas innecesarias."""
    cache = {}
    if not os.path.exists(ARCHIVO_JSON):
        return cache
    try:
        with open(ARCHIVO_JSON, "r", encoding="utf-8") as f:
            previos = json.load(f)
        if not isinstance(previos, list):
            return cache
        for t in previos:
            ev_id = extraer_event_id(t.get("enlace"))
            rec = limpiar_texto(t.get("recinto"))
            if ev_id and es_recinto_valido(rec, t.get("ciudad", "")):
                cache[ev_id] = rec
    except Exception:
        pass
    return cache


def extraer_recinto_de_bloque_listado(bloque_json, ciudad=""):
    for campo in ("location_name", "venue", "location"):
        m = re.search(rf'"{campo}"\s*:\s*"([^"]+)"', bloque_json)
        if m:
            cand = limpiar_texto(decodificar_json_str(m.group(1)))
            if es_recinto_valido(cand, ciudad):
                return cand
    return None


def extraer_recinto_de_jsonld(html_texto, ciudad=""):
    for match in re.finditer(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html_texto,
        flags=re.DOTALL | re.IGNORECASE,
    ):
        crudo = match.group(1).strip()
        if not crudo:
            continue
        try:
            data = json.loads(crudo)
        except Exception:
            continue

        nodos = []
        if isinstance(data, list):
            nodos.extend(data)
        elif isinstance(data, dict):
            if isinstance(data.get("@graph"), list):
                nodos.extend(data["@graph"])
            nodos.append(data)

        for nodo in nodos:
            if not isinstance(nodo, dict):
                continue
            loc = nodo.get("location")
            if isinstance(loc, dict):
                nombre = loc.get("name")
                if es_recinto_valido(nombre, ciudad):
                    return limpiar_texto(nombre)
    return None


def extraer_recinto_de_json_embebido(html_texto, ciudad=""):
    for clave in ("location_name", "venue_name", "location_title", "venue", "place_name"):
        for match in re.finditer(rf'"{clave}"\s*:\s*"([^"]+)"', html_texto):
            cand = limpiar_texto(decodificar_json_str(match.group(1)))
            if es_recinto_valido(cand, ciudad):
                return cand
    return None


def extraer_recinto_de_sidebar(html_texto, ciudad=""):
    patron = re.compile(
        r'<(?:h[1-6]|div|p|strong|dt|th|span)[^>]*>\s*(?:Ubicaci[oó]n|Location|Venue|Sede)\s*</(?:h[1-6]|div|p|strong|dt|th|span)>(.{0,1500})',
        flags=re.DOTALL | re.IGNORECASE,
    )
    for match in patron.finditer(html_texto):
        fragmento = match.group(1)
        fragmento = re.sub(r"<(?:script|style)[^>]*>.*?</(?:script|style)>", " ", fragmento, flags=re.DOTALL | re.IGNORECASE)
        fragmento = re.sub(r"<(?:br|/p|/div|/li|/a|/dd|/td)[^>]*>", "\n", fragmento, flags=re.IGNORECASE)
        fragmento = re.sub(r"<[^>]+>", " ", fragmento)
        for linea in fragmento.splitlines():
            cand = limpiar_texto(linea)
            if es_recinto_valido(cand, ciudad):
                return cand
    return None


def extraer_lineas_ubicacion_dom(page):
    """Lee las líneas visibles dentro de la tarjeta 'Ubicación' / 'Location' en el DOM renderizado."""
    try:
        return page.evaluate(
            """() => {
                const headers = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6,div,p,strong,dt,span'));
                for (const el of headers) {
                    const txt = (el.textContent || '').trim().toLowerCase();
                    if (txt !== 'ubicación' && txt !== 'ubicacion' && txt !== 'location' && txt !== 'venue' && txt !== 'sede') {
                        continue;
                    }
                    const card = el.closest('section, article, .panel, .card, div[class*="panel"], div[class*="card"]') || el.parentElement;
                    if (!card) continue;
                    const raw = (card.innerText || card.textContent || '').split(/\\r?\\n/).map(s => s.trim()).filter(Boolean);
                    const idx = raw.findIndex(s => s.toLowerCase() === txt);
                    if (idx >= 0 && raw.length > idx + 1) {
                        return raw.slice(idx + 1, idx + 8);
                    }
                }
                return [];
            }"""
        ) or []
    except Exception:
        return []


def es_pagina_bloqueada(status, titulo_pagina, html_texto):
    if status in (403, 429, 503):
        return True
    t = (titulo_pagina or "").lower()
    if any(p in t for p in ("just a moment", "attention required", "access denied", "cloudflare")):
        return True
    if "cf-browser-verification" in (html_texto or "") or "__cf_chl_" in (html_texto or ""):
        return True
    return False


def completar_recintos_con_playwright(eventos):
    """Abre un único Chromium headless para resolver solo las sedes faltantes (no cacheadas ni fijas)."""
    pendientes = [
        ev for ev in eventos
        if ev["event_id"] not in IDS_BASE
        and ev["recinto"] == RECINTO_FALLBACK
        and ev.get("enlace")
    ]
    if not pendientes:
        return

    if sync_playwright is None:
        print("Aviso: Playwright no está instalado; se mantienen las sedes en respaldo.")
        return

    print(f"Consultando {len(pendientes)} sedes pendientes en Smoothcomp con Playwright...")
    resueltas = 0
    bloqueos_seguidos = 0

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-blink-features=AutomationControlled",
                ],
            )
            context = browser.new_context(
                user_agent=HEADERS["User-Agent"],
                locale="es-ES",
                timezone_id="Europe/Madrid",
                viewport={"width": 1280, "height": 800},
                extra_http_headers={"Accept-Language": HEADERS["Accept-Language"]},
            )
            context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
            context.route(
                "**/*",
                lambda route: route.abort()
                if route.request.resource_type in ("image", "media", "font")
                else route.continue_(),
            )
            page = context.new_page()

            for i, ev in enumerate(pendientes):
                ev_id = ev["event_id"]
                link = ev["enlace"]
                ciudad = ev["ciudad"]
                try:
                    resp = page.goto(link, wait_until="domcontentloaded", timeout=20000)
                    status = resp.status if resp else 0
                    page.wait_for_timeout(1200)
                    titulo_pag = page.title()
                    html_pag = page.content()

                    if es_pagina_bloqueada(status, titulo_pag, html_pag):
                        bloqueos_seguidos += 1
                        print(f"Sede bloqueada Playwright [{ev_id}] (HTTP {status}): {link}")
                        if bloqueos_seguidos >= MAX_BLOQUEOS_SEGUIDOS:
                            print("Smoothcomp bloquea consultas desde esta IP; se detiene búsqueda de sedes para no insistir.")
                            break
                        continue

                    bloqueos_seguidos = 0
                    rec = (
                        extraer_recinto_de_jsonld(html_pag, ciudad)
                        or extraer_recinto_de_json_embebido(html_pag, ciudad)
                        or extraer_recinto_de_sidebar(html_pag, ciudad)
                    )
                    if not rec:
                        for linea in extraer_lineas_ubicacion_dom(page):
                            if es_recinto_valido(linea, ciudad):
                                rec = limpiar_texto(linea)
                                break

                    if rec:
                        ev["recinto"] = rec
                        resueltas += 1
                        print(f"Sede OK [{ev_id}]: {rec}")
                    else:
                        print(f"Sede no publicada/detectada [{ev_id}] (HTTP {status}): {link}")
                except Exception as e:
                    print(f"Aviso Playwright [{ev_id}]: {e}")

                if i < len(pendientes) - 1:
                    time.sleep(PAUSA_PLAYWRIGHT_SEG)

            browser.close()
    except Exception as e:
        print(f"Aviso general en Playwright: {e}")

    print(f"Sedes resueltas con Playwright: {resueltas}/{len(pendientes)}")


def url_respaldo_espana(nombre, circuito="Smoothcomp"):
    q = urllib.parse.quote_plus(nombre)
    c = (circuito or "").upper()
    if "IBJJF" in c:
        return "https://ibjjf.com/events/championships"
    if "AJP" in c:
        return "https://ajptour.com/en/events/upcoming"
    return f"https://smoothcomp.com/es/events/upcoming?search={q}&countries=ES"


def fecha_corte_iso():
    hoy_utc = datetime.now(timezone.utc).date()
    corte = hoy_utc - timedelta(days=DIAS_GRACIA_PASADOS)
    return corte.strftime("%Y-%m-%d")


def es_vigente(fecha_iso, corte_iso):
    if not fecha_iso:
        return True
    return str(fecha_iso) >= corte_iso


TORNEOS_BASE = [
    {"id": "sc-ibiza-bjj-cup-2026", "nombre": "Ibiza BJJ Cup Gi & No-Gi 2026 (Spain BJJ Tour)", "fecha": "2026-12-19", "ciudad": "Santa Eulària des Riu (Ibiza)", "recinto": "Polideportivo Municipal Santa Eulària, Ibiza (FIJJD)", "circuito": "AEBJJ / FIJJD", "modalidades": ["Gi", "No-Gi", "Kids"], "enlace": "https://spainbjjtour.smoothcomp.com/es/event/34443"},
    {"id": "sc-gsls-albacete-open-2026", "nombre": "GSLS Albacete International Open", "fecha": "2026-12-19", "ciudad": "Albacete", "recinto": "Pabellón Universitario de Albacete", "circuito": "Smoothcomp", "modalidades": ["Gi", "No-Gi"], "enlace": "https://gsl-spain.smoothcomp.com/es/event/33821"},
    {"id": "sc-auto-34104", "nombre": "Dojjo Open Altea", "fecha": "2027-01-09", "ciudad": "Altea (Alicante)", "recinto": "Palau dels Esports Vila d'Altea", "circuito": "Smoothcomp", "modalidades": ["Gi", "No-Gi"], "enlace": "https://isbjja.smoothcomp.com/es/event/34104"},
    {"id": "sc-cataluna-bjj-cup-2027", "nombre": "Cataluña BJJ Cup Gi & No-Gi 2027 (Spain BJJ Tour)", "fecha": "2027-01-09", "ciudad": "Castelldefels (Barcelona)", "recinto": "Poliesportiu Municipal Can Vinader (FIJJD)", "circuito": "AEBJJ / FIJJD", "modalidades": ["Gi", "No-Gi", "Kids"], "enlace": "https://spainbjjtour.smoothcomp.com/es/event/34442"},
    {"id": "sc-euskadi-bjj-cup-2027", "nombre": "Euskadi BJJ Cup Gi & No-Gi 2027 (Spain BJJ Tour)", "fecha": "2027-01-30", "ciudad": "Legutio (Álava - Euskadi)", "recinto": "Polideportivo Municipal de Legutio (FIJJD)", "circuito": "AEBJJ / FIJJD", "modalidades": ["Gi", "No-Gi", "Kids"], "enlace": "https://spainbjjtour.smoothcomp.com/es/event/35049"},
    {"id": "sc-kimura-cup-madrid-2027", "nombre": "Kimura Cup Madrid 2027", "fecha": "2027-01-31", "ciudad": "Arganda del Rey (Madrid)", "recinto": "Ciudad Deportiva Príncipe Felipe (Arganda del Rey)", "circuito": "Kimura Cup", "modalidades": ["Gi", "No-Gi", "Kids"], "enlace": "https://kimuracup.smoothcomp.com/es/event/35753"},
    {"id": "sc-auto-36018", "nombre": "Lleida Challenge 2027", "fecha": "2027-02-14", "ciudad": "Lleida", "recinto": "Pavelló Municipal Els Magraners", "circuito": "Challenge Series", "modalidades": ["Gi", "No-Gi", "Kids"], "enlace": "https://smoothcomp.com/es/event/36018"},
    {"id": "sc-polaris-open-madrid-2027", "nombre": "Polaris Open Spain - Madrid", "fecha": "2027-02-20", "ciudad": "Madrid", "recinto": "Centro Deportivo Amorós, Madrid", "circuito": "Polaris / Smoothcomp", "modalidades": ["Gi", "No-Gi"], "enlace": "https://polaris.smoothcomp.com/es/event/36137"},
    {"id": "sc-auto-36243", "nombre": "Open Villanueva del Río Segura", "fecha": "2027-02-20", "ciudad": "Villanueva del Río Segura (Murcia)", "recinto": "Pabellón Municipal Villanueva del Río Segura", "circuito": "Smoothcomp", "modalidades": ["Gi", "No-Gi"], "enlace": "https://smoothcomp.com/es/event/36243"},
    {"id": "torneo-spain-national-ajp-2027", "nombre": "AJP Tour Spain National Jiu-Jitsu Pro", "fecha": "2027-02-20", "ciudad": "Valencia", "recinto": "Velódromo Luis Puig", "circuito": "AJP Tour", "modalidades": ["Gi", "No-Gi"], "enlace": "https://ajptour.com/en/events/upcoming"},
    {"id": "torneo-madrid-spring-ibjjf-2027", "nombre": "Madrid Spring International Open IBJJF Championship", "fecha": "2027-03-27", "ciudad": "Madrid", "recinto": "Polideportivo Municipal Gallur", "circuito": "IBJJF", "modalidades": ["Gi", "No-Gi"], "enlace": "https://ibjjf.com/events/championships"},
    {"id": "sc-auto-36666", "nombre": "Yamato Championship", "fecha": "2027-04-10", "ciudad": "Barcelona", "recinto": "Pabellón Olímpico de la Mina", "circuito": "Smoothcomp", "modalidades": ["Gi", "No-Gi"], "enlace": "https://smoothcomp.com/es/event/36666"},
    {"id": "sc-abierto-leon-dbjj-2027", "nombre": "Abierto de León | D-BJJ 2027", "fecha": "2027-04-24", "ciudad": "León", "recinto": "Palacio de los Deportes de León", "circuito": "D-BJJ / Oso Duro", "modalidades": ["Gi", "No-Gi"], "enlace": "https://smoothcomp.com/es/event/35370"},
    {"id": "torneo-barcelona-open-ibjjf-2027", "nombre": "Barcelona International Open IBJJF Championship", "fecha": "2027-05-15", "ciudad": "Barcelona", "recinto": "Complex Esportiu Municipal Mar Bella", "circuito": "IBJJF", "modalidades": ["Gi", "No-Gi"], "enlace": "https://ibjjf.com/events/championships"},
    {"id": "sc-grappling-industries-madrid-2027", "nombre": "Grappling Industries Madrid (Round Robin)", "fecha": "2027-05-22", "ciudad": "Madrid", "recinto": "Pabellón Deportivo Madrid", "circuito": "Grappling Industries", "modalidades": ["Gi", "No-Gi"], "enlace": "https://grapplingindustries.smoothcomp.com/es/event/34939"},
]

IDS_BASE = {eid for t in TORNEOS_BASE if (eid := extraer_event_id(t.get("enlace")))}


def parsear_fecha_sc(texto_fecha):
    if not texto_fecha:
        return None
    m_iso = re.search(r"(\d{4}-\d{2}-\d{2})", str(texto_fecha))
    if m_iso:
        return m_iso.group(1)
    m_txt = re.search(r"(\d{1,2})\s+([A-Za-z]{3})", str(texto_fecha))
    if m_txt:
        dia = m_txt.group(1).zfill(2)
        mes_str = m_txt.group(2).lower()[:3]
        mes = MESES_MAP.get(mes_str)
        if mes:
            hoy = datetime.now(timezone.utc)
            anio = hoy.year
            if int(mes) < hoy.month - 1:
                anio += 1
            return f"{anio}-{mes}-{dia}"
    return None


def descubrir_eventos_smoothcomp_espana(cache_recintos=None):
    encontrados = []
    cache_recintos = cache_recintos or {}
    url = "https://smoothcomp.com/es/events/upcoming?countries=ES"
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        if r.status_code != 200:
            return encontrados

        patron_ev = re.compile(r'\{[^{}]*?"id"\s*:\s*(\d+)[^{}]*?"title"\s*:\s*"([^"]+)"[^{}]*?\}')
        for match in patron_ev.finditer(r.text):
            bloque = match.group(0)
            ev_id = match.group(1)
            titulo = normalizar_titulo(decodificar_json_str(match.group(2)))

            if ev_id in IDS_EXCLUIDOS or not es_evento_bjj_grappling(titulo, "Smoothcomp"):
                continue

            url_m = re.search(r'"url"\s*:\s*"([^"]+)"', bloque)
            link = limpiar_texto(decodificar_json_str(url_m.group(1))) if url_m else f"https://smoothcomp.com/es/event/{ev_id}"
            if "/en/event/" in link:
                link = link.replace("/en/event/", "/es/event/")

            city_m = re.search(r'"location_city"\s*:\s*"([^"]+)"', bloque)
            ciudad = limpiar_texto(decodificar_json_str(city_m.group(1))) if city_m else "España"
            ciudad = ciudad or "España"

            date_m = re.search(r'"(?:startdate|datestart|date)"\s*:\s*"([^"]+)"', bloque)
            fecha_iso = parsear_fecha_sc(date_m.group(1)) if date_m else None

            if ev_id in IDS_BASE:
                recinto = RECINTO_FALLBACK
            else:
                recinto = (
                    extraer_recinto_de_bloque_listado(bloque, ciudad)
                    or cache_recintos.get(ev_id)
                    or RECINTO_FALLBACK
                )

            modalidades = ["Gi", "No-Gi"]
            if re.search(r"\bkids\b", titulo, flags=re.IGNORECASE):
                modalidades.append("Kids")

            encontrados.append({
                "id": f"sc-auto-{ev_id}",
                "event_id": ev_id,
                "nombre": titulo,
                "fecha": fecha_iso,
                "ciudad": ciudad,
                "recinto": recinto,
                "circuito": "Smoothcomp",
                "modalidades": modalidades,
                "enlace": link,
            })
    except Exception as e:
        print(f"Aviso en escaneo vivo de Smoothcomp: {e}")

    completar_recintos_con_playwright(encontrados)
    return encontrados


def main():
    corte_iso = fecha_corte_iso()
    cache_recintos = cargar_cache_recintos()
    eventos_vivos = descubrir_eventos_smoothcomp_espana(cache_recintos=cache_recintos)
    print(f"Eventos BJJ/Grappling en España detectados en Smoothcomp: {len(eventos_vivos)}")

    torneos_finales = []
    ids_usados = set()

    for t in TORNEOS_BASE:
        item = dict(t)
        item["nombre"] = limpiar_texto(item.get("nombre"))
        item["ciudad"] = limpiar_texto(item.get("ciudad"))
        item["recinto"] = limpiar_texto(item.get("recinto"))

        id_check = extraer_event_id(item.get("enlace"))
        if (id_check and id_check in IDS_EXCLUIDOS) or not es_evento_bjj_grappling(item["nombre"], item.get("circuito")):
            continue
        if not es_vigente(item.get("fecha"), corte_iso):
            continue

        id_base = extraer_event_id(item.get("enlace"))
        match_vivo = None

        if id_base:
            ids_usados.add(id_base)
            for ev in eventos_vivos:
                if ev["event_id"] == id_base:
                    match_vivo = ev
                    break
        else:
            for ev in eventos_vivos:
                if coincide_evento(item, ev):
                    match_vivo = ev
                    item["enlace"] = ev["enlace"]
                    break

        if match_vivo is not None:
            ids_usados.add(match_vivo["event_id"])

        if not item.get("enlace"):
            item["enlace"] = url_respaldo_espana(item["nombre"], item.get("circuito", "Smoothcomp"))

        id_final = extraer_event_id(item.get("enlace"))
        if id_final:
            ids_usados.add(id_final)

        torneos_finales.append(item)

    nuevos_agregados = 0
    for ev in eventos_vivos:
        if (
            ev["event_id"] not in ids_usados
            and ev["fecha"]
            and es_vigente(ev["fecha"], corte_iso)
            and not any(coincide_evento(ev, ya) for ya in torneos_finales)
        ):
            torneos_finales.append({
                "id": ev["id"],
                "nombre": ev["nombre"],
                "fecha": ev["fecha"],
                "ciudad": ev["ciudad"],
                "recinto": ev["recinto"],
                "circuito": ev["circuito"],
                "modalidades": ev["modalidades"],
                "enlace": ev["enlace"],
            })
            ids_usados.add(ev["event_id"])
            nuevos_agregados += 1

    torneos_finales.sort(key=lambda x: x.get("fecha") or "9999-12-31")
    print(f"Torneos nuevos auto-agregados desde Smoothcomp España: {nuevos_agregados}")

    with open(ARCHIVO_JSON, "w", encoding="utf-8") as f:
        json.dump(torneos_finales, f, ensure_ascii=False, indent=2)

    if os.path.exists(ARCHIVO_HTML):
        with open(ARCHIVO_HTML, "r", encoding="utf-8") as f:
            html = f.read()
        torneos_js_str = json.dumps(torneos_finales, ensure_ascii=False)
        patron = r"const FALLBACK_TORNEOS = \[.*?\];"
        html_nuevo = re.sub(
            patron,
            lambda _: f"const FALLBACK_TORNEOS = {torneos_js_str};",
            html,
            flags=re.DOTALL,
        )
        with open(ARCHIVO_HTML, "w", encoding="utf-8") as f:
            f.write(html_nuevo)

    print(f"Éxito! Total de {len(torneos_finales)} torneos vigentes guardados en {ARCHIVO_JSON} e {ARCHIVO_HTML}.")


if __name__ == "__main__":
    main()
