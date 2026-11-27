import sys, json, html
from datetime import datetime, timedelta, timezone

# Uso: python3 pagina.py <estado.json> <salida.html>
E = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
TZ = timezone(timedelta(hours=-5))
META, IDEAL = 2_600_000, 2_200_000
FIN_TXT = "Se actualiza cada hora hasta el 31 de diciembre de 2026."
SALIDAS = [("2027-05-02", "Dom 2"), ("2027-05-03", "Lun 3"), ("2027-05-04", "Mar 4"), ("2027-05-05", "Mié 5"), ("2027-05-06", "Jue 6")]
REGRESOS = [("2027-05-15", "Sáb 15"), ("2027-05-16", "Dom 16"), ("2027-05-17", "Lun 17"), ("2027-05-18", "Mar 18"), ("2027-05-19", "Mié 19")]
DIA = {"2027-05-02": "dom 2 may", "2027-05-03": "lun 3 may", "2027-05-04": "mar 4 may", "2027-05-05": "mié 5 may",
       "2027-05-06": "jue 6 may", "2027-05-07": "vie 7 may", "2027-05-15": "sáb 15 may", "2027-05-16": "dom 16 may",
       "2027-05-17": "lun 17 may", "2027-05-18": "mar 18 may", "2027-05-19": "mié 19 may", "2027-05-20": "jue 20 may"}
CIUDAD = {"MDE": "Medellín", "BOG": "Bogotá", "JFK": "Nueva York", "PTY": "Panamá", "MIA": "Miami", "FLL": "Fort Lauderdale",
          "CLT": "Charlotte", "ATL": "Atlanta", "IAH": "Houston", "DFW": "Dallas", "SAL": "San Salvador", "LIM": "Lima",
          "SJO": "San José", "MCO": "Orlando", "SDQ": "Santo Domingo", "MEX": "Ciudad de México", "ORD": "Chicago",
          "IAD": "Washington", "EWR": "Newark", "BOS": "Boston", "CTG": "Cartagena", "CLO": "Cali", "UIO": "Quito",
          "GUA": "Guatemala", "SJU": "San Juan", "TPA": "Tampa", "PHL": "Filadelfia", "DTW": "Detroit"}
e = html.escape

def plata(x):
    return "$" + f"{int(x):,}".replace(",", ".") if x else "—"

def corto(x):
    return f"${x/1e6:.2f} M".replace(".", ",") if x else "—"

def hora12(iso):
    d = datetime.fromisoformat(iso)
    h = d.strftime("%I:%M").lstrip("0")
    return f"{h} {'am' if d.hour < 12 else 'pm'}"

def h12(hhmm):
    h, m = map(int, hhmm.split(":"))
    return f"{(h % 12) or 12}:{m:02d} {'am' if h < 12 else 'pm'}"

def ciudad(c):
    return CIUDAD.get(c, c)

def dur(m):
    if not m: return ""
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60:02d}"

def clase(p):
    if not p: return "na"
    if p <= IDEAL: return "ideal"
    if p <= META: return "meta"
    return "lejos"

def estrellas(n):
    llenas = int(n)
    media = (n - llenas) >= 0.5
    return "★" * llenas + ("½" if media else "") + f' <span class="num">{str(n).replace(".0", "").replace(".", ",")}/5</span>'

combos = E.get("combos", {})
regresos = E.get("regresos", {})
cals = E.get("resumen_cal", {})
MAL = E.get("maletas", {})

filas = []
for cid, c in combos.items():
    for o in c.get("opciones") or []:
        k = f"{cid}|{o['clave']}"
        rg = regresos.get(k)
        tarifa = rg["precio"] if rg else o["precio"]
        m = MAL.get(o["aerolineas"])
        precio = tarifa + m["valor"] if m else None
        filas.append({"cid": cid, "c": c, "o": o, "rg": rg, "tarifa": tarifa, "maleta": m, "precio": precio,
                      "orden": precio or tarifa + 700_000,
                      "cal": cals.get(k) or {"nota": 3, "palabra": "—", "motivos": []}})
filas.sort(key=lambda f: (f["orden"], -f["cal"]["nota"], f["o"]["min"]))
mejor = next((f for f in filas if f["precio"]), None)
dentro = [f for f in filas if f["precio"] and f["precio"] <= META]

def precio_txt(f):
    return plata(f["precio"]) if f["precio"] else plata(f["tarifa"]) + " + maleta"

