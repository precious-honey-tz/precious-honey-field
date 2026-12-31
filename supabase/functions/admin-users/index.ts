// Admin-only user management for Precious Honey Field.
// Actions: create (email, name, temporary password, role, admin flag), reset (new temporary password), list.
// The caller must be signed in and be an admin in public.members. Uses the service role key, which never leaves the server.
import { createClient } from "npm:@supabase/supabase-js@2";

const ROLES = ["officer", "agent", "qa", "store", "manager", "mkt", "acct"];
const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const reply = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return reply(405, { error: "method" });

  const url = Deno.env.get("SUPABASE_URL")!;
  const service = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
  const admin = createClient(url, service, { auth: { persistSession: false, autoRefreshToken: false } });

  const token = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  const { data: who, error: whoErr } = await admin.auth.getUser(token);
  if (whoErr || !who?.user) return reply(401, { error: "Hujaingia." });
  const { data: me } = await admin.from("members").select("is_admin").eq("user_id", who.user.id).maybeSingle();
  if (!me?.is_admin) return reply(403, { error: "Ni admin tu anayeweza kufanya hivi." });

  let body: Record<string, unknown> = {};
  try { body = await req.json(); } catch { return reply(400, { error: "Ombi si sahihi." }); }
  const action = String(body.action || "");

  async function setRole(userId: string, role: string) {
    const { data: row } = await admin.from("store").select("data").eq("collection", "roles").eq("id", "main").maybeSingle();
    const data = (row?.data as { users?: Record<string, unknown> }) || {};
    const users = { ...(data.users || {}) } as Record<string, unknown>;
    if (role) users[userId] = { role }; else delete users[userId];
    const { error } = await admin.from("store").upsert({ collection: "roles", id: "main", data: { ...data, users } });
    if (error) throw error;
  }

  try {
    if (action === "list") {
      const { data: members, error } = await admin.from("members").select("user_id,email,name,is_admin,created_at").order("created_at");
      if (error) throw error;
      const { data: row } = await admin.from("store").select("data").eq("collection", "roles").eq("id", "main").maybeSingle();
      const users = ((row?.data as { users?: Record<string, { role?: string }> }) || {}).users || {};
      const out = [];
      for (const m of members || []) {
        const { data: u } = await admin.auth.admin.getUserById(m.user_id);
        out.push({ ...m, role: users[m.user_id]?.role || "", last_sign_in_at: u?.user?.last_sign_in_at || null,
          must_change: !!u?.user?.user_metadata?.must_change });
      }
      return reply(200, { users: out });
    }

    if (action === "create") {
      const email = String(body.email || "").trim().toLowerCase();
      const name = String(body.name || "").trim().slice(0, 120);
      const password = String(body.password || "");
      const role = String(body.role || "");
      const makeAdmin = body.admin === true;
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return reply(400, { error: "Barua pepe si sahihi." });
      if (!name) return reply(400, { error: "Andika jina." });
      if (password.length < 8) return reply(400, { error: "Nenosiri liwe na herufi 8 au zaidi." });
      if (!makeAdmin && !ROLES.includes(role)) return reply(400, { error: "Chagua nafasi." });
      const { data: created, error } = await admin.auth.admin.createUser({
        email, password, email_confirm: true, user_metadata: { name, must_change: true },
      });
      if (error) {
        if (/already|registered|exists/i.test(error.message)) return reply(409, { error: "Barua pepe hii tayari ina akaunti." });
        throw error;
      }
      const id = created.user.id;
      await admin.from("members").update({ name, is_admin: makeAdmin }).eq("user_id", id);
      if (role) await setRole(id, role);
      return reply(200, { ok: true, user_id: id });
    }

    if (action === "reset") {
      const id = String(body.user_id || "");
      const password = String(body.password || "");
      if (password.length < 8) return reply(400, { error: "Nenosiri liwe na herufi 8 au zaidi." });
      const { data: u, error: ge } = await admin.auth.admin.getUserById(id);
      if (ge || !u?.user) return reply(404, { error: "Mtumiaji hapatikani." });
      const { error } = await admin.auth.admin.updateUserById(id, {
        password, user_metadata: { ...(u.user.user_metadata || {}), must_change: true },
      });
      if (error) throw error;
      return reply(200, { ok: true });
    }

    if (action === "role") {
      const id = String(body.user_id || "");
      const role = String(body.role || "");
      if (role && !ROLES.includes(role)) return reply(400, { error: "Nafasi si sahihi." });
      if (typeof body.admin === "boolean") {
        if (id === who.user.id && body.admin === false) return reply(400, { error: "Huwezi kujiondolea admin mwenyewe." });
        await admin.from("members").update({ is_admin: body.admin }).eq("user_id", id);
      }
      await setRole(id, role);
      return reply(200, { ok: true });
    }

    return reply(400, { error: "Kitendo hakijulikani." });
  } catch (e) {
    return reply(500, { error: (e as Error).message || "Hitilafu" });
  }
});
