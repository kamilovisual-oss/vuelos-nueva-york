"""Monitor de vuelos Medellín (MDE) -> Nueva York (JFK), ida y vuelta, mayo 2027.

Consulta Google Flights directamente (gratis, sin clave ni cuenta) con 1 equipaje de mano
y 1 maleta de bodega incluidos en el precio, para 1 adulto, en COP.

Uso: python3 buscar.py <estado_entrada.json|-> <estado_salida.json>
Imprime el reporte para la notificación.
"""
import sys, json, time, base64
from datetime import datetime, timedelta, timezone

from primp import Client
from selectolax.lexbor import LexborHTMLParser

EIN, EOUT = sys.argv[1], sys.argv[2]
TZ = timezone(timedelta(hours=-5))
AHORA = datetime.now(TZ)
META, IDEAL = 2_600_000, 2_200_000
ORIG, DEST = "MDE", "JFK"
MAX_REGRESOS = 12          # consultas de regreso por corrida
# Costo de 1 maleta de bodega de 23 kg, ida y vuelta, cuando la tarifa más barata no la incluye.
# Fuente: páginas de reserva de Google Flights para esta ruta (27 nov 2026), salvo donde dice "estimado".
MALETAS = {
    "American": {"valor": 508_400, "fuente": "Google Flights (Basic Economy + 1.ª maleta)"},
    "Avianca": {"valor": 690_000, "fuente": "Google Flights (1.ª maleta)"},
    "COPA": {"valor": 450_000, "fuente": "estimado (Economy Basic no incluye maleta; Google no muestra el valor)"},
}
AEROLINEAS_EXTRA = ["LA", "B6", "DL", "UA", "NK", "DM", "AV", "CM", "AA"]
NOMBRE_AL = {"LA": "LATAM", "B6": "JetBlue", "DL": "Delta", "UA": "United", "NK": "Spirit", "DM": "Arajet",
             "AV": "Avianca", "CM": "Copa", "AA": "American"}

# Fechas: salida 2-6 de mayo, regreso 15-19 de mayo, viaje de 12 a 14 noches,
# y si sale después del 4 de mayo, el regreso no puede ser antes del 17.
COMBOS = []
for d in range(2, 7):
    for r in range(15, 20):
        if 12 <= r - d <= 14 and not (d > 4 and r < 17):
            COMBOS.append((f"2027-05-{d:02d}", f"2027-05-{r:02d}"))

US = {"JFK", "EWR", "LGA", "MIA", "FLL", "MCO", "ATL", "IAH", "DFW", "ORD", "CLT", "IAD", "BOS", "PHL", "DTW", "MSP",
      "LAX", "SFO", "TPA", "PBI", "BWI", "DCA", "HOU", "AUS", "SJU"}


# ---------------- protobuf mínimo para la URL de Google Flights ----------------
def _v(n):
    o = b""
    while True:
        b = n & 0x7F; n >>= 7
        if n: o += bytes([b | 0x80])
        else: return o + bytes([b])

def _f(num, wt, p):
    k = _v((num << 3) | wt)
    if wt == 0: return k + _v(p)
    if isinstance(p, str): p = p.encode()
    return k + _v(len(p)) + p

def leg(fecha, de, a, sel=(), aerolineas=()):
    b = _f(2, 2, fecha)
    for s in sel:  # (de, fecha, a, aerolinea, numero)
        b += _f(4, 2, _f(1, 2, s[0]) + _f(2, 2, s[1]) + _f(3, 2, s[2]) + _f(5, 2, s[3]) + _f(6, 2, s[4]))
    for al in aerolineas:
        b += _f(6, 2, al)
    return b + _f(13, 2, _f(2, 2, de)) + _f(14, 2, _f(2, 2, a))

def tfs(legs):
    b = b"".join(_f(3, 2, l) for l in legs)
    b += _f(8, 0, 1) + _f(9, 0, 1)                    # 1 adulto, económica
    b += _f(13, 2, _f(2, 0, 1) + _f(3, 0, 1))         # 1 equipaje de mano + 1 maleta de bodega
    b += _f(17, 0, 1) + _f(19, 0, 1)                  # sin tiquetes separados, ida y vuelta
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

def url(t, pagina="search"):
    return f"https://www.google.com/travel/flights/{pagina}?tfs={t}&hl=es&curr=COP&gl=CO"


# ---------------- consulta ----------------
_c = None
consultas = 0
fallos = 0