def desglose(f):
    if f["maleta"]:
        est = " (estimado)" if "estimado" in f["maleta"]["fuente"] else ""
        return f'Tarifa {plata(f["tarifa"])} + maleta {plata(f["maleta"]["valor"])}{est}'
    return f'Tarifa {plata(f["tarifa"])} · costo de la maleta sin dato: confírmalo con la aerolínea'


# ---------- héroe ----------
if mejor:
    p = mejor["precio"]
    if p > META:
        frase = f"Faltan <b>{plata(p - META)}</b> para llegar al presupuesto de {plata(META)}."
    else:
        frase = (f"Está <b>{plata(META - p)} por debajo</b> del presupuesto de {plata(META)}. "
                 f"Hay <b>{len(dentro)}</b> opciones dentro del presupuesto.")
    reco = ""
    cand = [f for f in dentro if f["rg"]]
    if cand:
        r = max(cand, key=lambda f: (f["cal"]["nota"], -f["precio"]))
        if r["cal"]["nota"] > mejor["cal"]["nota"]:
            rc = r["c"]
            r["reco"] = True
            reco = (f'<div class="reco"><p><b>La mejor calificada dentro del presupuesto:</b> {plata(r["precio"])} · {e(r["o"]["aerolineas"])} · '
                    f'{e(DIA.get(rc["ida"], ""))} → {e(DIA.get(rc["vuelta"], ""))} · {e(r["cal"]["palabra"])} {estrellas(r["cal"]["nota"])} · <a href="#reco">Ver</a></p></div>')
    lo, hi = 1_500_000, 3_400_000
    pos = lambda x: max(0, min(100, (x - lo) / (hi - lo) * 100))
    c = mejor["c"]
    heroe = f'''
  <p class="kicker">Mejor precio ida y vuelta, con maleta de 23 kg</p>
  <p class="grande {clase(p)}">{plata(p)} <small>1 persona</small></p>
  <p class="sub"><b>{e(desglose(mejor))}</b><br>{e(DIA.get(c["ida"], c["ida"]))} → {e(DIA.get(c["vuelta"], c["vuelta"]))} · {e(mejor["o"]["aerolineas"])} · {e(mejor["cal"]["palabra"])}</p>
  <div class="escala" role="img" aria-label="Precio {plata(p)} frente al presupuesto {plata(META)}">
    <div class="zona z-ideal" style="width:{pos(IDEAL):.1f}%"></div>
    <div class="zona z-meta" style="left:{pos(IDEAL):.1f}%;width:{pos(META)-pos(IDEAL):.1f}%"></div>
    <div class="punto {clase(p)}" style="left:{pos(p):.1f}%"><span>Hoy</span></div>
  </div>
  <div class="escala-lbl"><span class="izq" style="left:{pos(IDEAL):.1f}%">Excelente {corto(IDEAL)}</span><span class="der" style="left:{pos(META):.1f}%">Presupuesto {corto(META)}</span></div>
  <p class="frase">{frase}</p>
  <a class="btn" href="#op-1">Ver esta opción vuelo por vuelo</a>{reco}'''
else:
    heroe = '<p class="kicker">Mejor precio ida y vuelta, con maleta de 23 kg</p><p class="grande na">Buscando…</p><p class="frase">Todavía no hay precios guardados. La primera revisión llega en menos de una hora.</p>'

# ---------- cuadrícula ----------
mejor_combo = {}
for f in filas:
    if f["cid"] not in mejor_combo or (f["precio"] and not mejor_combo[f["cid"]]["precio"]):
        mejor_combo[f["cid"]] = f
celdas = ['<div class="g-esq">Sale ↓ · Regresa →</div>'] + [f'<div class="g-col"><b>{e(n)}</b></div>' for _, n in REGRESOS]
for s, sn in SALIDAS:
    celdas.append(f'<div class="g-fila"><b>{e(sn)}</b></div>')
    for r, _ in REGRESOS:
        cid = f"{s[5:]}_{r[5:]}"
        f = mejor_combo.get(cid)
        if cid not in combos and not f:
            celdas.append('<div class="celda off" aria-label="Fecha fuera del plan"></div>')
        elif not f:
            celdas.append('<div class="celda na"><span class="p">—</span></div>')
        else:
            es = f is mejor
            if not f["precio"]:
                celdas.append(f'<a href="#f-{cid}" class="celda na"><span class="p">{corto(f["tarifa"])}+</span><span class="m">sin dato de maleta</span></a>')
                continue
            noches = (datetime.fromisoformat(r) - datetime.fromisoformat(s)).days
            celdas.append(f'<a href="#f-{cid}" class="celda {clase(f["precio"])}{" mejor" if es else ""}">'
                          + ('<span class="tag">Mejor</span>' if es else "")
                          + f'<span class="p">{corto(f["precio"])}</span><span class="m">{noches} noches</span></a>')
