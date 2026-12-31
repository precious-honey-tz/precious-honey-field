-- Farmer ID cards: secret numbers readable only by admins and the accountant; staff verify through verify_card().
-- (Applied to project precious-honey-field on 2026-12-31; see the app for how it is used.)
create table public.farmer_cards (farmer_id text primary key, card_no text not null unique, version int not null default 1,
  issued_at timestamptz not null default now(), issued_by uuid default auth.uid(), printed_at timestamptz);
create table public.card_scans (scan_id bigint generated always as identity primary key, farmer_id text, version int, ok boolean not null,
  method text not null, by_user uuid default auth.uid(), at timestamptz not null default now());
create index card_scans_farmer_idx on public.card_scans (farmer_id, at desc);
-- functions: private.is_card_admin(), public.issue_card(text), public.verify_card(text,text),
-- public.card_status(), public.mark_cards_printed(text[]); policies cards_read, scans_read;
-- col_rules row ('fphotos','view','interact'). Full text as applied is kept in the Supabase migration history.
