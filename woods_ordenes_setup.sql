-- woods_ordenes_setup.sql — Órdenes abiertas de Modul Woods + despiece por orden + avance (woods_ordenes.html)
-- CÓMO CORRERLO: Supabase Dashboard → SQL Editor → pegar → Run (una sola vez; se puede repetir sin problema)

CREATE TABLE IF NOT EXISTS woods_ordenes (
  orden             text PRIMARY KEY,      -- Q de Odoo (o 'SIN Q - cliente' si no tiene)
  cliente           text,
  po_cliente        text,
  fecha_compromiso  date,
  qty_total         int,                   -- suma de QTY de los renglones del MRP
  lineas            jsonb,                 -- renglones del MRP: modelo, medida, qty, color, acabado, articulo
  despiece_archivo  text,                  -- nombre del Excel de despiece subido
  despiece_por      text,
  despiece_at       timestamptz,
  created_at        timestamptz DEFAULT now(),
  updated_at        timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS woods_orden_modelos (
  id        bigserial PRIMARY KEY,
  orden     text NOT NULL REFERENCES woods_ordenes(orden) ON DELETE CASCADE,
  modelo    text NOT NULL,
  cantidad  int NOT NULL DEFAULT 0,        -- muebles de este modelo en la orden
  piezas    jsonb NOT NULL DEFAULT '[]',   -- despiece de 1 mueble: partida, componente, material, espesor, ancho, alto, cant
  UNIQUE (orden, modelo)
);

CREATE TABLE IF NOT EXISTS woods_orden_avance (
  orden       text NOT NULL REFERENCES woods_ordenes(orden) ON DELETE CASCADE,
  modelo      text NOT NULL,
  etapa       text NOT NULL,               -- corte | armado | fondo | laca | ensamble
  hechas      int NOT NULL DEFAULT 0,      -- muebles que ya pasaron esta etapa
  persona     text,
  updated_at  timestamptz DEFAULT now(),
  PRIMARY KEY (orden, modelo, etapa)
);

ALTER TABLE woods_ordenes       ENABLE ROW LEVEL SECURITY;
ALTER TABLE woods_orden_modelos ENABLE ROW LEVEL SECURITY;
ALTER TABLE woods_orden_avance  ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "rw publico woods_ordenes" ON woods_ordenes;
DROP POLICY IF EXISTS "rw publico woods_orden_modelos" ON woods_orden_modelos;
DROP POLICY IF EXISTS "rw publico woods_orden_avance" ON woods_orden_avance;
CREATE POLICY "rw publico woods_ordenes"       ON woods_ordenes       FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "rw publico woods_orden_modelos" ON woods_orden_modelos FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "rw publico woods_orden_avance"  ON woods_orden_avance  FOR ALL USING (true) WITH CHECK (true);