grid = "\n".join(celdas)

# ---------- por aerolínea ----------
def con_m(n, a):
    m = MAL.get(n)
    return a["precio"] + m["valor"] if m else None
als = sorted(E.get("aerolineas", {}).items(), key=lambda kv: con_m(*kv) or kv[1]["precio"] + 700_000)
filas_al = "".join(
    f'<tr><td><b>{e(n)}</b></td><td class="num">{plata(a["precio"])}</td><td class="num">' + (f'<span class="pill {clase(con_m(n, a))}">{plata(con_m(n, a))}</span>' if con_m(n, a) else '<span class="mute">sin dato</span>') + '</td>'
    f'<td>{e(" → ".join(ciudad(x) for x in a["ruta"].split("-")))}</td>'
    f'<td>{e(DIA.get("2027-" + a["combo"][:5], "")).split(" may")[0]} → {e(DIA.get("2027-" + a["combo"][6:], ""))}</td></tr>'
    for n, a in als)
sin = sorted((E.get("sin_vuelos") or {}).keys() - {n for n, _ in als})
sin_txt = f'<p class="nota">Sin vuelos de ida y vuelta a JFK en una sola reserva en estas fechas: {e(", ".join(sin))}.</p>' if sin else ""
aerolineas = f'''
<section class="band" id="aerolineas">
  <h2>Precio más bajo por aerolínea</h2>
  <div class="scroll"><table><thead><tr><th>Aerolínea</th><th class="num">Tarifa más barata</th><th class="num">Con maleta</th><th>Ruta de ida</th><th>Fechas</th></tr></thead><tbody>{filas_al}</tbody></table></div>
  {sin_txt}
</section>''' if als else ""

# ---------- tarjetas ----------
def bloque(titulo, fecha, tr):
    if not tr: return ""
    segs = tr["segs"]
    items = ""
    for k, s in enumerate(segs):
        items += f'<li><span class="t">{e(h12(s["sale"]))}</span><span class="a"><b>{e(ciudad(s["de"]))}</b> {e(s["de"])}</span><span class="n">{e(s["al"] + " " + s["num"])}</span></li>'
        if k < len(segs) - 1:
            es = tr["escalas"][k] if k < len(tr["escalas"]) else {"min": 0, "noche": False}
            items += f'<li class="esc"><span class="t"></span><span class="a">Escala en {e(ciudad(s["a"]))}: {e(dur(es["min"]))}{" · de noche" if es.get("noche") else ""}</span></li>'
    fin = segs[-1]
    mas = " (+1 día)" if fin["fllega"] != segs[0]["fsale"] else ""
    items += f'<li><span class="t">{e(h12(fin["llega"]))}</span><span class="a"><b>{e(ciudad(fin["a"]))}</b> {e(fin["a"])}{mas}</span><span class="n"></span></li>'
    return f'<div class="tramo"><h3>{e(titulo)} · {e(DIA.get(fecha, fecha))} <span>{e(dur(tr["min"]))}</span></h3><ol>{items}</ol></div>'

def resumen_tramo(tr):
    n = len(tr["escalas"])
    via = ", ".join(ciudad(x["en"]) for x in tr["escalas"])
    return ("Directo" if n == 0 else f"{n} escala{'s' if n > 1 else ''} ({via})") + f" · {dur(tr['min'])}"

