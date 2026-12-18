from datetime import datetime, timedelta, timezone
import json
import os
import re
import unicodedata
import urllib.parse
import requests

ARCHIVO_JSON = "torneos.json"
ARCHIVO_HTML = "index.html"
DIAS_GRACIA_PASADOS = 1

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


def limpiar_texto(texto):
    if not texto:
        return ""
    limpio = str(texto).replace("\\/", "/").strip()
    limpio = re.sub(r"\s+", " ", limpio)
    return limpio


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
    {"id": "sc-auto-36018", "nombre": "Lleida Challenge 2027", "fecha": "2027-02-14", "ciudad": "Lleida", "recinto": "Pavelló Municipal Els Magraners", "circuito": "Challenge Series / Smoothcomp", "modalidades": ["Gi", "No-Gi", "Kids"], "enlace": "https://smoothcomp.com/es/event/36018"},
    {"id": "sc-polaris-open-madrid-2027", "nombre": "Polaris Open Spain - Madrid", "fecha": "2027-02-20", "ciudad": "Madrid", "recinto": "Centro Deportivo Amorós, Madrid", "circuito": "Polaris / Smoothcomp", "modalidades": ["Gi", "No-Gi"], "enlace": "https://polaris.smoothcomp.com/es/event/36137"},
    {"id": "sc-auto-36243", "nombre": "Open Villanueva del Río Segura", "fecha": "2027-02-20", "ciudad": "Villanueva del Río Segura (Murcia)", "recinto": "Pabellón Municipal Villanueva del Río Segura", "circuito": "Smoothcomp", "modalidades": ["Gi", "No-Gi"], "enlace": "https://smoothcomp.com/es/event/36243"},
    {"id": "torneo-spain-national-ajp-2027", "nombre": "AJP Tour Spain National Jiu-Jitsu Pro", "fecha": "2027-02-20", "ciudad": "Valencia", "recinto": "Velódromo Luis Puig", "circuito": "AJP Tour", "modalidades": ["Gi", "No-Gi"], "enlace": "https://ajptour.com/en/events/upcoming"},
    {"id": "torneo-madrid-spring-ibjjf-2027", "nombre": "Madrid Spring International Open IBJJF Championship", "fecha": "2027-03-27", "ciudad": "Madrid", "recinto": "Polideportivo Municipal Gallur", "circuito": "IBJJF", "modalidades": ["Gi", "No-Gi"], "enlace": "https://ibjjf.com/events/championships"},
    {"id": "sc-auto-36666", "nombre": "Yamato Championship", "fecha": "2027-04-10", "ciudad": "Barcelona", "recinto": "Pabellón Olímpico de la Mina", "circuito": "Smoothcomp", "modalidades": ["Gi", "No-Gi"], "enlace": "https://smoothcomp.com/es/event/36666"},
    {"id": "sc-abierto-leon-dbjj-2027", "nombre": "Abierto de León | D-BJJ 2027", "fecha": "2027-04-24", "ciudad": "León", "recinto": "Palacio de los Deportes de León", "circuito": "D-BJJ / Oso Duro", "modalidades": ["Gi", "No-Gi"], "enlace": "https://smoothcomp.com/es/event/35370"},
    {"id": "torneo-barcelona-open-ibjjf-2027", "nombre": "Barcelona International Open IBJJF Championship", "fecha": "2027-05-15", "ciudad": "Barcelona", "recinto": "Complex Esportiu Municipal Mar Bella", "circuito": "IBJJF", "modalidades": ["Gi", "No-Gi"], "enlace": "https://ibjjf.com/events/championships"},
    {"id": "sc-grappling-industries-madrid-2027", "nombre": "Grappling Industries Madrid (Round Robin)", "fecha": "2027-05-22", "ciudad": "Madrid", "recinto": "Pabellón Deportivo Madrid", "circuito": "Grappling Industries", "modalidades": ["Gi", "No-Gi"], "enlace": "https://grapplingindustries.smoothcomp.com/es/event/34939"},
]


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


def descubrir_eventos_smoothcomp_espana():
    encontrados = []
    url = "https://smoothcomp.com/es/events/upcoming?countries=ES"
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        if r.status_code != 200:
            return encontrados

        patron_ev = re.compile(r'\{[^{}]*?"id"\s*:\s*(\d+)[^{}]*?"title"\s*:\s*"([^"]+)"[^{}]*?\}')
        for match in patron_ev.finditer(r.text):
            bloque = match.group(0)
            ev_id = match.group(1)
            titulo_raw = match.group(2).encode("utf-8").decode("unicode_escape", errors="ignore")
            titulo = limpiar_texto(titulo_raw)

            if ev_id in IDS_EXCLUIDOS or not es_evento_bjj_grappling(titulo, "Smoothcomp"):
                continue

            url_m = re.search(r'"url"\s*:\s*"([^"]+)"', bloque)
            link = limpiar_texto(url_m.group(1)) if url_m else f"https://smoothcomp.com/es/event/{ev_id}"
            if "/en/event/" in link:
                link = link.replace("/en/event/", "/es/event/")

            city_m = re.search(r'"location_city"\s*:\s*"([^"]+)"', bloque)
            ciudad_raw = city_m.group(1).encode("utf-8").decode("unicode_escape", errors="ignore") if city_m else "España"
            ciudad = limpiar_texto(ciudad_raw) or "España"

            date_m = re.search(r'"(?:startdate|datestart|date)"\s*:\s*"([^"]+)"', bloque)
            fecha_iso = parsear_fecha_sc(date_m.group(1)) if date_m else None

            encontrados.append({
                "id": f"sc-auto-{ev_id}",
                "event_id": ev_id,
                "nombre": titulo,
                "fecha": fecha_iso,
                "ciudad": ciudad,
                "recinto": "Sede en Smoothcomp Oficial",
                "circuito": "Smoothcomp",
                "modalidades": ["Gi", "No-Gi"],
                "enlace": link,
            })
    except Exception as e:
        print(f"Aviso en escaneo vivo de Smoothcomp: {e}")
    return encontrados


def main():
    corte_iso = fecha_corte_iso()
    eventos_vivos = descubrir_eventos_smoothcomp_espana()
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
