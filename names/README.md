# Humpback names

The service behind [page 11 of the specification](../spec/11-names.md): a name under
`humpback.network` for a Humpback server that asks for one, and the one DNS record a
certificate authority wants to see before it gives that server an https certificate.

It is one Cloudflare Worker with a small D1 database. Every DNS record it makes is "DNS
only": a name points straight at its server, and no traffic passes through Cloudflare or
through this service.

## What it costs

Nothing beyond the domain, on Cloudflare's free plan, while it stays small:

- **DNS records.** A zone on the free plan made after September 2024 holds 200 records.
  A name takes one or two (A, AAAA) and a third for a few minutes while a certificate is
  made. `MAX_NAMES` in `wrangler.jsonc` is 80 for that reason. More than that needs a paid
  plan (3,500 records).
- **Certificates.** Let's Encrypt gives out 50 new certificates a week for one registered
  domain, all its names together (renewals don't count). That is plenty for 80 names. To
  have the limit count per name, the domain has to be on the
  [Public Suffix List](https://publicsuffix.org/submit/), which also makes browsers treat
  each server as a site of its own (no shared cookies). Worth asking for before this is
  opened to many; listing takes a few weeks.

## Setting it up

Once, from this folder. `wrangler` opens a browser the first time, to sign in to Cloudflare.

1. **The tools.**

   ```sh
   npm install
   ```

2. **The database.** Make it, and put the `database_id` it prints in `wrangler.jsonc`.

   ```sh
   npx wrangler d1 create humpback-names
   npx wrangler d1 migrations apply humpback-names --remote
   ```

3. **The zone id.** In Cloudflare's dashboard, open `humpback.network`; the Zone ID is on
   the Overview page, lower right. Put it in `wrangler.jsonc` as `ZONE_ID`. It isn't a
   secret.

4. **A token that can change the zone's DNS, and nothing else.** In the dashboard: My
   Profile → API Tokens → Create Token → the template "Edit zone DNS" → Zone Resources:
   Include → Specific zone → `humpback.network`. Copy the token, then hand it to the
   Worker (it asks for the value; the token is never written to a file):

   ```sh
   npx wrangler secret put DNS_TOKEN
   ```

5. **A password for yourself**, for seeing the names and taking one back:

   ```sh
   openssl rand -hex 32          # keep this somewhere safe
   npx wrangler secret put ADMIN_TOKEN
   ```

6. **Send it up.** This also adds the DNS record for `names.humpback.network`.

   ```sh
   npx wrangler deploy
   ```

Then `https://names.humpback.network/` answers with a line about itself. (Secrets can only
be put once the Worker exists: if steps 4 and 5 complain, do step 6 first and then them.)

## Looking after it

```sh
# Which names there are
curl -H "Authorization: Bearer $ADMIN_TOKEN" https://names.humpback.network/admin/names

# Take a name back: its records go, and that key is refused from then on
curl -X POST -H "Authorization: Bearer $ADMIN_TOKEN" \
  https://names.humpback.network/admin/names/56475aa75463/take-back
```

Once a day the Worker clears away certificate proofs nobody removed, and old nonces.

## Working on it

```sh
npm run check   # types
npm test        # the whole service, against the real tables in an in-memory SQLite
```

The tests sign requests with the test keys in [`examples/vectors.json`](../examples/vectors.json).