def tarjeta(n, f, abierta):
    c, o, rg, cal = f["c"], f["o"], f["rg"], f["cal"]
    reg = rg["regreso"] if rg else None
    ida = bloque("Ida", c["ida"], o)
    vuelta = bloque("Regreso", c["vuelta"], reg) if reg else '<div class="tramo vacio">El detalle del regreso se completa en la próxima revisión. El precio ya incluye ida y regreso.</div>'
    chips = [f'<span class="cal {clase(f["precio"])}">{e(cal["palabra"])} · {estrellas(cal["nota"])}</span>',
             f'<span class="{"" if f["maleta"] else "ojo"}">{e(desglose(f))}</span>']
    for m in cal.get("motivos", [])[:4]:
        ojo = any(w in m for w in ("corta", "noche", "encima", "más de"))
        chips.append(f'<span class="{"ojo" if ojo else ""}">{e(m[0].upper() + m[1:])}</span>')
    otros = ""
    if rg and rg.get("otros"):
        otros = "<h4>Otros regresos para esta misma ida</h4>" + "".join(
            f'<div class="alt"><span class="ap">{plata(x["precio"] + (f["maleta"]["valor"] if f["maleta"] else 0))}</span><div class="lv"><b>{e(h12(x["segs"][0]["sale"]))} → {e(h12(x["segs"][-1]["llega"]))}</b> · {e(x["aerolineas"])}<span>{e(resumen_tramo(x))}</span></div></div>'
            for x in rg["otros"])
    otras_f = ""
    if f.get("otras_fechas"):
        otras_f = "<h4>Los mismos vuelos en otras fechas</h4><p class=\"fechas\">" + " ".join(
            f'<a href="{e((x["rg"] or {}).get("url_reserva") or x["c"].get("url") or "#")}" target="_blank" rel="noopener">{e(DIA.get(x["c"]["ida"], "")[:-4])} → {e(DIA.get(x["c"]["vuelta"], "")[:-4])} · <b>{precio_txt(x)}</b></a>'
            for x in f["otras_fechas"][:6]) + "</p>"
    url_r = (rg or {}).get("url_reserva") or c.get("url") or ""
    botones = f'<a class="btn" href="{e(url_r)}" target="_blank" rel="noopener">Ver precios y reservar en Google Flights</a>' if url_r.startswith("https://") else ""
    visto = (rg or {}).get("visto") or c.get("visto")
    anc = f' id="op-{n}"' if n else ""
    es_reco = f.get("reco") or any(x.get("reco") for x in f.get("otras_fechas", []))
    reco_tag = '<span class="sr">⭐ Mejor calificada</span>' if es_reco else ""
    return (f'<details class="op {clase(f["precio"])}"{" open" if abierta else ""}{anc}>'
            f'<summary><span class="sn">{e(DIA.get(c["ida"], ""))} → {e(DIA.get(c["vuelta"], ""))} {reco_tag}</span><span class="sp"><b>{precio_txt(f)}</b></span>'
            f'<span class="sa">{e(o["aerolineas"])} · ida: {e(resumen_tramo(o))}' + (f' · regreso: {e(resumen_tramo(reg))}' if reg else "") + '</span>'
            f'<span class="sc">{e(cal["palabra"])} · {estrellas(cal["nota"])}</span></summary>'
            f'<div class="cuerpo"><div class="chips">{"".join(chips)}</div><div class="tramos">{ida}{vuelta}</div>{otras_f}{otros}{botones}'
            f'<p class="nota">Revisado {e(hora12(visto)) if visto else "—"}. Total ida y vuelta para 1 persona: tarifa más barata (incluye equipaje de mano) + 1 maleta de bodega de 23 kg. En Google Flights verás la tarifa sola; la maleta se agrega al comprar o se elige una tarifa que ya la incluya.</p></div></details>')

def clave_grupo(f):
    r = f["rg"]["regreso"]["clave"] if f["rg"] else "?"
    return f["o"]["clave"] + "|" + r
grupos, orden = {}, []
for f in filas:
    g = clave_grupo(f)
    if g not in grupos:
        grupos[g] = []; orden.append(g)
    grupos[g].append(f)
TOP = 8
anclas = {}
for f in filas:
    anclas.setdefault(f["cid"], f)
def tarjeta_ancla(n, f, abierta):
    t = tarjeta(n, f, abierta)
    if f.get("reco") or any(x.get("reco") for x in f.get("otras_fechas", [])):
        t = '<div id="reco"></div>' + t
    if anclas.get(f["cid"]) is f:
        t = f'<div id="f-{f["cid"]}"></div>' + t
    return t
lista = [grupos[g][0] for g in orden][:30]
for f in lista:
    f["otras_fechas"] = grupos[clave_grupo(f)][1:]
primeras = "".join(tarjeta_ancla(i + 1, f, i == 0) for i, f in enumerate(lista[:TOP]))
resto = "".join(tarjeta_ancla(0, f, False) for f in lista[TOP:])
todas = f'''
<section class="band" id="todas">
  <h2>Las mejores opciones</h2>
  <p class="nota">Ordenadas de menor a mayor precio. Toca una para ver los vuelos, las escalas y el enlace para reservar.</p>
  <div class="ops">{primeras}</div>
  {f'<details class="mas"><summary>Ver {len(lista) - TOP} opciones más</summary><div class="ops">{resto}</div></details>' if resto else ""}
</section>''' if filas else ""

