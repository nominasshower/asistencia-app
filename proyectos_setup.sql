-- Seguimiento de proyectos (Modul Woods): desglose -> corte, armado, pintura, ensamble, empaque, embarque, instalacion
create table if not exists proy_proyectos (
  id uuid primary key default gen_random_uuid(),
  codigo text unique not null,
  nombre text not null,
  cliente text,
  tipo text default 'Cocina',
  estatus text default 'activo',
  entrega date,
  etapas jsonb not null default '["corte","armado","ensamble","empaque","embarque","instalado"]',
  notas text,
  archivo text,
  creado timestamptz default now(),
  actualizado timestamptz default now()
);
create table if not exists proy_muebles (
  id uuid primary key default gen_random_uuid(),
  proyecto_id uuid not null references proy_proyectos(id) on delete cascade,
  item int, tipo text, nombre text not null, cantidad int default 1,
  material text, desglose text, pendiente boolean default false,
  ancho numeric, alto numeric, prof numeric, lista_corte boolean, mat jsonb
);
create table if not exists proy_unidades (
  id uuid primary key default gen_random_uuid(),
  proyecto_id uuid not null references proy_proyectos(id) on delete cascade,
  mueble_id uuid references proy_muebles(id) on delete cascade,
  codigo text unique not null,
  num int,
  etapa text,            -- ultima etapa terminada (null = ninguna)
  fechas jsonb default '{}'::jsonb
);
create table if not exists proy_piezas (
  id uuid primary key default gen_random_uuid(),
  proyecto_id uuid not null references proy_proyectos(id) on delete cascade,
  mueble_id uuid references proy_muebles(id) on delete set null,
  bloque text, componente text, material text, espesor numeric,
  ancho numeric, alto numeric, cant numeric, qty_mueble numeric, total numeric
);
create table if not exists proy_materiales (
  id uuid primary key default gen_random_uuid(),
  proyecto_id uuid not null references proy_proyectos(id) on delete cascade,
  seccion text, descripcion text, unidad text, cantidad numeric
);
create table if not exists proy_eventos (
  id uuid primary key default gen_random_uuid(),
  proyecto_id uuid not null references proy_proyectos(id) on delete cascade,
  unidad_id uuid, codigo text, etapa text, accion text default 'avance', usuario text,
  fecha timestamptz default now()
);
create index if not exists proy_muebles_p on proy_muebles(proyecto_id);
create index if not exists proy_unidades_p on proy_unidades(proyecto_id);
create index if not exists proy_piezas_p on proy_piezas(proyecto_id);
create index if not exists proy_materiales_p on proy_materiales(proyecto_id);
create index if not exists proy_eventos_p on proy_eventos(proyecto_id, fecha desc);
do $$ declare t text; begin
  foreach t in array array['proy_proyectos','proy_muebles','proy_unidades','proy_piezas','proy_materiales','proy_eventos'] loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists "rw publico %s" on %I', t, t);
    execute format('create policy "rw publico %s" on %I for all using (true) with check (true)', t, t);
  end loop; end $$;

-- Piezas fisicas (una por pieza de corte de cada mueble) para etiquetas y trazabilidad
create table if not exists proy_pzfis (
  id uuid primary key default gen_random_uuid(),
  proyecto_id uuid not null references proy_proyectos(id) on delete cascade,
  unidad_id uuid not null references proy_unidades(id) on delete cascade,
  pieza_id uuid,
  codigo text unique not null,
  num int, de int,
  componente text, material text, espesor numeric, ancho numeric, alto numeric,
  cortada timestamptz, usuario text
);
create index if not exists proy_pzfis_p on proy_pzfis(proyecto_id);
create index if not exists proy_pzfis_u on proy_pzfis(unidad_id);
alter table proy_pzfis enable row level security;
drop policy if exists "rw publico proy_pzfis" on proy_pzfis;
create policy "rw publico proy_pzfis" on proy_pzfis for all using (true) with check (true);

-- Nombres faciles, dibujos de referencia y catalogo de nombres por codigo
alter table proy_muebles add column if not exists descripcion text;
create table if not exists proy_nombres (
  codigo text primary key,
  nombre text not null,
  actualizado timestamptz default now()
);
create table if not exists proy_imagenes (
  id uuid primary key default gen_random_uuid(),
  proyecto_id uuid not null references proy_proyectos(id) on delete cascade,
  mueble_id uuid references proy_muebles(id) on delete set null,
  nombre text, hoja text, hash text, ancho int, alto int,
  data text
);
create index if not exists proy_imagenes_p on proy_imagenes(proyecto_id);
do $$ declare t text; begin
  foreach t in array array['proy_nombres','proy_imagenes'] loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists "rw publico %s" on %I', t, t);
    execute format('create policy "rw publico %s" on %I for all using (true) with check (true)', t, t);
  end loop; end $$;
insert into proy_nombres (codigo, nombre) values
  ('UB37.49618', 'Pantry 37.4x96x18'),
  ('WALL3124', 'Wall refrigerador 31x24'),
  ('WALL2736', 'Wall 27x36'),
  ('WALL1836', 'Wall 18x36'),
  ('WALL2136', 'Wall 21x36'),
  ('WALL2636', 'Wall para microondas 26x36'),
  ('WALL2036', 'Wall 20x36'),
  ('EP2496', 'End Panel Pantry 24x96'),
  ('BWF3X34.5', 'Base Filler 3x34.5'),
  ('BWF3X36', 'Wall Filler 3x36'),
  ('EP2434.5', 'End Panel base 24x34.5'),
  ('WEP1236', 'Wall End Panel 12x36'),
  ('P34.596', 'Panel de pared / tapa 34.5x96'),
  ('SB33', 'Sink Base 33x34.5x22.5'),
  ('BL09', 'Base Large (HB09) 9x34.5x22.5'),
  ('BL27', 'Base Large (BMC27) 27x34.5x22.5'),
  ('DB21-3', 'Drawer Base 3 cajones 21x34.5'),
  ('DB22-3', 'Drawer Base 3 cajones 22x34.5'),
  ('SB27', 'Vanity Sink Base baño master 27x32.5x19'),
  ('DB15-4', 'Vanity Drawer Base 4 cajones baño master 15x34.5'),
  ('BL08', 'Base Large (HB08) 8x34.5x22.5')
on conflict (codigo) do nothing;

-- Catálogo de melaminas y cantos (copiado de Odoo con sync_catalogo_woods.py) y canto por pieza
create table if not exists proy_catalogo (
  codigo text primary key,
  nombre text not null,
  tipo text not null,
  espesor numeric, hoja_ancho numeric, hoja_alto numeric,
  ancho numeric, calibre numeric,
  empresa text, unidad text,
  actualizado timestamptz default now()
);
alter table proy_catalogo enable row level security;
drop policy if exists "rw publico proy_catalogo" on proy_catalogo;
create policy "rw publico proy_catalogo" on proy_catalogo for all using (true) with check (true);
alter table proy_piezas add column if not exists material_codigo text;
alter table proy_piezas add column if not exists canto_codigo text;
alter table proy_piezas add column if not exists canto_lados text;
alter table proy_piezas add column if not exists veta text;

-- Fecha de inicio del proyecto (pestaña Lista de materiales)
alter table proy_proyectos add column if not exists inicio date;
