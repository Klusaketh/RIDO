"""Builds the hand-laid-out report diagrams as SVG/HTML files (rendered to PNG separately)."""
import html, os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
FONT = "Arial, Helvetica, sans-serif"
INK, LINE, FILL, SOFT = "#1f2937", "#475569", "#eef2ff", "#f8fafc"

def esc(s): return html.escape(s)
class SVG:
    def __init__(s, w, h): s.w, s.h, s.p = w, h, []
    def add(s, x): s.p.append(x)
    def text(s, x, y, t, size=15, weight="normal", anchor="middle", color=INK, bg=False):
        lines = t.split("\n"); lh = size * 1.25; y0 = y - (len(lines) - 1) * lh / 2
        if bg:
            w = max(len(l) for l in lines) * size * 0.55 + 8; hh = len(lines) * lh + 4
            s.add(f'<rect x="{x-w/2}" y="{y0-lh/2-2-size*0.15}" width="{w}" height="{hh}" fill="#fff" opacity="0.92"/>')
        for i, l in enumerate(lines):
            s.add(f'<text x="{x}" y="{y0+i*lh}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}" dominant-baseline="middle">{esc(l)}</text>')
    def rect(s, x, y, w, h, t="", fill=FILL, size=15, weight="normal", rx=6, dash=False, stroke=LINE):
        d = ' stroke-dasharray="6 4"' if dash else ""
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"{d}/>')
        if t: s.text(x + w / 2, y + h / 2, t, size, weight)
    def ellipse(s, cx, cy, rx, ry, t, size=15):
        s.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{FILL}" stroke="{LINE}" stroke-width="1.6"/>'); s.text(cx, cy, t, size)
    def circle(s, cx, cy, r, t, size=14):
        s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{FILL}" stroke="{LINE}" stroke-width="1.6"/>'); s.text(cx, cy, t, size)
    def store(s, x, y, w, h, t):  # DFD data store: open-ended box
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{SOFT}" stroke="none"/>')
        s.add(f'<path d="M{x+w} {y} H{x} V{y+h} H{x+w}" fill="none" stroke="{LINE}" stroke-width="1.6"/>')
        s.add(f'<line x1="{x+44}" y1="{y}" x2="{x+44}" y2="{y+h}" stroke="{LINE}" stroke-width="1.2"/>')
        a, b = t.split(" ", 1); s.text(x + 22, y + h / 2, a, 16, "bold"); s.text(x + 44 + (w - 44) / 2, y + h / 2, b, 16)
    def line(s, x1, y1, x2, y2, label=None, start=False, end=True, dash=False, lpos=0.5, lsize=13):
        d = ' stroke-dasharray="7 5"' if dash else ""
        ms = ' marker-start="url(#a0)"' if start else ""; me = ' marker-end="url(#a1)"' if end else ""
        s.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="1.5"{d}{ms}{me}/>')
        if label: s.text(x1 + (x2 - x1) * lpos, y1 + (y2 - y1) * lpos, label, lsize, bg=True, color="#334155")
    def actor(s, cx, cy, t):
        s.add(f'<circle cx="{cx}" cy="{cy-46}" r="13" fill="#fff" stroke="{INK}" stroke-width="2"/>')
        s.add(f'<path d="M{cx} {cy-33} V{cy+2} M{cx-22} {cy-20} H{cx+22} M{cx} {cy+2} L{cx-18} {cy+30} M{cx} {cy+2} L{cx+18} {cy+30}" stroke="{INK}" stroke-width="2" fill="none"/>')
        s.text(cx, cy + 48, t, 15, "bold")
    def save(s, name):
        defs = (f'<defs><marker id="a1" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{LINE}"/></marker>'
                f'<marker id="a0" markerWidth="10" markerHeight="10" refX="1" refY="5" orient="auto"><path d="M10,0 L0,5 L10,10 z" fill="{LINE}"/></marker></defs>')
        open(os.path.join(OUT, name), "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}"><rect width="100%" height="100%" fill="#fff"/>{defs}{"".join(s.p)}</svg>')

# ---------- Use case diagram
u = SVG(1090, 840)
u.actor(90, 380, "Admin")
u.rect(220, 20, 560, 720, "", fill="#fbfcff", rx=10)
u.text(500, 46, "RIDO Vehicle Rental Management System", 16, "bold")
cases = ["Sign in / sign out", "View dashboard", "Manage vehicles", "Manage customers\nand rental history", "Create, cancel and\nreturn rentals",
         "Record payments,\nview invoices", "Record maintenance", "View reports,\nexport CSV", "Use AI tools", "View system status\n(Settings)"]
ys = [100 + i * 66 for i in range(len(cases))]
for y, c in zip(ys, cases):
    u.ellipse(500, y, 170, 28, c, 14); u.line(118, 380, 330, y, end=False)
ai = ["Rental Assistant", "Smart Search", "Recommendations", "Dynamic Pricing", "Business Insights"]
ay = ys[8]
for i, a in enumerate(ai):
    y = 470 + i * 58
    u.ellipse(930, y, 120, 24, a, 13); u.line(670, ay, 810, y, "«include»" if i == 2 else None, dash=True, lsize=12)
u.rect(850, 760, 190, 62, "Google Gemini API\n(external, optional)", fill=SOFT, size=13, dash=True)
for i in range(5):
    u.add(f'<line x1="1050" y1="{470+i*58}" x2="1068" y2="{470+i*58}" stroke="{LINE}" stroke-width="1.4" stroke-dasharray="5 4"/>')
u.add(f'<path d="M1068 470 V791 H1040" fill="none" stroke="{LINE}" stroke-width="1.4" stroke-dasharray="5 4" marker-end="url(#a1)"/>')
u.text(945, 742, "all five may call Gemini for language tasks", 12, color="#334155")
u.save("fig-usecase.svg")

# ---------- DFD level 0
d0 = SVG(1040, 300)
d0.rect(30, 110, 150, 70, "Admin", size=16, weight="bold")
d0.circle(520, 145, 92, "0\nRIDO\nSystem", 17)
d0.rect(850, 110, 170, 70, "Google Gemini API\n(optional)", fill=SOFT, size=14, dash=True)
d0.line(180, 125, 430, 125, "login details, vehicle, customer,\nrental, payment, maintenance data,\nAI requests", lsize=12)
d0.line(428, 168, 180, 168, "dashboard, lists, invoices,\nreports, CSV, AI results", lsize=12, lpos=0.5)
d0.add('')
d0.line(612, 125, 850, 125, "sentence or summary figures\n(only when a key is set)", dash=True, lsize=12)
d0.line(850, 168, 612, 168, "structured text / JSON", dash=True, lsize=12)
d0.save("fig-dfd0.svg")

# ---------- DFD level 1
d1 = SVG(1120, 900)
d1.rect(20, 405, 140, 64, "Admin", size=18, weight="bold")
procs = ["1.0\nAuthenticate", "2.0\nManage vehicles\n& customers", "3.0\nProcess rentals", "4.0\nPayments &\ninvoices", "5.0\nMaintenance", "6.0\nReports", "7.0\nAI services"]
flows = ["email, password /\naccess token", "vehicle and\ncustomer details", "customer, vehicle,\ndates / result", "amount, method /\ninvoice", "service details", "charts, tables, CSV", "sentence, preferences /\nresults"]
py = [70 + i * 125 for i in range(7)]
for y, p, f in zip(py, procs, flows):
    d1.circle(470, y, 56, p, 16); d1.line(160, 410 + procs.index(p) * 9, 414, y, f, start=True, lpos=0.56, lsize=14)
st = {"D1": 70, "D2": 175, "D3": 280, "D4": 385, "D5": 490, "D6": 595}
names = {"D1": "D1 Admins", "D2": "D2 Customers", "D3": "D3 Vehicles", "D4": "D4 Rentals", "D5": "D5 Payments", "D6": "D6 Maintenance"}
for k, y in st.items(): d1.store(760, y - 22, 200, 44, names[k])
links = [(0, "D1"), (1, "D2"), (1, "D3"), (2, "D3"), (2, "D4"), (2, "D6"), (3, "D4"), (3, "D5"), (4, "D6"), (4, "D3")]
for pi, s in links:
    d1.line(526, py[pi], 760, st[s], start=True)
# shared read path for reports and AI
d1.add(f'<path d="M985 175 H1000 V{py[6]-14}" fill="none" stroke="{LINE}" stroke-width="1.5"/>')
for k in ["D2", "D3", "D4", "D5", "D6"]: d1.add(f'<line x1="960" y1="{st[k]}" x2="1000" y2="{st[k]}" stroke="{LINE}" stroke-width="1.2"/>')
d1.add(f'<path d="M1000 {py[5]} H522" fill="none" stroke="{LINE}" stroke-width="1.5" marker-end="url(#a1)"/>')
d1.add(f'<path d="M1000 {py[6]-14} H522" fill="none" stroke="{LINE}" stroke-width="1.5" marker-end="url(#a1)"/>')
d1.text(760, py[5] - 16, "reads D2–D6", 15, color="#334155")
d1.text(760, py[6] - 32, "reads D2–D6 (through repositories)", 15, color="#334155")
d1.rect(690, 826, 260, 60, "Google Gemini API (optional)", fill=SOFT, size=16, dash=True)
d1.line(505, py[6] + 46, 690, 856, "language tasks only", start=True, dash=True, lsize=14)
d1.save("fig-dfd1.svg")

# ---------- Architecture (HTML)
ARCH = """<div style="font-family:Arial,Helvetica,sans-serif;color:#1f2937;width:800px;padding:14px;background:#fff">
<style>.tier{border:1.6px solid #475569;border-radius:10px;padding:14px 16px;margin:0}.t{font-weight:bold;font-size:17px;margin-bottom:10px}
.row{display:flex;gap:12px}.box{flex:1;border:1.4px solid #94a3b8;border-radius:8px;background:#eef2ff;padding:10px;font-size:14px;text-align:center;line-height:1.35}
.arrow{text-align:center;font-size:14px;color:#334155;margin:6px 0}.arrow b{font-size:22px;display:block;line-height:1}</style>
<div style="text-align:center"><div style="display:inline-block;border:1.6px solid #475569;border-radius:20px;padding:8px 26px;font-weight:bold;font-size:16px">Admin (web browser)</div></div>
<div class="arrow"><b>↓</b>uses the web interface</div>
<div class="tier" style="background:#f8fafc"><div class="t">Tier 1 · Presentation</div><div class="row">
<div class="box"><b>React + Vite web application</b><br>login, dashboard, vehicles, customers, rentals, payments, maintenance, reports, AI pages</div>
<div class="box" style="flex:0.55"><b>Python CLI</b><br>optional second client using the same API</div></div></div>
<div class="arrow"><b>↓ ↑</b>HTTPS requests with JSON data and a login token (JWT)</div>
<div style="display:flex;gap:14px;align-items:stretch"><div class="tier" style="flex:1;background:#f8fafc"><div class="t">Tier 2 · Business Logic (FastAPI backend)</div>
<div class="row"><div class="box">API routes<br>login check, input validation</div><div class="box">Services<br>booking, availability, returns, late fees, payments, reports</div>
<div class="box">AI services<br>assistant, search, recommendations, pricing, insights</div><div class="box">Repositories<br>the only code that runs SQL</div></div></div>
<div style="display:flex;flex-direction:column;justify-content:center;font-size:13px;color:#334155;text-align:center;width:150px">
<span style="border-top:1.6px dashed #475569;margin-bottom:6px"></span>language tasks only<br>(when a key is set)</div>
<div class="tier" style="width:150px;border-style:dashed;display:flex;align-items:center;justify-content:center;text-align:center;font-size:14px">Google Gemini API<br>(external, optional)</div></div>
<div class="arrow"><b>↓ ↑</b>SQL queries over an encrypted connection</div>
<div class="tier" style="background:#f8fafc"><div class="t">Tier 3 · Data</div><div class="row">
<div class="box"><b>Supabase PostgreSQL</b><br>tables: customers, vehicles, rentals, payments, maintenance, admins · keys, constraints, indexes, row level security</div></div></div>
<p style="font-size:13px;color:#475569;margin:12px 0 0;text-align:center">The browser never connects to the database directly and never receives database or AI keys.</p></div>"""
open(os.path.join(OUT, "fig-architecture.html"), "w").write(ARCH)

# ---------- Backend module layers (HTML)
def band(title, items, note=""):
    pills = "".join(f'<span style="display:inline-block;border:1.3px solid #94a3b8;background:#eef2ff;border-radius:6px;padding:5px 9px;margin:3px;font-size:13px">{i}</span>' for i in items)
    return f'<div style="border:1.6px solid #475569;border-radius:9px;padding:10px 12px;background:#f8fafc"><div style="font-weight:bold;font-size:15px;margin-bottom:6px">{title} <span style="font-weight:normal;color:#475569;font-size:13px">{note}</span></div>{pills}</div>'
AR = '<div style="text-align:center;font-size:20px;color:#475569;line-height:1.3">↓</div>'
LAY = ('<div style="font-family:Arial,Helvetica,sans-serif;color:#1f2937;width:720px;padding:12px;background:#fff">'
       + band("api/routes", ["auth", "vehicles", "customers", "rentals", "payments", "maintenance", "reports", "ai"], "· receive HTTP requests, check the token")
       + AR + band("schemas", ["models.py (Pydantic validators)"], "· validate every request body")
       + AR + '<div style="display:flex;gap:12px">' + '<div style="flex:1">' + band("services", ["availability_service", "rental_service", "billing_service", "report_service"], "· business rules") + '</div>'
       + '<div style="flex:1">' + band("ai", ["llm_client", "nlp_rules", "smart_search", "recommendation", "pricing", "business_insights", "rental_assistant"], "· AI features") + '</div></div>'
       + AR + band("repositories", ["vehicle", "customer", "rental", "payment", "maintenance", "report", "admin"], "· the only layer that runs SQL")
       + AR + '<div style="text-align:center"><span style="display:inline-block;border:1.6px solid #475569;border-radius:9px;padding:8px 30px;font-weight:bold;font-size:15px;background:#f8fafc">PostgreSQL (Supabase)</span></div>'
       + '<p style="font-size:13px;color:#475569;margin:10px 0 0">Shared by all layers: <b>core</b> (configuration, database connection and transactions, password hashing and tokens, error types, rate limiter).</p></div>')
open(os.path.join(OUT, "fig-layers.html"), "w").write(LAY)
print("written")

# ---------- Sequence diagram: creating a rental booking (hand laid out for readability)
xs = {"A": 60, "U": 225, "B": 455, "S": 670, "D": 910}
names = {"A": "Admin", "U": "React\nfrontend", "B": "FastAPI\nbackend", "S": "Rental service\n+ repositories", "D": "PostgreSQL"}
steps = [
    ("A", "U", "choose customer,\ndates, vehicle", False), ("U", "B", "GET /api/rentals/quote", False), ("B", "S", "quote + availability", False),
    ("S", "D", "check rentals / maintenance", False), ("B", "U", "days, rate, total, available", True), ("A", "U", "confirm booking", False),
    ("U", "B", "POST /api/rentals + token", False), ("B", "B", "verify token,\nvalidate input", False), ("B", "S", "create_rental()", False),
    ("S", "D", "BEGIN, lock vehicle row", False), ("S", "D", "re-check overlaps", False),
    ("ALT", "Vehicle is free", None, None),
    ("S", "D", "INSERT rental, COMMIT", False), ("B", "U", "201 Created + rental", True), ("U", "A", "\"Rental confirmed\"", True),
    ("ELSE", "Dates overlap", None, None),
    ("S", "D", "ROLLBACK", False), ("B", "U", "409 \"Vehicle already booked\"", True), ("U", "A", "error message", True),
]
sq = SVG(1015, 1180)
top, y = 30, 190
for k, x in xs.items():
    if k == "A":
        sq.actor(x, 70, "Admin")
    else:
        sq.rect(x - 85, top, 170, 64, names[k], size=17, weight="bold")
for k, x in xs.items():
    sq.add(f'<line x1="{x}" y1="{top + 70 if k != "A" else 128}" x2="{x}" y2="1150" stroke="#94a3b8" stroke-width="1.4" stroke-dasharray="4 4"/>')
n = 0
alt_top = None
for st in steps:
    if st[0] in ("ALT", "ELSE"):
        if st[0] == "ALT":
            alt_top = y - 14
        else:
            sq.add(f'<line x1="20" y1="{y - 14}" x2="995" y2="{y - 14}" stroke="{LINE}" stroke-width="1.2" stroke-dasharray="6 4"/>')
        sq.text(512, y + 6, f"[{st[1]}]", 16, "bold", color="#334155")
        y += 40
        continue
    f, t, label, ret = st
    n += 1
    if f == t:
        x = xs[f]
        sq.add(f'<path d="M{x} {y} H{x + 50} V{y + 30} H{x + 6}" fill="none" stroke="{LINE}" stroke-width="1.6" marker-end="url(#a1)"/>')
        sq.text(x + 60, y + 15, f"{n}. " + label.replace("\n", " "), 17, anchor="start")
        y += 66
        continue
    x1, x2 = xs[f], xs[t]
    two = "\n" in label
    sq.text((x1 + x2) / 2, y - (22 if two else 12), f"{n}. {label}", 17)
    sq.line(x1, y, x2 + (-6 if x2 > x1 else 6), y, dash=ret)
    y += 62 if two else 52
sq.add(f'<rect x="20" y="{alt_top}" width="975" height="{y - alt_top - 6}" fill="none" stroke="{LINE}" stroke-width="1.3"/>')
sq.add(f'<path d="M20 {alt_top} h56 v22 l-10 10 h-46 z" fill="#eef2ff" stroke="{LINE}" stroke-width="1.3"/>')
sq.text(44, alt_top + 15, "alt", 15, "bold")
sq.h = y + 20
sq.save("fig-sequence.svg")
print("sequence height", sq.h)
