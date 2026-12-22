"""Copia el catálogo de melaminas (MP-11-*) y cantos (MP-16-*) de Odoo a Supabase (tabla proy_catalogo),
para que la pestaña Ingeniería de proyectos.html los ofrezca sin exponer la clave de Odoo.
Credenciales locales (no van al repo): odoo_pass.txt (usuario y clave en dos líneas) y supabase_key.txt.
Uso:  python sync_catalogo_woods.py            (sube)
      python sync_catalogo_woods.py --dry-run  (solo muestra lo que subiría)
"""
import json, re, sys, xmlrpc.client, datetime
import requests

ODOO = "https://swmvt24-swmvt.odoo.com"
DB = "swmvt24-swmvt-swmvt-12590405"
SUP = "https://xzwlbrirzfogbqhywtvj.supabase.co"
HERRAJE_TIPO = {"MP-18": "jaladera", "MP-19": "corredera", "MP-20": "bisagra"}
CATEG = "ALMACEN GENERAL / MATERIA PRIMA / MADERA"


def num(s):
    return float(s.replace(",", "."))


def parse_melamina(n):
    u = n.upper()
    out = {"espesor": None, "hoja_ancho": None, "hoja_alto": None}
    m = re.search(r"(\d+(?:\.\d+)?)\s*MM", u) or re.search(r"\b(\d+(?:\.\d+)?)\s*(?:2C|1C|2 CARAS|1 CARA)\b", u)
    if m:
        out["espesor"] = num(m.group(1))
    h = re.search(r"\(?\b(\d(?:\.\d+)?)\s*X\s*(\d(?:\.\d+)?)\b\)?", u)
    if h:
        a, b = num(h.group(1)), num(h.group(2))
        if a in (4, 5, 6) and b in (8, 9, 10):            # pies
            a, b = round(a * 0.3048, 3), round(b * 0.3048, 3)
        if 0.9 <= a <= 3.5 and 0.9 <= b <= 3.5:           # metros
            out["hoja_ancho"], out["hoja_alto"] = min(a, b), max(a, b)
    return out


def parse_canto(n):
    u = n.upper().replace(",", ".")
    out = {"ancho": None, "calibre": None}
    m = re.search(r"(\d*\.\d+|\d+)\s*(?:MM)?\s*X\s*(\d*\.\d+|\d+)", u)
    if m:
        a, b = num(m.group(1)), num(m.group(2))
        if a >= 40 and b <= 30 and m.group(1) == "45":     # "45 X 19" = 0.45 x 19
            a = 0.45
        if b >= 40 and a <= 30 and m.group(2) == "45" and a in (19, 22, 16):  # "19 X 45" = 19 x 0.45
            b = 0.45
        if a < 5:
            out["calibre"], out["ancho"] = a, b
        elif b < 5:
            out["calibre"], out["ancho"] = b, a
        else:
            out["ancho"] = a
    else:
        m = re.search(r"(\d+(?:\.\d+)?)\s*MM", u)
        if m:
            out["ancho"] = num(m.group(1))
    return out


def main():
    usr, pw = open("odoo_pass.txt", encoding="utf-8").read().split()[:2]
    uid = xmlrpc.client.ServerProxy(ODOO + "/xmlrpc/2/common").authenticate(DB, usr, pw, {})
    if not uid:
        sys.exit("Odoo rechazó el acceso (revisa odoo_pass.txt)")
    o = xmlrpc.client.ServerProxy(ODOO + "/xmlrpc/2/object", allow_none=True)
    prods = o.execute_kw(DB, uid, pw, "product.template", "search_read",
                         [[["categ_id.complete_name", "=", CATEG], ["default_code", "=like", "MP-1_-%"], ["active", "=", True]]],
                         {"fields": ["default_code", "name", "company_id", "uom_id"]})
    herr = o.execute_kw(DB, uid, pw, "product.template", "search_read",
                        [["|", "|", ["default_code", "=like", "MP-18-%"], ["default_code", "=like", "MP-19-%"], ["default_code", "=like", "MP-20-%"],
                          ["active", "=", True]]],
                        {"fields": ["default_code", "name", "company_id", "uom_id"]})
    prods = prods + herr
    ahora = datetime.datetime.now(datetime.timezone.utc).isoformat()
    filas = []
    for p in prods:
        c = (p["default_code"] or "").strip()
        nombre = re.sub(r"\s+", " ", p["name"] or "").strip()
        if c.startswith("MP-11-"):
            f = {"codigo": c, "nombre": nombre, "tipo": "melamina", **parse_melamina(nombre), "ancho": None, "calibre": None}
        elif c.startswith("MP-16-"):
            f = {"codigo": c, "nombre": nombre, "tipo": "canto", **parse_canto(nombre), "espesor": None, "hoja_ancho": None, "hoja_alto": None}
        elif c[:5] in HERRAJE_TIPO:
            f = {"codigo": c, "nombre": nombre, "tipo": HERRAJE_TIPO[c[:5]], "espesor": None, "hoja_ancho": None, "hoja_alto": None, "ancho": None, "calibre": None}
        else:
            continue
        f["empresa"] = p["company_id"][1] if p["company_id"] else None
        f["unidad"] = p["uom_id"][1] if p["uom_id"] else None
        f["actualizado"] = ahora
        filas.append(f)
    mel = sum(1 for f in filas if f["tipo"] == "melamina")
    can = sum(1 for f in filas if f["tipo"] == "canto")
    print(f"Odoo: {mel} melaminas, {can} cantos y {len(filas) - mel - can} herrajes")
    if "--dry-run" in sys.argv:
        for f in filas:
            print(f["codigo"], f["tipo"], f["espesor"], f["hoja_ancho"], f["hoja_alto"], f["ancho"], f["calibre"], "|", f["nombre"])
        return
    k = open("supabase_key.txt", encoding="utf-8").read().strip()
    H = {"apikey": k, "Authorization": f"Bearer {k}", "Content-Type": "application/json; charset=utf-8",
         "Prefer": "resolution=merge-duplicates,return=minimal"}
    # El tamaño de hoja solo se manda si el nombre de Odoo lo dice; así no se borra el que se eligió en la página.
    con = [f for f in filas if f["hoja_ancho"]]
    sin = [{k: v for k, v in f.items() if k not in ("hoja_ancho", "hoja_alto")} for f in filas if not f["hoja_ancho"]]
    for lote in (con, sin):
        if not lote:
            continue
        r = requests.post(f"{SUP}/rest/v1/proy_catalogo?on_conflict=codigo", headers=H,
                          data=json.dumps(lote, ensure_ascii=False).encode("utf-8"), timeout=60)
        if r.status_code not in (200, 201, 204):
            sys.exit(f"ERROR {r.status_code}: {r.text[:300]}")
    print("Subidos", len(filas), "productos a proy_catalogo")


if __name__ == "__main__":
    main()
