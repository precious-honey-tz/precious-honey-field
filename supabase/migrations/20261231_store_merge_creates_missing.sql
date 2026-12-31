-- doc().update() on a document that does not exist yet now creates it (same permission checks apply).
create or replace function public.store_merge(p_collection text, p_id text, p_patch jsonb) returns boolean
language plpgsql security invoker set search_path = public as $$
begin
  update store set data = data || p_patch where collection = p_collection and id = p_id;
  if not found then
    insert into store(collection, id, data) values (p_collection, p_id, p_patch)
    on conflict (collection, id) do update set data = store.data || excluded.data;
  end if;
  return true;
end $$;
revoke execute on function public.store_merge(text, text, jsonb) from public, anon;
grant execute on function public.store_merge(text, text, jsonb) to authenticated;
