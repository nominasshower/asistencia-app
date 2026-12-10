-- Reporte gerencial Modul Woods: guarda el último Excel "Info Presentaciones" subido desde woods_reporte.html
create table if not exists woods_reporte (
  id text primary key default 'actual',
  datos jsonb not null,
  archivo text,
  actualizado timestamptz default now()
);
alter table woods_reporte enable row level security;
drop policy if exists "rw publico woods_reporte" on woods_reporte;
create policy "rw publico woods_reporte" on woods_reporte for all using (true) with check (true);
