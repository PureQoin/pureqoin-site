# pureqoin.com

Static landing page for [PureQoin](https://github.com/PureQoin/pureqoin): what it is,
what it stands for, how it works, and how to run a local test network.
One self-contained `public/index.html` (no build step, no JavaScript dependencies,
fonts from Google Fonts) plus security headers in `public/_headers`, served by a
small Cloudflare Worker (`src/worker.js`) that also runs the newsletter signup.

> Test networks only. PQN test coins have no value; no mainnet, no token sale.

## Preview locally

Static page only:

```sh
python3 -m http.server -d public 8080   # open http://127.0.0.1:8080
```

With the Worker and newsletter (local D1, Turnstile test keys):

```sh
printf 'TURNSTILE_SECRET=1x0000000000000000000000000000000AA\n' > .dev.vars
npx wrangler d1 migrations apply pureqoin-newsletter --local
npx wrangler dev                          # open http://localhost:8787
```

## Deploy

The site is a Cloudflare Worker with static assets (not Pages), configured in
`wrangler.jsonc` with the custom domain `pureqoin.com`.

```sh
npx wrangler login
npx wrangler d1 migrations apply pureqoin-newsletter --remote   # only when migrations/ changed
npx wrangler deploy
```

## Newsletter

- `POST /api/subscribe`: email + Turnstile token. Stored in the D1 database
  `pureqoin-newsletter`; a `stats` row keeps the count.
- `GET /api/subscribers`: public count, cached 30 s. The page shows the number
  only from 25 real subscribers; below that it shows a "be one of the first" line.
- `/unsubscribe?t=…`: confirm page, then deletes the address.
- Secret `TURNSTILE_SECRET` is set with `npx wrangler secret put TURNSTILE_SECRET`
  and never committed. Subscriber addresses live only in D1: never export them
  into this repository.

## Keeping it honest

Figures on the page come from the reference implementation's `RESULTS.md` and
`docs/WHITEPAPER.md`. When the full benchmark finishes, update the "What has been
shown so far" section from `RESULTS.md`, not from memory.

License: Apache-2.0.

## Brand

Logo, mark, favicon, colours and type: [`public/brand/BRAND.md`](public/brand/BRAND.md)
(served at https://pureqoin.com/brand/). Rebuild with `tools/make_brand.py`.
