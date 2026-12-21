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
