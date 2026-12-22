#!/usr/bin/env python3
"""woods_odoo_sync.py — copia las ordenes de venta de Modul Woods de Odoo a Supabase (tabla woods_odoo)
para el dashboard y la lista de woods_ordenes.html.

Trae: todas las ordenes de la empresa MODUL-WOODS desde 2025-01-01 + las Q que esten en woods_ordenes (MRP).
Credenciales: odoo_pass.txt (2 lineas: usuario y contrasena; esta en .gitignore) y supabase_key.txt (opcional).
Uso:  python woods_odoo_sync.py
"""
import os, sys, json, xmlrpc.client, urllib.request
from datetime import datetime, timezone

AQUI = os.path.dirname(os.path.abspath(__file__))
URL = "https://swmvt24-swmvt.odoo.com"
DB = "swmvt24-swmvt-swmvt-12590405"
COMPANY_WOODS = 4
DESDE = "2025-01-01"

_cred = [l.strip() for l in open(os.path.join(AQUI, "odoo_pass.txt"), encoding="utf8") if l.strip()]
USER, PWD = (_cred[0], _cred[1]) if "@" in _cred[0] else (_cred[1], _cred[0])

SB = "https://xzwlbrirzfogbqhywtvj.supabase.co/rest/v1/"
_kf = os.path.join(AQUI, "supabase_key.txt")
K = open(_kf).read().strip() if os.path.exists(_kf) else "sb_publishable_tCmUG5g7RZbqPPFD3G4U7w_jLrsu01G"
H = {"apikey": K, "Authorization": "Bearer " + K, "Content-Type": "application/json"}


