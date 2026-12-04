-- woods_ordenes_areas.sql — agrega el ÁREA (cocina | closet | bano | puerta) al despiece y al avance
-- CÓMO CORRERLO: Supabase → SQL Editor → pegar → Run (una sola vez; es seguro repetirlo)

ALTER TABLE woods_orden_modelos ADD COLUMN IF NOT EXISTS area text NOT NULL DEFAULT 'cocina';
ALTER TABLE woods_orden_avance  ADD COLUMN IF NOT EXISTS area text NOT NULL DEFAULT 'cocina';

ALTER TABLE woods_orden_modelos DROP CONSTRAINT IF EXISTS woods_orden_modelos_orden_modelo_key;
ALTER TABLE woods_orden_modelos DROP CONSTRAINT IF EXISTS woods_orden_modelos_orden_area_modelo_key;
ALTER TABLE woods_orden_modelos ADD CONSTRAINT woods_orden_modelos_orden_area_modelo_key UNIQUE (orden, area, modelo);

ALTER TABLE woods_orden_avance DROP CONSTRAINT IF EXISTS woods_orden_avance_pkey;
ALTER TABLE woods_orden_avance ADD PRIMARY KEY (orden, area, modelo, etapa);
