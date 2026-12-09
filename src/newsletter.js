// Shared helpers for the newsletter endpoints (Cloudflare Pages Functions).
// Bindings: DB (D1, see migrations/), TURNSTILE_SECRET (Pages secret).

export const json = (body, status = 200, extra = {}) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra },
  });

/** Normalized address, or null if it is not a plausible email address. */
export function normalizeEmail(raw) {
  if (typeof raw !== "string") return null;
  const e = raw.trim().toLowerCase();
  if (e.length < 6 || e.length > 254) return null;
  if (/[\s<>()[\]\\,;:"\u0000-\u001f\u007f]/.test(e.replace(/@[^@]*$/, "@x"))) return null;
  const m = /^([^@]{1,64})@([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+)$/.exec(e);
  if (!m) return null;
  if (!/\.[a-z]{2,}$/.test(m[2]) && !/\.xn--[a-z0-9-]+$/.test(m[2])) return null;
  return e;
}

export async function readCount(db) {
  const row = await db.prepare("SELECT n FROM stats WHERE k = 'subscribers'").first();
  return row ? Math.max(0, row.n) : 0;
}

/** Cloudflare Turnstile server-side check. Test secrets (1x000…, 2x000…) skip the hostname check. */
export async function verifyTurnstile(env, token, ip, host) {
  if (!env.TURNSTILE_SECRET) return { ok: false, why: "captcha not configured" };
  if (typeof token !== "string" || token.length < 10 || token.length > 2048) return { ok: false, why: "missing token" };
  const form = new FormData();
  form.append("secret", env.TURNSTILE_SECRET);
  form.append("response", token);
  if (ip) form.append("remoteip", ip);
  form.append("idempotency_key", crypto.randomUUID());
  let out;
  try {
    const r = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: form });
    out = await r.json();
  } catch {
    return { ok: false, why: "verification unavailable", retry: true };
  }
  if (!out.success) return { ok: false, why: (out["error-codes"] || []).join(",") || "failed" };
  const test = /^[12]x0+A+$/.test(env.TURNSTILE_SECRET);
  if (!test && out.hostname !== host) return { ok: false, why: "hostname mismatch" };
  if (!test && out.action && out.action !== "subscribe") return { ok: false, why: "action mismatch" };
  return { ok: true };
}

export const page = (title, body, status = 200) =>
  new Response(
    `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>${title} · PureQoin</title>
<style>:root{color-scheme:light dark}body{margin:0;min-height:100vh;display:grid;place-items:center;background:light-dark(#e9eaec,#141517);color:light-dark(#0d0d0e,#ececee);font:17px/1.6 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;padding:24px}
main{max-width:30rem}h1{font-size:30px;line-height:1.1;margin:0 0 12px;letter-spacing:-.02em}p{margin:0 0 16px}
button,a.b{display:inline-flex;align-items:center;min-height:48px;padding:0 22px;border-radius:8px;border:0;background:#ff4f00;color:#0d0d0e;font:600 16px inherit;cursor:pointer;text-decoration:none}
button:focus-visible,a:focus-visible{outline:3px solid #ff4f00;outline-offset:2px}a{color:inherit}</style></head><body><main>${body}</main></body></html>`,
    {
      status,
      headers: {
        "content-type": "text/html; charset=utf-8",
        "cache-control": "no-store",
        "x-content-type-options": "nosniff",
        "referrer-policy": "no-referrer",
        "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
      },
    },
  );