# ---------- gráfica ----------
hist = [h for h in E.get("historial", []) if h.get("mejor")]
grafica = ""
if len(hist) >= 2:
    W, H = 600, 150
    ys = [h["mejor"] for h in hist]
    lo = min(ys + [META]) - 100_000
    hi = max(ys + [META]) + 100_000
    X = lambda k: k / (len(hist) - 1) * W
    Y = lambda y: H - (y - lo) / (hi - lo) * H
    pts = " ".join(f"{X(k):.1f},{Y(y):.1f}" for k, y in enumerate(ys))
    ym = Y(META)
    grafica = f'''
<section class="band" id="historial">
  <h2>Cómo se ha movido el mejor precio</h2>
  <div class="graf">
    <svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true">
      <line x1="0" x2="{W}" y1="{ym:.1f}" y2="{ym:.1f}" class="lmeta"/>
      <polyline points="{pts}" class="linea"/>
    </svg>
    <span class="gmeta" style="top:{ym/H*100:.1f}%">Presupuesto {corto(META)}</span>
  </div>
  <div class="gpie"><span>{e(hist[0]["t"][8:10])}/{e(hist[0]["t"][5:7])} · {corto(ys[0])}</span><span>Ahora · {corto(ys[-1])}</span></div>
</section>'''

ayuda = f'''
<section class="band suave" id="ayuda">
  <details class="info"><summary>¿Cómo leer esta página?</summary>
  <div class="cuerpo">
    <p><b>Qué incluye el precio.</b> Es el total de ida y vuelta para 1 persona, en pesos con impuestos: la tarifa más barata (que ya trae el equipaje de mano) más 1 maleta de bodega de 23 kg. En esta ruta las tarifas más baratas no incluyen la maleta, por eso se suma aparte. Costo de la maleta ida y vuelta: {"; ".join(f"{n.title() if n.isupper() else n} {plata(v['valor'])} ({v['fuente']})" for n, v in MAL.items())}.</p>
    <p><b>Al comprar.</b> Puedes pagar la tarifa más barata y agregar la maleta, o elegir una tarifa que ya la traiga (Avianca Classic, Copa Classic, American Main Cabin). Compara las dos en la página de la aerolínea y quédate con la más barata.</p>
    <p><b>Fechas.</b> Salida entre el 2 y el 6 de mayo y regreso entre el 15 y el 19 de mayo de 2027, para viajes de 12 a 14 noches. Si la salida es después del 4 de mayo, el regreso es desde el 17.</p>
    <p><b>Colores.</b> Verde oscuro: excelente (hasta {corto(IDEAL)}). Verde claro: dentro del presupuesto (hasta {corto(META)}). Sin color: por encima del presupuesto.</p>
    <p><b>Calificación de 1 a 5.</b> Parte de 5 y baja medio punto por cada escala, por vuelos de más de 13 horas, por escalas de noche o de más de 8 horas, y si el precio pasa de {corto(IDEAL)}. Baja un punto si la conexión en el primer aeropuerto de Estados Unidos dura menos de 2 h 30 min, porque ahí se pasa migración y se recoge la maleta.</p>
    <p><b>Antes de comprar.</b> Abre el enlace, elige la tarifa que diga que incluye maleta de bodega y confirma que la maleta sea de 23 kg. Spirit y Frontier permiten maletas de 18 kg.</p>
  </div></details>
</section>'''

act = E.get("actualizado")
prox = " · se revisa cada hora"
ok = E.get("ultima_ok")
viejo = ok and act and ok != act