def raw(t, intentos=3):
    global _c, consultas, fallos
    for k in range(intentos):
        consultas += 1
        try:
            if _c is None:
                _c = Client(impersonate="chrome_145", impersonate_os="macos", referer=True, cookie_store=True, timeout=60)
            h = _c.get("https://www.google.com/travel/flights/search", params={"tfs": t, "hl": "es", "curr": "COP", "gl": "CO"}).text
            s = LexborHTMLParser(h).css_first(r"script.ds\:1")
            if s:
                d, _ = json.JSONDecoder().raw_decode(s.text().split("data:", 1)[1])
                if d and len(d) > 3:
                    time.sleep(1.2)
                    return d
        except Exception:
            pass
        _c = None
        time.sleep(4 + 5 * k)
    fallos += 1
    return None

def hm(v):
    v = list(v or []) + [None, None]
    return f"{v[0] or 0:02d}:{v[1] or 0:02d}"

def opciones(d):
    out = []
    if not d or len(d) < 4: return out
    for blk in (d[2], d[3]):
        if not blk or not blk[0]: continue
        for k in blk[0]:
            try:
                f = k[0]; precio = k[1][0][1]
                if not precio: continue
                segs = [{"de": s[3], "a": s[6], "sale": hm(s[8]), "llega": hm(s[10]),
                         "fsale": "%04d-%02d-%02d" % tuple(s[20]), "fllega": "%04d-%02d-%02d" % tuple(s[21]),
                         "al": s[22][0], "num": s[22][1], "aerolinea": s[22][3] or s[22][0], "min": s[11], "avion": s[17]}
                        for s in f[2]]
                esc = []
                for i in range(len(segs) - 1):
                    a, b = segs[i], segs[i + 1]
                    t1 = datetime.fromisoformat(f"{a['fllega']}T{a['llega']}")
                    t2 = datetime.fromisoformat(f"{b['fsale']}T{b['sale']}")
                    # (la diferencia horaria entre aeropuertos de escala es pequeña; se usa el dato de Google si existe)
                    m = None
                    try:
                        m = f[13][i][0]
                    except Exception:
                        pass
                    if m is None: m = int((t2 - t1).total_seconds() // 60)
                    esc.append({"en": a["a"], "min": m, "noche": a["fllega"] != b["fsale"] or t2.hour < 5})
                total = f[9] if len(f) > 9 and isinstance(f[9], int) else sum(s["min"] or 0 for s in segs) + sum(e["min"] for e in esc)
                out.append({"precio": int(precio), "aerolineas": "/".join(f[1]) if f[1] else segs[0]["aerolinea"],
                            "segs": segs, "escalas": esc, "min": total,
                            "clave": "+".join(s["al"] + s["num"] for s in segs)})
            except Exception:
                continue
    vistos, uniq = set(), []
    for o in sorted(out, key=lambda o: (o["precio"], o["min"])):
        if o["clave"] in vistos: continue
        vistos.add(o["clave"]); uniq.append(o)
    return uniq

def entrada_eeuu(o):
    for s in o["segs"]:
        if s["a"] in US:
            return s["a"]
    return None

def calificar(o, reg):
    """Calificación de 1 a 5: precio frente al presupuesto, escalas, duración y riesgo de conexión."""
    n = 5.0
    motivos = []
    p = o["precio"]
    if p > META:
        n -= 1.5; motivos.append("por encima del presupuesto")
    elif p > IDEAL:
        n -= 0.5
    for tr, nombre in ((o, "ida"), (reg, "regreso")):
        if not tr: continue
        ne = len(tr["escalas"])
        if ne == 0: motivos.append(f"{nombre} directo")
        n -= 0.5 * ne
        if ne >= 2: motivos.append(f"{nombre} con {ne} escalas")
        if tr["min"] and tr["min"] > 13 * 60:
            n -= 0.5; motivos.append(f"{nombre} de más de 13 h")
        if any(e["noche"] for e in tr["escalas"]):
            n -= 0.5; motivos.append(f"escala de noche en el {nombre}")
        if any(e["min"] > 8 * 60 for e in tr["escalas"]):
            n -= 0.5; motivos.append(f"escala de más de 8 h en el {nombre}")
    ent = entrada_eeuu(o)
    if ent and ent != DEST:
        lay = next((e["min"] for e in o["escalas"] if e["en"] == ent), None)
        if lay is not None and lay < 150:
            n -= 1; motivos.append(f"conexión corta en {ent} para pasar migración")
    if reg:
        ent_r = next((e for e in reg["escalas"] if e["en"] in US and e["en"] != DEST), None)
        if ent_r and ent_r["min"] < 90:
            n -= 0.5; motivos.append(f"conexión corta en {ent_r['en']} al regreso")
    n = max(1.0, min(5.0, n))
    palabra = "Excelente" if n >= 4.5 else "Muy buena" if n >= 4 else "Buena" if n >= 3 else "Aceptable" if n >= 2 else "Con reparos"
    return {"nota": round(n * 2) / 2, "palabra": palabra, "motivos": motivos}


# ---------------- estado ----------------
try:
    estado = json.load(open(EIN)) if EIN != "-" else {}
except Exception:
    estado = {}
estado.setdefault("combos", {})
estado.setdefault("aerolineas", {})
estado.setdefault("regresos", {})
estado.setdefault("historial", [])
rot = estado.get("rot", 0)
avisos = []

hora_al = {}
def ver_al(o, cid, solo_filtro=False):
    al = o["aerolineas"]
    if al not in hora_al or o["precio"] < hora_al[al]["precio"]:
        hora_al[al] = {"precio": o["precio"], "combo": cid, "visto": AHORA.isoformat(timespec="minutes"),
                       "ruta": "-".join([o["segs"][0]["de"]] + [s["a"] for s in o["segs"]]), "solo_filtro": solo_filtro}

# 1) ida y vuelta para cada combinación de fechas (el precio ya es el total ida+regreso)
nuevas = 0
for ida, vuelta in COMBOS:
    cid = f"{ida[5:]}_{vuelta[5:]}"
    t = tfs([leg(ida, ORIG, DEST), leg(vuelta, DEST, ORIG)])
    ops = opciones(raw(t))
    if not ops:
        estado["combos"].setdefault(cid, {"ida": ida, "vuelta": vuelta})["error"] = AHORA.isoformat(timespec="minutes")
        continue
    nuevas += 1
    estado["combos"][cid] = {"ida": ida, "vuelta": vuelta, "visto": AHORA.isoformat(timespec="minutes"),
                             "url": url(t), "opciones": ops[:8]}
    for o in ops:
        ver_al(o, cid)

# 2) aerolíneas que no salen en la lista general (rotando: 3 por corrida)
for k in range(3):
    al = AEROLINEAS_EXTRA[(rot + k) % len(AEROLINEAS_EXTRA)]
    ida, vuelta = COMBOS[(rot + k) % len(COMBOS)]
    t = tfs([leg(ida, ORIG, DEST, aerolineas=[al]), leg(vuelta, DEST, ORIG, aerolineas=[al])])
    ops = opciones(raw(t, intentos=2))
    cid = f"{ida[5:]}_{vuelta[5:]}"
    if ops:
        o = ops[0]
        ver_al(o, cid, solo_filtro=True)
        c = estado["combos"].get(cid)
        if c and c.get("opciones") is not None and all(x["clave"] != o["clave"] for x in c["opciones"]):
            c["opciones"].append(o)
    else:
        estado.setdefault("sin_vuelos", {})[NOMBRE_AL.get(al, al)] = AHORA.isoformat(timespec="minutes")
estado["rot"] = rot + 3
estado["aerolineas"].update(hora_al)

# 3) detalle del regreso para las opciones más baratas
cands = []
for cid, c in estado["combos"].items():
    for o in c.get("opciones") or []:
        cands.append((o["precio"], o["min"], cid, o))
cands.sort(key=lambda x: (x[0], x[1]))
# orden: primero la más barata de cada aerolínea, luego vuelos de ida distintos, luego el resto
orden, vistos_al, vistos_ida = [], set(), set()
for x in cands:
    if x[3]["aerolineas"] not in vistos_al:
        vistos_al.add(x[3]["aerolineas"]); orden.append(x)
for x in cands:
    if x not in orden and x[3]["clave"] not in vistos_ida and x[0] <= META * 1.2:
        vistos_ida.add(x[3]["clave"]); orden.append(x)
orden += [x for x in cands if x not in orden]
cands = orden
hechos = 0
for precio, _, cid, o in cands:
    if hechos >= MAX_REGRESOS: break
    rk = f"{cid}|{o['clave']}"
    prev = estado["regresos"].get(rk)
    fresco = prev and prev.get("visto", "") >= (AHORA - timedelta(hours=6)).isoformat(timespec="minutes") and prev.get("precio_ida") == precio
    if fresco: continue
    c = estado["combos"][cid]
    sel = [(s["de"], s["fsale"], s["a"], s["al"], s["num"]) for s in o["segs"]]
    t = tfs([leg(c["ida"], ORIG, DEST, sel), leg(c["vuelta"], DEST, ORIG)])
    regs = opciones(raw(t, intentos=2))
    hechos += 1
    if not regs: continue
    r0 = regs[0]
    selr = [(s["de"], s["fsale"], s["a"], s["al"], s["num"]) for s in r0["segs"]]
    tb = tfs([leg(c["ida"], ORIG, DEST, sel), leg(c["vuelta"], DEST, ORIG, selr)])
    estado["regresos"][rk] = {"visto": AHORA.isoformat(timespec="minutes"), "precio_ida": precio,
                              "precio": r0["precio"], "regreso": r0, "otros": regs[1:4],
                              "url_reserva": url(tb, "booking"), "url_regresos": url(t)}

# limpiar regresos viejos (más de 3 días)
lim = (AHORA - timedelta(days=3)).isoformat(timespec="minutes")
estado["regresos"] = {k: v for k, v in estado["regresos"].items() if v.get("visto", "") >= lim}

# ---------------- resumen ----------------
def plata(x):
    return "$" + f"{int(x):,}".replace(",", ".") if x else "—"

filas = []
for cid, c in estado["combos"].items():
    for o in c.get("opciones") or []:
        rg = estado["regresos"].get(f"{cid}|{o['clave']}")
        reg = rg["regreso"] if rg else None
        tarifa = rg["precio"] if rg else o["precio"]
        m = MALETAS.get(o["aerolineas"])
        precio = tarifa + m["valor"] if m else None
        orden = precio if precio else tarifa + 700_000
        filas.append({"cid": cid, "c": c, "o": o, "rg": rg, "tarifa": tarifa, "maleta": m["valor"] if m else None,
                      "precio": precio, "orden": orden, "cal": calificar(dict(o, precio=orden), reg)})
filas.sort(key=lambda f: (f["orden"], -f["cal"]["nota"], f["o"]["min"]))
estado["resumen_cal"] = {f"{f['cid']}|{f['o']['clave']}": f["cal"] for f in filas}

estado["maletas"] = MALETAS
mejor = next((f for f in filas if f["precio"]), None)
if mejor:
    estado["historial"].append({"t": AHORA.isoformat(timespec="minutes"), "mejor": mejor["precio"]})
    estado["historial"] = estado["historial"][-500:]
    m = estado.get("minimo")
    if not m or mejor["precio"] < m["precio"]:
        estado["minimo"] = {"precio": mejor["precio"], "combo": mejor["cid"], "aerolineas": mejor["o"]["aerolineas"],
                            "hora": AHORA.isoformat(timespec="minutes")}
if nuevas == 0:
    avisos.append("Google Flights no respondió esta hora; la página muestra los últimos precios guardados.")
estado["actualizado"] = AHORA.isoformat(timespec="minutes")
estado["ultima_ok"] = AHORA.isoformat(timespec="minutes") if nuevas else estado.get("ultima_ok")
estado["consultas"] = consultas
json.dump(estado, open(EOUT, "w"), ensure_ascii=False)

MES = {"05": "may"}
def fechas(c):
    return f"{int(c['ida'][8:])} → {int(c['vuelta'][8:])} may"

L = []
dentro = [f for f in filas if f["precio"] and f["precio"] <= META]
prev_mejor = next((h["mejor"] for h in reversed(estado["historial"][:-1]) if h.get("mejor")), None)
if mejor:
    m = estado["minimo"]
    nuevo_min = m["hora"] == AHORA.isoformat(timespec="minutes") and prev_mejor and mejor["precio"] < prev_mejor
    if nuevo_min:
        L.append(f"🔥 Nuevo precio más bajo con maleta: {plata(mejor['precio'])} ida y vuelta")
    cambio = ""
    if prev_mejor:
        dif = mejor["precio"] - prev_mejor
        cambio = " · igual que antes" if dif == 0 else (f" · 🔻 bajó {plata(-dif)}" if dif < 0 else f" · 🔺 subió {plata(dif)}")
    L.append(f"✈️ Nueva York (JFK) · {AHORA.strftime('%d/%m %I:%M %p').lower()} · mejor con maleta: {plata(mejor['precio'])} ({mejor['o']['aerolineas']}, {fechas(mejor['c'])}){cambio}")
    L.append(f"{len(dentro)} opciones dentro de {plata(META)} (ida y vuelta, 1 persona, tarifa + maleta de 23 kg).")
    for k, f in enumerate((dentro or filas)[:3], 1):
        o = f["o"]
        esc = len(o["escalas"])
        L.append(f"{k}. {plata(f['precio'])} (tarifa {plata(f['tarifa'])} + maleta) · {fechas(f['c'])} · {o['aerolineas']} · ida {'directo' if not esc else str(esc) + ' escala' + ('s' if esc > 1 else '')}"
                 + f" · {f['cal']['palabra']} ({str(f['cal']['nota']).replace('.0', '')}/5)")
    if not dentro:
        L.append(f"Todavía nada ≤ {plata(META)}. Faltan {plata(mejor['precio'] - META)}.")
else:
    L.append("✈️ Nueva York (JFK): todavía no hay precios guardados.")
for a in avisos:
    L.append("⚠️ " + a)
print("\n".join(L))
