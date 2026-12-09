-- supabase/migrations/20261209100000_inicial.sql — Folha de cantos
-- Idempotente. Sem login: o navegador não acessa tabelas. Só o backend (chave de servidor) lê e escreve.
-- Toda tabela: RLS ligada, sem política para anon/authenticated, e grant explícito só para service_role.

create table if not exists public.folhas (
  id uuid primary key default gen_random_uuid(),
  igreja text check (char_length(igreja) <= 120),
  data date,
  tema text check (char_length(tema) <= 120),
  musicas jsonb not null default '[]'::jsonb,
  arquivo_docx text not null,
  arquivo_pptx text,
  criada_em timestamptz not null default now()
);

create table if not exists public.treino_partes (
  id bigint generated always as identity primary key,
  letra text not null check (char_length(letra) between 1 and 8000),
  parte text not null check (parte in (
    'entrada', 'perdao', 'gloria', 'aclamacao', 'ofertorio',
    'santo', 'cordeiro', 'comunhao', 'pos_comunhao', 'final'
  )),
  criada_em timestamptz not null default now()
);

alter table public.folhas enable row level security;
alter table public.treino_partes enable row level security;

revoke all on public.folhas, public.treino_partes from anon, authenticated;
grant select, insert, update on public.folhas to service_role;
grant select, insert on public.treino_partes to service_role;

-- Bucket privado para os .docx e .pptx gerados (acesso só pelo backend).
insert into storage.buckets (id, name, public)
values ('folhas', 'folhas', false)
on conflict (id) do nothing;
