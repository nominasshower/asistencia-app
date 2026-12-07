-- woods_odoo_setup.sql — copia de las ordenes de venta de Modul Woods en Odoo (la llena woods_odoo_sync.py)
-- CÓMO CORRERLO: Supabase → SQL Editor → pegar → Run (una sola vez; es seguro repetirlo)

CREATE TABLE IF NOT EXISTS woods_odoo (
  orden             text PRIMARY KEY,   -- Q de Odoo
  cliente           text,
  empresa           text,
  estado            text,               -- draft | sent | sale | cancel
  entrega           text,               -- delivery_status de Odoo (pending | started | partial | full)
  facturacion       text,               -- invoiced | to invoice | no | upselling
  fecha_orden       date,
  fecha_compromiso  date,
  moneda            text,
  total             numeric,
  actualizado       timestamptz DEFAULT now()
);

ALTER TABLE woods_odoo ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "rw publico woods_odoo" ON woods_odoo;
CREATE POLICY "rw publico woods_odoo" ON woods_odoo FOR ALL USING (true) WITH CHECK (true);
