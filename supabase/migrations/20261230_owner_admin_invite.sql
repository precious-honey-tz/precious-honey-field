-- Emails the owner chose to be admin on sign-up. Sign-up needs email confirmation, so only the inbox owner gets in.
create table private.admin_invites (email text primary key);
insert into private.admin_invites values ('info@precioushoney.co.tz');

create or replace function private.handle_new_user() returns trigger
language plpgsql security definer set search_path = public, private as $$
begin
  insert into public.members(user_id,email,name,is_admin)
  values (new.id, new.email, coalesce(new.raw_user_meta_data->>'name', split_part(new.email,'@',1)),
          exists (select 1 from private.admin_invites a where lower(a.email) = lower(new.email)));
  return new;
end $$;
