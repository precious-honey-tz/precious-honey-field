-- Precious Honey Field: data store, permissions and audit log.
-- Nobody becomes admin automatically. The owner is made admin by one explicit statement after sign-up (see README).

create table public.members (
  user_id uuid primary key references auth.users(id) on delete cascade,
  email text not null,
  name text not null default '',
  is_admin boolean not null default false,
  created_at timestamptz not null default now()
);

-- Access level per collection, copied from the Claude app's rules.
-- member = any signed-in user; view/interact = has an app role (roles/main); admin = members.is_admin.
create table public.col_rules (
  collection text primary key,
  read_level text not null check (read_level in ('member','view','interact','admin')),
  write_level text not null check (write_level in ('member','view','interact','admin'))
);
insert into public.col_rules values
 ('config','member','admin'),('roles','member','admin'),
 ('sales','admin','admin'),('expenses','admin','admin'),('ledger','admin','admin'),('finclose','admin','admin'),
 ('joins','admin','admin'),('certs','view','admin'),('staff','admin','admin'),('payroll','admin','admin'),
 ('mreq','interact','interact'),('mrap','view','admin'),
 ('batches','view','interact'),('bk','view','interact'),('items','view','interact'),('packs','view','interact'),
 ('customers','view','interact'),('docs','view','interact'),('farmers','view','interact'),('collections','view','interact');

-- All app data: one row per document, same paths as the Claude app (collection/id).
create table public.store (
  collection text not null,
  id text not null,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  updated_by uuid default auth.uid(),
  primary key (collection, id)
);
create index store_collection_idx on public.store (collection);
alter table public.store replica identity full;

-- Every change is kept: who, when, before and after.
create table public.store_log (
  log_id bigint generated always as identity primary key,
  collection text not null,
  id text not null,
  op text not null,
  old_data jsonb,
  new_data jsonb,
  by_user uuid default auth.uid(),
  at timestamptz not null default now()
);
create index store_log_doc_idx on public.store_log (collection, id);

create or replace function public.log_store_change() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'DELETE' then
    insert into store_log(collection,id,op,old_data) values (old.collection,old.id,'delete',old.data);
    return old;
  end if;
  new.updated_at := now(); new.updated_by := auth.uid();
  insert into store_log(collection,id,op,old_data,new_data)
    values (new.collection,new.id,lower(tg_op),case when tg_op='UPDATE' then old.data end,new.data);
  return new;
end $$;
create trigger store_audit before insert or update or delete on public.store
  for each row execute function public.log_store_change();

-- 3 admin, 2 has an app role, 1 signed in only, 0 not signed in.
create or replace function public.my_level() returns int
language sql stable security definer set search_path = public as $$
  select case
    when auth.uid() is null then 0
    when exists (select 1 from members m where m.user_id = auth.uid() and m.is_admin) then 3
    when exists (select 1 from store s where s.collection='roles' and s.id='main'
                 and coalesce(s.data->'users'->(auth.uid()::text)->>'role','') <> '') then 2
    else 1 end
$$;

create or replace function public.can_access(p_collection text, p_id text, p_kind text) returns boolean
language sql stable security definer set search_path = public as $$
  select case
    when auth.uid() is null then false
    when p_collection = 'joins' and p_id = auth.uid()::text then true
    else coalesce((select case case when p_kind='read' then read_level else write_level end
                          when 'member' then 1 when 'admin' then 3 else 2 end
                   from col_rules where collection = p_collection), 3) <= public.my_level()
  end
$$;

alter table public.store enable row level security;
create policy store_read on public.store for select to authenticated using (public.can_access(collection,id,'read'));
create policy store_insert on public.store for insert to authenticated with check (public.can_access(collection,id,'write'));
create policy store_update on public.store for update to authenticated using (public.can_access(collection,id,'write')) with check (public.can_access(collection,id,'write'));
create policy store_delete on public.store for delete to authenticated using (public.can_access(collection,id,'write'));

alter table public.members enable row level security;
create policy members_read on public.members for select to authenticated using (true);
-- A member can change only their own name; is_admin is changed only by an admin.
create policy members_admin_update on public.members for update to authenticated
  using (public.my_level() = 3) with check (public.my_level() = 3);
create or replace function public.set_my_name(p_name text) returns void
language sql security definer set search_path = public as $$
  update members set name = left(trim(p_name), 120) where user_id = auth.uid();
$$;

alter table public.col_rules enable row level security;
create policy rules_read on public.col_rules for select to authenticated using (true);

alter table public.store_log enable row level security;
create policy log_admin_read on public.store_log for select to authenticated using (public.my_level() = 3);

-- New sign-up gets a member row with no admin rights.
create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into members(user_id,email,name)
  values (new.id, new.email, coalesce(new.raw_user_meta_data->>'name', split_part(new.email,'@',1)));
  return new;
end $$;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

-- Partial update used by doc().update(); runs with the caller's rights, so the policies above apply.
create or replace function public.store_merge(p_collection text, p_id text, p_patch jsonb) returns boolean
language plpgsql security invoker set search_path = public as $$
begin
  update store set data = data || p_patch where collection = p_collection and id = p_id;
  return found;
end $$;

alter publication supabase_realtime add table public.store;
