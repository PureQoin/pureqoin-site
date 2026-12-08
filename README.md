# pureqoin.com

Static landing page for [PureQoin](https://github.com/PureQoin/pureqoin): what it is,
what it stands for, how it works, and how to run a local test network.
One self-contained `public/index.html` (no build step, no JavaScript dependencies,
fonts from Google Fonts) plus Cloudflare Pages security headers in `public/_headers`.

> Test networks only. PQN test coins have no value; no mainnet, no token sale.

## Preview locally

```sh
python3 -m http.server -d public 8080   # open http://127.0.0.1:8080
```

## Deploy to Cloudflare Pages

Option A, Git integration (recommended): Cloudflare dashboard → Workers & Pages →
Create → Pages → Connect to Git → `PureQoin/pureqoin-site`. Framework preset *None*,
build command empty, build output directory `public`. Then Custom domains →
add `pureqoin.com` (and `www.pureqoin.com`); DNS records are created automatically
because the zone is on Cloudflare.

Option B, direct upload:

```sh
npx wrangler login
npx wrangler pages project create pureqoin --production-branch main
npx wrangler pages deploy public --project-name pureqoin
```
then attach the custom domain in the dashboard (Pages project → Custom domains).

## Keeping it honest

Figures on the page come from the reference implementation's `RESULTS.md` and
`docs/WHITEPAPER.md`. When the full benchmark finishes, update the "What has been
shown so far" section from `RESULTS.md`, not from memory.

License: Apache-2.0.

## Brand

Logo, mark, favicon, colours and type: [`public/brand/BRAND.md`](public/brand/BRAND.md)
(served at https://pureqoin.com/brand/). Rebuild with `tools/make_brand.py`.
