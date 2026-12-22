
-- Orden de venta de Odoo (Q) de cada proyecto
alter table proy_proyectos add column if not exists orden_odoo text;
