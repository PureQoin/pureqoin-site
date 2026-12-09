// pureqoin.com: static site (public/, served as Workers static assets) plus a
// small newsletter API. The Worker runs only for /api/* and /unsubscribe
// (assets.run_worker_first in wrangler.jsonc); everything else is static.
//
//   POST /api/subscribe     {email, token, website}  sign up (Turnstile-checked)
//   GET  /api/subscribers   {count}                  public counter, cached 30 s
//   GET  /unsubscribe?t=…   confirm page (GET never deletes: mail scanners follow links)
//   POST /unsubscribe?t=…   delete the address (also RFC 8058 one-click)
//
// Bindings: DB (D1, schema in migrations/), ASSETS, secret TURNSTILE_SECRET.
import { json, normalizeEmail, readCount, verifyTurnstile, page } from "./newsletter.js";

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const m = request.method;
    if (url.pathname === "/api/subscribe") return m === "POST" ? subscribe(request, env, url) : json({ ok: false, error: "Use POST." }, 405, { allow: "POST" });
    if (url.pathname === "/api/subscribers") return m === "GET" || m === "HEAD" ? counter(request, env, ctx) : json({ ok: false, error: "Use GET." }, 405, { allow: "GET" });
    if (url.pathname === "/unsubscribe") {
      if (m === "GET" || m === "HEAD") return unsubscribeConfirm(url);
      if (m === "POST") return unsubscribe(url, env);
      return json({ ok: false, error: "Use GET or POST." }, 405, { allow: "GET, POST" });
    }
    if (url.pathname.startsWith("/api/")) return json({ ok: false, error: "Not found." }, 404);
    return env.ASSETS.fetch(request);
  },
};

// The reply is the same for a new and an already-listed address, so the form
// cannot be used to find out who is subscribed.
async function subscribe(request, env, url) {
  const origin = request.headers.get("origin");
  if (origin) {
    let host = null;
    try { host = new URL(origin).host; } catch {}
    if (host !== url.host) return json({ ok: false, error: "Cross-site request refused." }, 403);
  }
  if (!(request.headers.get("content-type") || "").startsWith("application/json")) return json({ ok: false, error: "Send JSON." }, 415);
  const raw = await request.text();
  if (raw.length > 4096) return json({ ok: false, error: "Request too large." }, 413);
  let body;
  try { body = JSON.parse(raw); } catch { return json({ ok: false, error: "Send JSON." }, 400); }
  if (!body || typeof body !== "object") return json({ ok: false, error: "Send JSON." }, 400);

  // Honeypot filled in: answer like a success, store nothing.
  if (body.website) return json({ ok: true, count: await readCount(env.DB) });

  const email = normalizeEmail(body.email);
  if (!email) return json({ ok: false, field: "email", error: "Enter a valid email address, like name@example.com." }, 400);

  const v = await verifyTurnstile(env, body.token, request.headers.get("cf-connecting-ip"), url.hostname);
  if (!v.ok) {
    console.log(JSON.stringify({ event: "turnstile_rejected", why: v.why }));
    return json({ ok: false, field: "captcha", error: v.retry ? "The spam check is not answering. Please try again in a minute." : "The spam check failed. Please try again." }, v.retry ? 503 : 403);
  }

  const token = [...crypto.getRandomValues(new Uint8Array(24))].map((b) => b.toString(16).padStart(2, "0")).join("");
  const r = await env.DB.prepare("INSERT OR IGNORE INTO subscribers (email, created_at, unsub) VALUES (?1, ?2, ?3)")
    .bind(email, new Date().toISOString(), token).run();
  if (r.meta.changes === 1) await env.DB.prepare("UPDATE stats SET n = n + 1 WHERE k = 'subscribers'").run();
  return json({ ok: true, count: await readCount(env.DB) });
}

async function counter(request, env, ctx) {
  const cache = caches.default;
  const key = new Request(new URL("/api/subscribers", request.url).toString());
  const hit = await cache.match(key);
  if (hit) return hit;
  const res = json({ count: await readCount(env.DB) }, 200, { "cache-control": "public, max-age=30" });
  ctx.waitUntil(cache.put(key, res.clone()));
  return res;
}

const unsubToken = (url) => {
  const t = url.searchParams.get("t") || "";
  return /^[0-9a-f]{48}$/.test(t) ? t : null;
};
const badLink = () =>
  page("Link not valid", '<h1>This link is not valid</h1><p>The unsubscribe link may be incomplete. Copy the whole link from the email, or reply to the email and ask to be removed.</p><p><a href="/">pureqoin.com</a></p>', 400);

function unsubscribeConfirm(url) {
  const t = unsubToken(url);
  if (!t) return badLink();
  return page("Unsubscribe", `<h1>Unsubscribe from PureQoin updates?</h1><p>You will get no more emails from this list.</p><form method="post" action="/unsubscribe?t=${t}"><button type="submit">Unsubscribe</button></form>`);
}

async function unsubscribe(url, env) {
  const t = unsubToken(url);
  if (!t) return badLink();
  const r = await env.DB.prepare("DELETE FROM subscribers WHERE unsub = ?1").bind(t).run();
  if (r.meta.changes === 1) await env.DB.prepare("UPDATE stats SET n = MAX(n - 1, 0) WHERE k = 'subscribers'").run();
  return page("Unsubscribed", '<h1>You are unsubscribed</h1><p>Your address has been deleted from the list. Changed your mind? You can sign up again any time.</p><p><a class="b" href="/#updates">Back to pureqoin.com</a></p>');
}