page = f'''<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vuelos a Nueva York · mayo 2027</title>
<meta name="description" content="Medellín → Nueva York (JFK), ida y vuelta con maleta de 23 kg. Precios actualizados cada hora.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;800&display=swap" rel="stylesheet">
<style>
/* VOICE: calma y claridad de tablero de aeropuerto, nada de ruido
   IDEA: tarjeta de embarque + tablero de salidas
   PICTURE: precio grande sobre la regla del presupuesto y la cuadrícula de fechas
   COLOUR and TYPE: azul de Nueva York de noche, verde solo para "dentro del presupuesto"; Manrope
   LAYOUT: una columna en el celular, bloques anchos en pantalla grande */
:root{{color-scheme:light dark;--bg:light-dark(#f5f7fa,#0c131c);--card:light-dark(#ffffff,#141e2b);--ink:light-dark(#121b28,#e8eef6);--mute:light-dark(#596779,#94a2b5);--line:light-dark(#e2e7ee,#243244);--sky:light-dark(#17407a,#86b4ef);--skyb:light-dark(#e8eff9,#1a2a40);--ok:light-dark(#137449,#5fd3a0);--okb:light-dark(#e1f3ea,#11351f);--meta:light-dark(#4a9459,#8fd39b);--metab:light-dark(#eef7e6,#1b3220);--warn:light-dark(#9a5b00,#f2c46d);--warnb:light-dark(#fdf3e2,#3a2c12)}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Manrope,system-ui,sans-serif;overflow-x:clip}}
.wrap{{max-width:980px;margin:0 auto}}
.band{{padding:clamp(22px,4vw,40px) max(5vw,16px)}}
header.band{{padding-bottom:0}}
.ruta{{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 12px;margin:0}}
.ruta h1{{font-size:clamp(26px,5vw,40px);line-height:1.05;margin:0;font-weight:800;text-wrap:balance}}
.ruta span{{color:var(--mute);font-size:15px}}
.act{{color:var(--mute);font-size:14px;margin:6px 0 0}}.act .ojo{{color:var(--warn)}}
.heroe{{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:clamp(20px,4vw,34px);margin-top:18px}}
.kicker{{margin:0;color:var(--mute);font-weight:600}}
.grande{{font-size:clamp(40px,9vw,64px);font-weight:800;line-height:1.05;margin:4px 0 6px;font-variant-numeric:tabular-nums;white-space:nowrap}}
.grande small{{font-size:16px;font-weight:600;color:var(--mute)}}
.grande.ideal{{color:var(--ok)}}.grande.meta{{color:var(--meta)}}.grande.na{{color:var(--mute)}}
.sub{{margin:0 0 18px;color:var(--mute)}}
.escala{{position:relative;height:12px;border-radius:99px;background:var(--line);margin:30px 0 6px}}
.zona{{position:absolute;top:0;bottom:0}}.z-ideal{{left:0;background:var(--okb);border-radius:99px 0 0 99px;box-shadow:inset 0 0 0 1px var(--ok)}}.z-meta{{background:var(--metab);box-shadow:inset 0 0 0 1px var(--meta)}}
.punto{{position:absolute;top:50%;width:22px;height:22px;border-radius:50%;transform:translate(-50%,-50%);background:var(--sky);border:3px solid var(--card);box-shadow:0 1px 4px #0003}}
.punto.ideal{{background:var(--ok)}}.punto.meta{{background:var(--meta)}}
.punto span{{position:absolute;bottom:26px;left:50%;transform:translateX(-50%);font-size:13px;font-weight:800;color:var(--sky)}}
.escala-lbl{{position:relative;height:20px;font-size:13px;color:var(--mute)}}.escala-lbl span{{position:absolute;white-space:nowrap}}.escala-lbl .izq{{transform:translateX(calc(-100% - 6px))}}.escala-lbl .der{{transform:translateX(6px)}}
.frase{{margin:14px 0 0}}
h2{{font-size:20px;margin:0 0 14px;font-weight:800}}
.grid{{display:grid;grid-template-columns:minmax(64px,.8fr) repeat(5,minmax(0,1fr));gap:6px}}
.g-esq{{font-size:11.5px;color:var(--mute);line-height:1.2;align-self:end;padding-bottom:4px}}
.g-col,.g-fila{{font-size:13px;color:var(--mute);line-height:1.25}}.g-col{{text-align:center;padding-bottom:2px;align-self:end}}.g-fila{{display:flex;align-items:center}}
.g-col b,.g-fila b{{color:var(--ink)}}
.celda{{position:relative;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 4px;display:flex;flex-direction:column;align-items:center;gap:1px;min-height:62px;justify-content:center;text-align:center}}
a.celda{{color:inherit;text-decoration:none}}a.celda:focus-visible{{outline:3px solid var(--sky);outline-offset:2px}}
.celda .p{{font-weight:800;font-size:clamp(12.5px,2.4vw,16px);font-variant-numeric:tabular-nums;white-space:nowrap}}
.celda .m{{font-size:11.5px;color:var(--mute)}}
.celda.ideal{{background:var(--okb);border-color:var(--ok)}}.celda.meta{{background:var(--metab);border-color:var(--meta)}}
.celda.off{{background:transparent;border-style:dashed;opacity:.45}}.celda.na .p{{color:var(--mute)}}
.celda.mejor{{box-shadow:0 0 0 2px var(--sky)}}
.tag{{position:absolute;top:-9px;left:50%;transform:translateX(-50%);background:var(--sky);color:var(--card);font-size:11px;font-weight:800;padding:0 7px;border-radius:99px}}
.leyenda{{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:var(--mute);margin-top:12px}}
.leyenda i{{display:inline-block;width:12px;height:12px;border-radius:4px;margin-right:6px;vertical-align:-1px;border:1px solid var(--line)}}
.chips{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}}
.chips>span{{background:var(--skyb);border-radius:99px;padding:5px 12px;font-size:14px}}
.chips .ojo{{background:var(--warnb);color:var(--warn)}}
.chips .cal.ideal{{background:var(--okb);color:var(--ok);font-weight:800}}.chips .cal.meta{{background:var(--metab);font-weight:800}}
.tramos{{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px}}
.tramo{{background:var(--bg);border:1px solid var(--line);border-radius:16px;padding:16px 18px}}
.tramo h3{{margin:0 0 10px;font-size:16px;display:flex;justify-content:space-between;gap:8px}}.tramo h3 span{{color:var(--mute);font-weight:600;font-size:14px;white-space:nowrap}}
.tramo ol{{list-style:none;margin:0;padding:0}}
.tramo li{{display:grid;grid-template-columns:5.2em 1fr auto;gap:10px;padding:4px 0;align-items:baseline}}
.tramo .t{{font-weight:800;font-variant-numeric:tabular-nums;white-space:nowrap}}.tramo .n{{font-size:12.5px;color:var(--mute);white-space:nowrap}}
.tramo li.esc .a{{font-size:13.5px;color:var(--mute);border-left:2px dotted var(--line);padding-left:10px;margin:2px 0}}
.tramo.vacio{{color:var(--mute);font-size:14px}}
.btn{{display:inline-flex;align-items:center;min-height:44px;margin-top:18px;padding:0 20px;border-radius:12px;background:var(--sky);color:var(--card);font-weight:800;text-decoration:none}}
.btn:focus-visible{{outline:3px solid var(--ink);outline-offset:2px}}
.ops{{display:flex;flex-direction:column;gap:10px}}
.op{{background:var(--card);border:1px solid var(--line);border-radius:16px}}
.op.ideal{{border-color:var(--ok)}}.op.meta{{border-color:var(--meta)}}
.op>summary{{cursor:pointer;list-style:none;display:grid;grid-template-columns:1fr auto;gap:2px 12px;padding:14px 18px;min-height:44px}}
.op>summary::-webkit-details-marker,.mas>summary::-webkit-details-marker,.info>summary::-webkit-details-marker{{display:none}}
.op>summary:focus-visible,.mas>summary:focus-visible,.info>summary:focus-visible{{outline:3px solid var(--sky);outline-offset:2px;border-radius:16px}}
.sn{{font-weight:800}}.sr{{display:inline-block;font-size:12px;background:var(--skyb);color:var(--sky);border-radius:99px;padding:0 8px;margin-left:4px;vertical-align:2px}}.sp{{text-align:right;white-space:nowrap;font-size:18px}}.sp b{{font-variant-numeric:tabular-nums}}
.op.ideal .sp{{color:var(--ok)}}
.sa{{grid-column:1/-1;font-size:13.5px;color:var(--mute)}}
.sc{{grid-column:1/-1;font-size:13.5px;color:var(--warn)}}.sc .num{{color:var(--mute)}}
.op>summary::after{{content:"Ver detalle ▾";grid-column:1/-1;font-size:13px;color:var(--sky);font-weight:600}}
.op[open]>summary::after{{content:"Ocultar ▴"}}
.cuerpo{{padding:0 18px 18px}}
.cuerpo h4{{margin:18px 0 8px;font-size:15px}}
.mas{{margin-top:12px}}.mas>summary,.info>summary{{cursor:pointer;list-style:none;font-weight:800;color:var(--sky);padding:12px 0;min-height:44px}}
.mas>summary::after{{content:" ▾"}}.mas[open]>summary::after{{content:" ▴"}}
.info>summary{{font-size:18px;color:var(--ink)}}.info>summary::after{{content:" ▾";color:var(--sky)}}.info[open]>summary::after{{content:" ▴"}}
.info .cuerpo{{padding:0}}.info p{{margin:0 0 12px;max-width:68ch}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{text-align:left;padding:9px 8px;border-bottom:1px solid var(--line);vertical-align:top}}th{{color:var(--mute);font-weight:600}}.num{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
.pill{{padding:2px 8px;border-radius:99px;font-weight:800}}.pill.ideal{{background:var(--okb);color:var(--ok)}}.pill.meta{{background:var(--metab)}}
.alt{{display:grid;grid-template-columns:auto 1fr;gap:12px;padding:10px 0;border-bottom:1px solid var(--line)}}
.ap{{font-weight:800;white-space:nowrap;font-variant-numeric:tabular-nums}}
.lv span{{display:block;font-size:13.5px;color:var(--mute)}}
.graf{{position:relative;height:160px;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:10px}}
.graf svg{{width:100%;height:100%;overflow:visible}}
.linea{{fill:none;stroke:var(--sky);stroke-width:3;vector-effect:non-scaling-stroke;stroke-linejoin:round}}
.lmeta{{stroke:var(--meta);stroke-dasharray:6 6;stroke-width:1.5;vector-effect:non-scaling-stroke}}
.gmeta{{position:absolute;right:16px;transform:translateY(-120%);font-size:12.5px;color:var(--meta);font-weight:600}}
.gpie{{display:flex;justify-content:space-between;font-size:13px;color:var(--mute);margin-top:6px}}
.suave{{background:var(--card);border-block:1px solid var(--line)}}
.mute{{color:var(--mute)}}.nota{{color:var(--mute);font-size:14px;margin:8px 0 0}}
footer{{color:var(--mute);font-size:13.5px}}
.scroll{{overflow-x:auto}}
.fechas{{display:flex;flex-wrap:wrap;gap:8px;margin:0}}.fechas a{{border:1px solid var(--line);border-radius:10px;padding:6px 10px;color:var(--ink);text-decoration:none;font-size:14px;min-height:36px;display:inline-flex;align-items:center;gap:4px}}.fechas a:focus-visible{{outline:3px solid var(--sky)}}
.reco{{margin-top:18px;padding:14px 16px;border-radius:14px;background:var(--skyb)}}.reco p{{margin:0}}.reco a{{color:var(--sky);font-weight:800}}
@media(max-width:600px){{.grid{{grid-template-columns:44px repeat(5,minmax(0,1fr));gap:4px}}.g-esq{{font-size:0}}.g-col,.g-fila{{font-size:12px}}.celda{{min-height:54px;padding:8px 2px;border-radius:10px}}.celda .m{{display:none}}.tramo li{{grid-template-columns:5em 1fr auto;gap:8px}}}}
</style></head><body><div class="wrap">
<header class="band">
  <div class="ruta"><h1>Medellín → Nueva York</h1><span>Aeropuerto JFK · 1 persona · equipaje de mano + maleta de 23 kg · mayo 2027</span></div>
  <p class="act">Actualizado {e(hora12(act)) if act else "—"} del {e(act[8:10]) if act else ""}/{e(act[5:7]) if act else ""}{prox}{' · <span class="ojo">Google Flights no respondió en la última revisión</span>' if viejo else ""}</p>
  <div class="heroe">{heroe}</div>
</header>
<section class="band" id="fechas">
  <h2>Precio ida y vuelta según las fechas</h2>
  <div class="grid">{grid}</div>
  <div class="leyenda"><span><i style="background:var(--okb);border-color:var(--ok)"></i>Excelente (≤ {corto(IDEAL)})</span><span><i style="background:var(--metab);border-color:var(--meta)"></i>Dentro del presupuesto (≤ {corto(META)})</span><span><i style="background:var(--card)"></i>Por encima</span><span><i style="border-style:dashed"></i>Fuera del plan de fechas</span></div>
</section>
{todas}
{aerolineas}
{grafica}
{ayuda}
<footer class="band">
  <p>Tarifas de Google Flights para todas las aerolíneas que venden Medellín → JFK en una sola reserva, en pesos con impuestos, más el costo de la maleta de bodega. Cambian a toda hora: confirma el precio antes de pagar.</p>
  <p>{FIN_TXT}</p>
</footer>
</div><script>{{
function abrir(){{const h=location.hash.slice(1);if(!h)return;let d=document.getElementById(h);while(d&&d.tagName!=="DETAILS")d=d.nextElementSibling;if(d&&d.tagName==="DETAILS"){{const p=d.closest("details.mas");if(p)p.open=true;d.open=true;d.scrollIntoView({{block:"start"}})}}}}
window.addEventListener("hashchange",abrir);abrir();
}}</script></body></html>'''
open(OUT, "w").write(page)
print("ok", len(page))