def sb(method, path, body=None, extra=None):
    req = urllib.request.Request(SB + path, method=method, headers=dict(H, **(extra or {})),
                                 data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(req) as r:
        t = r.read()
        return json.loads(t) if t else None


def tiempos_entrega(x, cod):
    """Dias que tardan en llegar las compras ya recibidas (confirmacion -> primera llegada), por producto con 3+ compras
    y por familia (MP-11...). Es el tiempo en que llegaron 3 de cada 4. Las de 0 dias no cuentan: se capturaron al recibir."""
    lin = x("purchase.order.line", "search_read",
            [[("product_id", "in", list(cod)), ("company_id", "=", COMPANY_WOODS), ("qty_received", ">", 0),
              ("state", "in", ["purchase", "done"])]], {"fields": ["order_id", "product_id"]})
    ocs = {o["id"]: o for o in x("purchase.order", "read", [list({l["order_id"][0] for l in lin})],
                                 {"fields": ["date_approve", "date_order", "effective_date"]})}
    d, vistos = {}, set()
    for l in lin:
        o, c = ocs[l["order_id"][0]], cod[l["product_id"][0]]
        ini, fin = o["date_approve"] or o["date_order"], o["effective_date"]
        if not (ini and fin):
            continue
        n = (datetime.fromisoformat(fin[:10]) - datetime.fromisoformat(ini[:10])).days
        for k in (c, c[:5]):
            if n > 0 and (k, o["id"]) not in vistos:
                vistos.add((k, o["id"]))
                d.setdefault(k, []).append(n)
    return {k: sorted(v)[int((len(v) - 1) * .75 + .5)] for k, v in d.items() if len(v) >= 3}


def inventario(x):
    """Inventario de materia prima (MP-*) y compras por recibir -> woods_reporte id=inventario_mp
    (pestaña Lista de materiales de proyectos.html). Sin precios ni proveedores.
    Solo cuenta lo que no esta en 'Fabricacion': esa ubicacion acumula lo ya entregado a planta."""
    prods = x("product.product", "search_read",
              [[("default_code", "=like", "MP-%"), ("company_id", "in", [COMPANY_WOODS, False])]],
              {"fields": ["default_code", "name", "uom_id"]})
    if not prods:
        raise RuntimeError("Odoo no devolvio productos MP-*")
    # otros productos que Woods compra (cajas, taquetes, pegamento...): los de la empresa que se pueden comprar
    # y los que ya compro alguna vez. Van aparte en "comp" para el boton Agregar de Ingenieria.
    ya = {p["id"] for p in prods}
    comprados = {l["product_id"][0] for l in x("purchase.order.line", "search_read",
                 [[("company_id", "=", COMPANY_WOODS), ("state", "!=", "cancel"), ("product_id", "!=", False)]],
                 {"fields": ["product_id"]})}
    otros = [p for p in x("product.product", "search_read",
             [["&", "&", ("default_code", "!=", False), ("type", "!=", "service"), "|", ("id", "in", list(comprados)),
               "&", ("company_id", "=", COMPANY_WOODS), ("purchase_ok", "=", True)]],
             {"fields": ["default_code", "name", "uom_id"]}) if p["id"] not in ya and p["default_code"].strip()]
    cod_mp = {p["id"]: p["default_code"].strip() for p in prods}
    cod = {**cod_mp, **{p["id"]: p["default_code"].strip() for p in otros}}
    hay = {}
    for q in x("stock.quant", "search_read",
               [[("product_id", "in", list(cod)), ("company_id", "=", COMPANY_WOODS), ("location_id.usage", "=", "internal"),
                 ("location_id.complete_name", "not ilike", "Fabricaci")]],
               {"fields": ["product_id", "quantity", "reserved_quantity"]}):
        c = cod[q["product_id"][0]]
        hay[c] = hay.get(c, 0) + q["quantity"] - q["reserved_quantity"]
    oc = []
    for l in x("purchase.order.line", "search_read",
               [[("product_id", "in", list(cod)), ("company_id", "=", COMPANY_WOODS), ("state", "!=", "cancel")]],
               {"fields": ["order_id", "product_id", "product_qty", "product_uom_qty", "qty_received", "state", "date_planned"]}):
        pend = l["product_qty"] - l["qty_received"]
        if pend <= 0:
            continue
        factor = l["product_uom_qty"] / l["product_qty"] if l["product_qty"] else 1   # a la unidad del producto
        oc.append({"c": cod[l["product_id"][0]], "o": l["order_id"][1].split(" ")[0], "p": round(pend * factor, 2),
                   "f": (l["date_planned"] or "")[:10] or None, "e": "ok" if l["state"] in ("purchase", "done") else "cot"})
    ficha = lambda p: {"c": p["default_code"].strip(), "n": " ".join((p["name"] or "").split()),
                       "u": (p["uom_id"] or [0, ""])[1], "i": round(hay.get(p["default_code"].strip(), 0), 2)}
    datos = {"prod": [ficha(p) for p in prods], "comp": [ficha(p) for p in otros],
             "oc": oc, "te": tiempos_entrega(x, cod_mp)}
    sb("POST", "woods_reporte?on_conflict=id",
       {"id": "inventario_mp", "datos": datos, "archivo": "Odoo", "actualizado": datetime.now(timezone.utc).isoformat()},
       {"Prefer": "resolution=merge-duplicates,return=minimal"})
    print(f"inventario_mp: {len(prods)} productos MP, {len(otros)} de otras compras, {len(oc)} renglones de compra por recibir")


def main():
    uid = xmlrpc.client.ServerProxy(URL + "/xmlrpc/2/common").authenticate(DB, USER, PWD, {})
    o = xmlrpc.client.ServerProxy(URL + "/xmlrpc/2/object", allow_none=True)
    x = lambda m, f, a, k=None: o.execute_kw(DB, uid, PWD, m, f, a, k or {})

    campos = ["name", "state", "delivery_status", "invoice_status", "date_order", "commitment_date",
              "amount_total", "amount_untaxed", "currency_id", "partner_id", "company_id"]
    filas = {}
    ahora = datetime.now(timezone.utc).isoformat()

    def guarda(r):
        filas[r["name"]] = {
            "orden": r["name"],
            "cliente": (r["partner_id"] or [0, ""])[1],
            "empresa": (r["company_id"] or [0, ""])[1],
            "estado": r["state"],
            "entrega": r["delivery_status"] or None,
            "facturacion": r["invoice_status"],
            "fecha_orden": (r["date_order"] or "")[:10] or None,
            "fecha_compromiso": (r["commitment_date"] or "")[:10] or None,
            "moneda": (r["currency_id"] or [0, ""])[1],
            "total": r["amount_total"], "subtotal": r["amount_untaxed"],
            "actualizado": ahora,
        }

    for r in x("sale.order", "search_read",
               [[("company_id", "=", COMPANY_WOODS), ("date_order", ">=", DESDE)]], {"fields": campos}):
        guarda(r)

    mrp = sb("GET", "woods_ordenes?select=orden&limit=5000")
    qs = [m["orden"] for m in mrp if m["orden"].startswith("Q") and m["orden"] not in filas]
    for i in range(0, len(qs), 200):
        for r in x("sale.order", "search_read", [[("name", "in", qs[i:i + 200])]], {"fields": campos}):
            guarda(r)

    lista = list(filas.values())
    for i in range(0, len(lista), 300):
        sb("POST", "woods_odoo?on_conflict=orden", lista[i:i + 300],
           {"Prefer": "resolution=merge-duplicates,return=minimal"})
    print(f"woods_odoo: {len(lista)} ordenes sincronizadas")
    inventario(x)


if __name__ == "__main__":
    sys.exit(main())
