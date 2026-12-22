
-- Ingenieria guardada por proyecto (para reabrirla y cambiarla)
create table if not exists proy_ingenieria (
  proyecto_id uuid primary key references proy_proyectos(id) on delete cascade,
  archivo text,
  datos jsonb not null,
  actualizado timestamptz default now()
);
alter table proy_ingenieria enable row level security;
drop policy if exists "rw publico proy_ingenieria" on proy_ingenieria;
create policy "rw publico proy_ingenieria" on proy_ingenieria for all using (true) with check (true);
