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


if __name__ == "__main__":
    sys.exit(main())
