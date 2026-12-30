# Precious Honey Field

Field operations, traceability and finance app for PRECIOUS HONEY SERVICES COMPANY LIMITED, Njombe.

- **Hosting:** Vercel (static site, no build step), domain `app.precioushoney.co.tz`
- **Data and sign-in:** Supabase project `precious-honey-field` (eu-central-1)
- **Sign-in:** email and password. A new account has no access until an admin gives it a role in the app (Mipangilio > Watumiaji).

## Files

| File | What it is |
|---|---|
| `index.html` | The app (same code as the Claude version) |
| `shim.js` | Connects the app to Supabase: sign-in screen, data, live updates, downloads |
| `config.js` | Supabase URL and publishable key (public by design; row-level security protects the data) |
| `supabase/migrations/` | Database tables, permissions and audit log |
| `vercel.json` | Hosting headers |
| `build.py` | Rebuilds `index.html` from the Claude app source |
| `test/` | Browser tests with a fake Supabase |

## Data model

All app data is in one table, `public.store` (`collection`, `id`, `data` jsonb), the same paths the app used before (for example `farmers/f1`, `ledger/l123`).
Every insert, update and delete is copied to `public.store_log` with the user and time.
Who can read or write each collection is in `public.col_rules`.

## Admins

`info@precioushoney.co.tz` becomes admin when it signs up (table `private.admin_invites`).
To make another person admin later, in the Supabase SQL editor:

```sql
update public.members set is_admin = true where email = 'their@email';
```

## Supabase settings to check

Authentication > URL Configuration: Site URL `https://app.precioushoney.co.tz`, and add it to Redirect URLs.
The built-in email sender is limited to a few emails per hour; add your own SMTP (Authentication > Emails) before inviting many staff.
