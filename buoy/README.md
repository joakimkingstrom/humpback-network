# Humpback buoy

The service behind [page 12 of the specification](../spec/12-buoys.md): servers with no
address of their own reach each other through it. Each connects out with a WebSocket,
signed with its network key, and the buoy passes sealed messages between them. It can't
read them, keeps no logs, and keeps nothing about who sends to whom: only each key's
counts for today, nonces for ten minutes, and when servers that want introducing were
first and last connected. It introduces those servers to each other, three at a time.

It is one Cloudflare Worker and one Durable Object, which holds every connection. With
the hibernation API, a buoy nobody is talking through costs nothing.

## What it costs

Checked against Cloudflare's pricing pages on 13 December 2026. There is no charge for
traffic. Cloudflare bills incoming WebSocket messages at one request for every twenty, and
outgoing ones not at all; a request between two servers is two incoming messages, there
and back.

- **On the free plan**, Durable Objects allow 100,000 requests a day (2 million incoming
  messages) and 13,000 GB-s of duration a day: one object busy all day uses about 11,000.
  That's room for about **300 servers**, at the 3,000 requests a day each that the
  proposal estimates. Past a day's limit the buoy stops until midnight UTC, and nothing
  is billed.
- **On the Workers Paid plan** ($5 a month): 1 million Durable Object requests a month,
  then $0.15 a million; 400,000 GB-s a month, then $12.50 a million. About $5 to $7 a
  month for **1,000 servers**. Past that, one object reaches its soft limit of about a
  thousand messages a second, and the connections need sharing out between several.

## Setting it up

Do this once, from this folder. `wrangler` opens a browser the first time, to sign in to Cloudflare.

1. **The tools.**

   ```sh
   npm install
   ```

2. **A rate limiting rule**, so a flood of connections is stopped before the Worker runs.
   In the dashboard: `humpback.network` → Security → WAF → Rate limiting rules → Create.
   When *URI Path* equals `/connect`; 10 requests in 10 seconds, counted by IP; block
   for 10 seconds. (The free plan has one rule.)

3. **On the Paid plan**: Account → Billing: a spending limit for Workers and one for
   Durable Objects, and a notification well below each.

4. **Deploy it.** This also adds the DNS record for `buoy.humpback.network`, and sets
   `BUILD` to the commit it was built from, shown at `/stats`.

   ```sh
   npm run deploy
   ```

## Checking what runs

Building is repeatable: the same commit gives the same bundle, byte for byte.

```sh
git checkout <the build /stats shows>
npm ci
npx wrangler deploy --dry-run --outdir dist
shasum -a 256 dist/index.js
```

That shows what was built from the code. Nobody outside Cloudflare can see that it's what
runs: that still takes trusting whoever runs the buoy, until buoys run where the hardware
can vouch for them ([Out of sight, 7](../proposals/out-of-sight.md#7-buoys)).

## Looking after it

- **`https://buoy.humpback.network/stats`**: the build, how many servers are connected,
  and today's keys, messages and bytes. It never shows key ids or addresses.
- **The limits** are in `wrangler.jsonc`: messages and megabytes a key may send in a day,
  connections a key may make in a day, servers connected at once. Change them and deploy
  again; connected servers stay connected.

## Working on it

```sh
npm test
npm run check
```

The tests run the buoy's own work (`src/hub.ts`) without Cloudflare; `src/index.ts` is the
little that ties it to a Worker and a Durable Object.
