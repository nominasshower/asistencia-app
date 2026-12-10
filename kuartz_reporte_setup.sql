-- Reporte gerencial Küartz: guarda el último Excel "Info Presentaciones" subido desde kuartz_reporte.html
create table if not exists kuartz_reporte (
  id text primary key default 'actual',
  datos jsonb not null,
  archivo text,
  actualizado timestamptz default now()
);
alter table kuartz_reporte enable row level security;
drop policy if exists "rw publico kuartz_reporte" on kuartz_reporte;
create policy "rw publico kuartz_reporte" on kuartz_reporte for all using (true) with check (true);
