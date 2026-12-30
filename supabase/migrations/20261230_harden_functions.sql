-- Keep helper functions out of the public API.
create schema if not exists private;
grant usage on schema private to authenticated;
alter function public.my_level() set schema private;
alter function public.can_access(text, text, text) set schema private;
alter function public.log_store_change() set schema private;
alter function public.handle_new_user() set schema private;
revoke execute on function private.my_level() from public, anon;
revoke execute on function private.can_access(text, text, text) from public, anon;
grant execute on function private.my_level() to authenticated;
grant execute on function private.can_access(text, text, text) to authenticated;
revoke execute on function private.log_store_change() from public, anon, authenticated;
revoke execute on function private.handle_new_user() from public, anon, authenticated;
revoke execute on function public.set_my_name(text) from public, anon;
grant execute on function public.set_my_name(text) to authenticated;
revoke execute on function public.store_merge(text, text, jsonb) from public, anon;
grant execute on function public.store_merge(text, text, jsonb) to authenticated;

create or replace function private.can_access(p_collection text, p_id text, p_kind text) returns boolean
language sql stable security definer set search_path = public as $$
  select case
    when auth.uid() is null then false
    when p_collection = 'joins' and p_id = auth.uid()::text then true
    else coalesce((select case case when p_kind='read' then read_level else write_level end
                          when 'member' then 1 when 'admin' then 3 else 2 end
                   from col_rules where collection = p_collection), 3) <= private.my_level()
  end
$$;
