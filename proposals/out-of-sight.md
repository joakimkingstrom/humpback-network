# Out of sight

*A proposal, 13 December 2026. Not part of the specification, and nothing here is built.
Its companion is [Through friends](through-friends.md). Revised the same day with your
design: paired servers directly, everything else through echoes (7) from a container of
its own, a key for the network (6), and signing in with OIDC (1).*

How a server can take part without giving away where it is, and how the network can be
opened without anybody publishing their own server.

**With friends first** ([Through friends](through-friends.md)), two of these parts matter
now:

- **1**, Cloudflare Access in front, with service tokens between friends;
- **7**, echoes (relays), for friends who can't reach each other.

The rest are for when humpback.network itself opens.

## What a server gives away on humpback.network today

- **Its address goes round.** It's in every meeting the server asks for, and in the
  `servers` that meetings answer with. A new key costs nothing, so anyone can list every
  server's address in a few hours.
- **The address is the server's own**, the one its people open. Its
  `/.well-known/humpback` there says it's Humpback, which version, and the server's name.
- **Every server it asks sees its IP**, whatever stands in front of it for incoming
  traffic.
- **One key ties it all together.** The key its friends know also signs its gigs (which
  say roughly where it is) and its library's shape.

And somebody has to publish the first address before anyone can get in.

## At a glance

| | Part | What it's for | Changes | Size |
|---|---|---|---|---|
| 1 | Cloudflare Access in front | People's pages behind Access; what signs in its own way let through | Docs; headers for each paired server | Small |
| 2 | An address for the network | The network never sees the address people use | Pages 1 and 7; a setting | Medium |
| 3 | Asking through a proxy | Servers asked don't see the IP | One rule on page 2; a setting | Small |
| 4 | Telling servers apart | Hidden servers neither break agreement nor make it cheap | Page 9 | Medium |
| 5 | Asking only | Taking part with no address at all | Page 7; a setting | Small |
| 6 | A key for the network | Nothing links the server on the network to the one its friends know | Page 1; a second key | Medium |
| 7 | Echoes (relays) | Reaching the network without a domain, a tunnel, an open port or giving away an address | A new page; a container; a service | Large |
| 8 | Meeting points | Getting in without anybody publishing their own server | Page 7; a service | Medium |

## Who sees what

| Set-up | Your server's own address | Your IP, coming in | Your IP, going out | Linked to the server your friends know |
|---|---|---|---|---|
| Today | Seen | Seen | Seen | Yes |
| 1, on a Cloudflare Tunnel | Seen | Hidden | Seen | Yes |
| 2, on a tunnel | Hidden | Hidden | Seen | By the key, for anyone who knows your own address |
| 2 and 3 | Hidden | Hidden | Hidden | By the key |
| 2, 3 and 6 | Hidden | Hidden | Hidden | No |
| 5 and 3 | Hidden | Nothing comes in | Hidden | By the key, without 6 |
| 7, 3 and 6 | Hidden | Hidden | Hidden | No |

## 1. Cloudflare Access in front

For a server whose people reach it at a public hostname. Access makes people sign in
before anything reaches Humpback; what other servers and devices need is let through.

**What to leave open.** Make a second Access application for the same hostname, covering
these paths, with a Bypass policy. Each carries a permission of its own:

| Path | What it's for | Why it can be open |
|---|---|---|
| `/.well-known/humpback` | What the server says of itself | Public by design |
| `/federation/*` | Other servers | Every request is signed. `/federation/play/<token>`, which a friend's browser fetches, carries a token good for an hour |
| `/api/cast/*` | A Chromecast or an Apple TV fetching tracks | Keys good for hours |
| `/s/*`, `/api/s/*` and the app's own files (`/assets/*`, `/brand/*`) | Public links | A token in the address |
| `/api/live/calendar/*` | The gigs calendar feed | A token in the address |
| `/rest/*` | Other apps | App passwords |
| `/invite/*`, `/pair/*` | People and servers joining | One-time tokens |

A path whose feature isn't used can stay behind Access.

**On a Cloudflare Tunnel** (cloudflared running next to Humpback), no port is open at
home and the home IP isn't in DNS. `FORWARDED_ALLOW_IPS` must name cloudflared's address,
or every visitor shares the sign-in limits and counts as being on the home network.
Tailscale and the home network don't go through Cloudflare, so Access doesn't affect them.

**Paired servers through Access, too.** This avoids opening `/federation/*` to the whole
internet:

- Access's *service tokens* are a client id and a secret, sent as two headers
  (`CF-Access-Client-Id` and `CF-Access-Client-Secret`). A *Service Auth* policy lets
  requests that carry them through.
- Humpback keeps, for each paired server, headers to send with every request to it,
  encrypted like its other secrets. A signature covers a fixed list of headers
  ([page 2](../spec/02-signed-requests.md)), so adding these changes nothing else.
- Pairing hands them over. The inviting admin can put the token in when making the
  invite, and the pairing answer carries it, as an optional `"headers": {…}`. The server
  that pairs sends its own the same way, in the pairing request. A signed request changes
  them when a token is renewed.
- Then only `/.well-known/humpback`, `/federation/pair` (the invite's one-time token) and
  `/federation/play/*` need leaving open for other servers. A browser can't add headers
  to a track it plays.

**Signing in with OIDC** (wanted, 13 December). Humpback signs people in with an OpenID
Connect provider: Cloudflare Access itself, or Authentik, Pocket ID and the like. Behind
Access, one account gets a person through Access and into Humpback, with one sign-in.

- **First**, with no provider to set up: Humpback trusts Access's own signed token
  (`Cf-Access-Jwt-Assertion`), checked against the team's public keys, and signs in the
  person it names. A server reached around Cloudflare still makes people sign in.
- **Then** OIDC for any provider.
- **People still come in by invite.** An OIDC account is linked to a Humpback user; it
  never makes one by itself.
- **What can't sign in through a browser keeps its own way**, the paths in the table:
  Chromecast and Apple TV, Subsonic apps on `/rest`, public links. The desktop and iOS
  apps sign in through a browser window and get a token of their own; how they get past
  Access needs working out before this is built.
- **Paired servers** come through with service tokens, as above.

What this doesn't do: the network still learns the hostname (that's 2), and the servers
asked still see the IP (that's 3).

## 2. An address for the network

So that the network never sees the address people use.

**The setting.** *Address on humpback.network* (`NETWORK_ADDRESS` in `.env`, or in
Settings): any https address that reaches the same Humpback. The obvious one is a second
hostname on the same Cloudflare Tunnel, under a domain that says nothing about whose it
is.

**Answers depend on the host.** Humpback answers according to the host it's asked at:

- **At the network address**, only `/.well-known/humpback` and `/federation/open/*`;
  anything else is 404. Its `.well-known` gives the network address, the name on the
  network (below) and `open`.
- **At any other address**, as today but without `open`, and `/federation/open/*` answers
  404. Knowing the server's own address no longer tells anyone that it takes part.

The tunnel can be told the same, so that a request for anything else never reaches
Humpback at all:

```yaml
ingress:
  - hostname: n-7f3a.example.net
    path: ^/(\.well-known/humpback|federation/open/.*)$
    service: http://frontend:8080
  - hostname: n-7f3a.example.net
    service: http_status:404
  - hostname: music.example.org
    service: http://frontend:8080
  - service: http_status:404
```

**What it says of itself there.**

- **A name on the network**, apart from the server's own name, since "Anna's music" says
  whose it is. Left blank, it's the first twelve characters of the key id.
- **No version**: `"humpback": "Humpback"`, and the same in the `User-Agent` of every
  request the server makes on the network. A list of servers is then no list of servers
  running a version with a known hole.

**Everything the server sends on the network** names the network address: meetings,
buckets, and the rest.

**Other ways to have a second address**: Tailscale Funnel on a second Tailscale node (it
has its own name, and the home IP stays hidden), a small virtual server forwarding over
WireGuard, or an echo (7). A name under `humpback.network`
([page 12](../spec/12-names.md)) points straight at an IP, so it hides nothing.

**Spec.**

- Page 1: a server may answer at more than one address, and its `.well-known` at each
  describes that address. What counts is the address it was fetched from, which is how
  taking a server up already works.
- Page 7: a server that takes part says `open`, and answers `/federation/open/*`, at its
  network address; at its other addresses it may leave both out. It sends only its network
  address on the network. `humpback` may be just the software's name.

Without 6 the key is the same at both addresses. Someone who knows the server's own
address can find it on the network, though not the other way round.

## 3. Asking through a proxy

So that the servers it asks don't see its IP.

**The setting.** `NETWORK_PROXY`, as `socks5://…` or `http://…`: for example Gluetun's
HTTP proxy (`http://gluetun:8888`), Cloudflare WARP in proxy mode, or Tor
(`socks5://tor:9050`).

**What goes through it**: everything on humpback.network. That's meetings, buckets,
records, the analysis, texts, ratings and dials, the starting list, meeting points, and
fetching the `.well-known` of servers it's told of.

What doesn't:

- **Sources like MusicBrainz.** They would see a VPN's exit shared with strangers, and
  might limit or block it.
- **Paired servers**, unless the admin chooses.

**The address check stays.** Humpback still looks the name up itself, checks that the
address is on the public internet, and asks the proxy to connect to that address. With
SOCKS5 it sends the address itself; with HTTP it sends CONNECT to the address and uses TLS
for the name. The local resolver learns which network hosts the server looks up, but not
what it asks them.

**In a container of its own.** With echoes (7), everything for the network leaves from a
second container, and the proxy setting goes there.

**It never goes round the proxy.** When the proxy can't be reached, network requests fail
and wait; they're never sent directly. Otherwise a VPN that drops would give the IP away
without anyone noticing.

**Spec.** One rule on page 2: where a request comes from says nothing about who signed
it. Servers may ask through proxies, VPNs and Tor. A server may use a request's source
address to limit how much it answers, but never to tell servers apart or to judge whether
they're related.

**Worth knowing.** Cloudflare's bot protection can challenge requests from VPN and Tor
exits. A server whose network address is behind Cloudflare should make sure
`/federation/open/*` isn't challenged. Tor works, slowly.

## 4. Telling servers apart when their addresses are hidden

Agreement ([page 9](../spec/09-earned-trust.md#agreement)) needs three servers with
standing on *unrelated networks*. Today that means:

- different IPv4 /16s (IPv6 /32s) for the first address each server's name resolves to;
- different names.

Four things are wrong with that:

1. **It's the server's own word.** It reads the server's DNS, which the server writes.
2. **Shared front ends make everyone one.** Behind Cloudflare, Tailscale Funnel or a
   relay, servers resolve into a few ranges. If 2, 3 and 7 catch on, agreement stops.
3. **A provider counts as one network.** An IPv6 /32 is a whole provider's, and home
   servers with the same provider often share an IPv4 /16. So friends in one town count
   as one.
4. **Free names count as owners.** `a.duckdns.org` and `b.duckdns.org` are two owners, at
   no cost.

What this proposal does instead:

- **What the judging server saw, not what DNS says.** It keeps the addresses it actually
  connected to when a server's answers came in, for thirty days. Two servers are related
  when any of those addresses share a range.
- **Shared front ends say nothing.** There's a list of ranges shared by many people's
  servers: Cloudflare's (which it publishes), Tailscale Funnel's, and known relays'. An
  address in one of them gives no range at all.
- **Names go by the Public Suffix List.** The owner of a name is its registrable domain by
  that list. A name under a suffix from the list's private section (dynamic DNS, `ts.net`,
  and `humpback.network` once it's on the list) says nothing, since another one costs
  nothing.
- **Where nothing can be seen, time stands in.** A server whose range or name says nothing
  counts as a network of its own only once it has had standing with the judging server for
  ninety days. Until then its answers are kept and checked as now, and it earns standing;
  it just doesn't make up one of the three.

What that does:

- **A server with its own address and its own domain** counts as it does today.
- **A hidden server** costs whoever runs it ninety days of answers that matched the source,
  each checked, before it can help make anything agreed.
- **A burst of hidden servers** counts for nothing for three months.
- **A young network of hidden servers** agrees on little at first. It looks things up
  itself meanwhile, which is where it would be without the network.

**Spec.** Page 9, the paragraph on unrelated networks.

**Still open**: whether IPv6 should be compared by /48 rather than /32. That's fairer to
home servers with the same provider, and a little cheaper for someone renting servers.

## 5. Asking only

For a server that wants what the network has, with no address at all.

- **The setting.** humpback.network: *Off*, *Asking only*, or *Asking and answering*.
- **Asking only** needs no network address. The server says `open` nowhere, and
  `/federation/open/*` answers 404. Its meetings and other requests leave `address` and
  `name` out.
- **What it can do**: meet servers, and take buckets, records, analysis and the rest, like
  any server.
- **What it can't**: give anything, pass anything on, be anyone's neighbour, have standing,
  or be in the figures or the map. Its people's gigs don't travel.
- **How others treat it**: as any stranger ([page 8](../spec/08-rounds.md)'s places for
  strangers). A server may give askers with no address fewer of those places; the
  reference server would give them one of the three a round.

With 3, the network sees a key and nothing else.

**Spec.** On page 7, `address` and `name` become optional in a meeting. A server that
sends neither is asking only: it's never named in `servers` and never taken up. The same
goes for the request bodies on pages 9 and 6.5 to 17.

A network of askers alone would have nothing to ask. Echoes and meeting points (7 and 8)
make giving easy enough that asking only should stay the exception.

## 6. A key for the network

So that nothing links the server on the network to the server its friends know.

- **A second key pair**, made when the server first takes part. The network address's
  `.well-known` shows it; the server's own addresses show its own key, as today.
- **Everything on humpback.network is signed with it**: meetings, buckets, records
  (figures, map, gigs), the analysis and texts.
- **Pairing, shared libraries and paired servers' metadata** keep the server's own key.
- **Friends can know both, if both want.** The `hello` answer
  ([page 4](../spec/04-pairing.md#saying-hello)) may carry
  `"network": {"key_id": …, "address": …}`. It's off unless the admin says so.
- **Changing it** works as on page 4: the old key signs the new one. A server that knows
  the old key, and checks the proof, carries its standing over.

**Spec.** Page 1: a server may use a key of its own for humpback.network, and to the
network that's another server.

It's best done before the network opens. An existing server that moves to a second key
starts its standing again.

**Decided** (13 December): every server gets one. It's kept in the network's own container
(7), apart from the server's own key.

## 7. Echoes

*Rewritten 13 December 2026 with your design. Relays are called echoes; "buoy" is kept for
something else.*

For reaching the rest of the network without a domain, a tunnel or an open port, and
without giving away an address. Paired servers still reach each other directly. An echo is
for everything else, and for friends who can't reach each other.

**A container of its own.** Network traffic leaves from a second container next to
Humpback, which may have its own address on the home network (Docker's `macvlan` or
`ipvlan`). That isn't for security: it makes the traffic easy to see and pick out on the
router, should there ever be a problem. The container holds:

- the network key (6), never the server's own key, which stays with Humpback for pairing;
- the connection out to an echo;
- the proxy setting (3), for leaving through a VPN as well.

Humpback hands it what the network asks for and what it's willing to give, over Docker's
internal network.

**Connecting.** The container opens a WebSocket out to `wss://echo.humpback.network/connect`,
the request signed with the network key as on [page 2](../spec/02-signed-requests.md),
with `Humpback-To: echo`. Servers connected to the echo reach each other by network key
id, in messages down those connections ([page 13](../spec/13-echoes.md)). Servers with an
address of their own asking one that has only an echo (an address `/r/<network key id>`
at the echo) come later.

**Encrypted end to end.** Requests today are signed but not encrypted, and what a server
asks about (which recordings, which albums) says what its library holds. Through an echo,
each request and answer is encrypted to the other server (HPKE, RFC 9180), to an X25519
key published beside its network key and signed by it. The echo sees only:

- which network keys talk to each other,
- how much, and when.

Not paths, not what's asked, not what's answered. Each end talks only to the echo, so
neither sees the other's IP. The echo sees the container's IP, or a VPN's exit when the
container uses one (3).

**What goes through.** Metadata only: packs, records, the analysis, texts and ratings,
dials. Never music, and never images: artwork goes as a reference (the source and the
image's id there, at iTunes or the Cover Art Archive, say), and each server fetches the
image itself. Friends who can't reach each other can give each other metadata through an
echo, but not play each other's music.

- A message is at most 8 MB, the largest pack the spec allows. (A Durable Object takes
  WebSocket messages of up to 32 MiB.)
- Each kind keeps to the size its page gives it. The echo can't read what it passes, so
  the server receiving it refuses anything larger.
- Each network key has a day's allowance at the echo, as well as its own budget.

**Logging nothing, and how anyone would know.** Cheapest first:

1. **Encryption**, as above, leaves an echo little to log: key ids, sizes and times.
2. **Reproducible builds.** The echo's code is in this repo, and anyone who builds it
   gets the same image hash. Every hash deployed goes into a public log (Sigstore's
   Rekor) and onto the echo's public page. That shows what's said to run; it's still
   trust.
3. **Hardware attestation**, later. An echo on a confidential VM (AMD SEV-SNP or Intel
   TDX) or in an AWS Nitro Enclave: the chip signs a hash of what is running, and a
   server checks that it matches a reproducible build before connecting. The echo's key is
   made inside and can't be copied out. That's proof, trusting the chip's maker. It costs
   more, and Cloudflare Workers can't do it. Worth it once a foundation runs the echoes.

**Open about itself.** A public page on humpback.network for each echo: its build hash,
version, servers connected, traffic by the hour and uptime. Never key ids or addresses.

**Who runs them.** You, to begin with. If it grows, a foundation paid for by donations.
Anyone may run an echo, and a server chooses which it uses; `echo.humpback.network` is the
default. An echo may refuse a key.

**Traffic.** Estimates from the sizes the spec allows. Nothing has run between real
servers yet, so these are orders of magnitude; Humpback already counts megabytes a day, so
real figures will follow.

- **Records** (figures about 4.5 KB, map about 3 KB, gigs about 2 KB) grow fastest: if
  every server holds every other's, refreshed daily, the total grows with the square of
  the number of servers.
- **Day to day** (metadata, texts, new albums): about 1 to 5 MB a server a day.
- **Joining**: catching up on the analysis at about 4 KB a recording, 100 to 500 MB once,
  held back by the day's budget (1 GB).

| Servers | A day | A month, in and out | On average |
|---|---|---|---|
| 100 | ~2 GB | ~120 GB | under 1 Mbit/s |
| 1,000 | ~20 GB | ~1.2 TB | ~4 Mbit/s |
| 10,000 | ~180 GB | ~11 TB | ~35 Mbit/s |

At 10,000 servers the records need a cap, as the map already has (a thousand).

**Cost.** An echo only copies bytes, so it needs little computing. Prices as of mid-2026,
to be checked before deciding:

- **A small VPS** (2 vCPUs, 4 GB) with an echo written in Go or Rust holds thousands of
  connections. Hetzner's EU cloud servers include 20 TB of traffic a month, so about €5 to
  €10 a month covers up to roughly 10,000 servers. A second one stands by.
- **Cloudflare Workers with Durable Objects**: no servers to look after and no charge for
  traffic. Built as below, about $5 a month up to 1,000 servers and roughly $150 to $200
  at 10,000, when the connections need several objects and messages between them are
  paid for. No attestation.
- **A confidential VM**, for attestation: about $30 to $70 a month for the smallest.

**Decided** (13 December): Cloudflare to begin with, a Hetzner VPS later.

**Built to be cheap on Cloudflare.** Both servers already hold a WebSocket to the echo, so
a request and its answer can travel as WebSocket messages rather than as requests, and
Cloudflare bills incoming WebSocket messages at one request for every twenty. With every
connection held by one Durable Object (or a few, each for a share of the keys), passing a
message on is a step inside that object, not a request of its own. Outgoing messages are free.

Checked against Cloudflare's pricing pages on 13 December 2026: the Workers Paid plan is
$5 a month, with 10 million Worker requests and, for Durable Objects, 1 million requests
($0.15 a million after) and 400,000 GB-s of duration ($12.50 a million after); no charge
for traffic. At 1,000 servers, about 3 million requests a day, each a message there and an
answer back, come to about 9 million billed requests a month, about $1.20 over the plan.
One object kept busy all month uses about 330,000 GB-s, inside what's included. So about
$5 to $7 a month. On the free plan, which now has Durable Objects with daily limits
that stop rather than bill, an echo has room for about 300 servers at no cost. One object takes about a thousand messages a second (a soft limit);
1,000 servers need about 70 on average.

**Keeping the bill in hand.**

- **Spending limits** on the account: one for Workers and one for Durable Objects. Past
  the amount set, new invocations are blocked (stored data still costs, a few cents).

- **The echo's own limits**: each network key's day's allowance (messages and megabytes),
  kept in the Durable Object; a most number of keys connected at once; new keys refused
  past it.
- **A rate limiting rule** in front of the Worker, for the connecting address
  (`/connect`): requests it blocks are stopped before the Worker runs. The free plan has
  one rule, counting by IP address over 10 seconds; enough for connecting.
- **Billing notifications** on the account, at amounts you choose, well below the limits.

Attestation when a foundation takes over.

**Nothing else changes.** To other servers an echo's address is an address with a path,
which page 2 already allows, since what's signed is the path from `/federation` on. They
meet it, ask it and judge it like any other server.

**Spec.** A new page: connecting, the encryption, limits and the public page. Like page 12,
it describes a service somebody runs for others that nothing in the network needs.

## 8. Meeting points

So that somebody can open the network without publishing their own server. Other networks
call these seed servers.

**What one is.** A small, always-on service that takes part in humpback.network only to
introduce servers to each other.

- It has a key and a `.well-known/humpback` whose `supports` says `"open"` and
  `"meeting-point"`, and it answers meetings.
- It holds no library and gives nothing else: `404` to everything but meetings. So it never
  has standing and never counts for anything.

**How servers use one.**

- **Getting in.** The starting list (page 7) names meeting points. The reference server
  could offer one list by default, say `https://humpback.network/start.json`, naming
  yours. The network stays off until the admin switches it on.
- **Afterwards.** A server meets a meeting point when it has fewer neighbours than it
  wants, and otherwise now and then (one round in fifty). It never counts one as a
  neighbour, and asks it nothing else.

**How a meeting point learns of servers.** It's the one exception to "a server learns of
others only from the ones it chose to ask": a meeting point takes up the servers that
meet it.

- **The check.** After answering, it checks the asker's address just as a server checks
  one it was told of (page 7): https, on the public internet, and a `.well-known` with
  that key and `open`. An asker with no address (5) isn't kept.
- **What it keeps.** The key id, the address, and when it first and last found the server
  there. It checks each server again once a day, and lets go of one it hasn't found three
  days running.
- **Against floods.** It takes at most a few new servers a day from one source range.
  That's limiting, the one use of a source address the spec allows. It also caps how many
  servers it holds, keeping those it has known longest.

**What it hands out.** Up to three servers, never the asker:

- one it has known for more than thirty days;
- one it has known for seven to thirty days;
- one at random.

They come from different ranges where it can manage. That way a burst of new servers
can't fill every answer.

**What it can't do.** Make anything up: answers, records and standing all come from
servers' own signatures and from each server's own checks. It does choose whom a
newcomer meets first, though, so a dishonest one could keep a newcomer among its friends.
That's the risk page 9 already names. Hence two things:

- more than one meeting point, run by different people once there are some;
- a server that has neighbours needs meeting points only now and then.

**What it sees.**

- **Addresses.** The address of every server that introduces itself, which anyone could
  gather by meeting servers.
- **IPs.** The IP of each meeting, unless the server asks through a proxy (3). It keeps
  none beyond a day's counts.

**On Cloudflare.** One Worker and a D1 database, as the names service is, reusing its
signature check (`names/src/signed.ts`).

- **Requests**: `GET /.well-known/humpback` and `POST /federation/open/meet`. It could
  serve the starting list too.
- **Background work**: a scheduled run checks addresses again.
- **Its key**: it signs nothing, so the Worker needs only its public key. The private key
  stays offline.
- **Cost**: a meeting is one request and a few database reads, and servers come rarely,
  so it fits the free plan for a long while.

**Where.** For example `meet-1.humpback.network` and `meet-2.humpback.network`, outside
Cloudflare Access. Later, one on a second provider, so that one company's outage doesn't
close the door.

**Spec.** Page 7's *Getting in*: meeting points, the exception to how servers learn of
others, what they keep and hand out, and `meeting-point` in `supports`.

## How it could fit together

**Opening the network.** Two meeting points, and the reference server's starting list
naming them. Nobody's own server is published.

**Your own server.**

- An echo (7), from a container of its own; or a network address on your Cloudflare
  Tunnel (2), if you'd rather.
- Its own key (6).
- Asking through Gluetun (3).

The network sees a name that says nothing, Cloudflare's addresses, a VPN's exit, and a
key seen nowhere else. Your server gives, earns standing, and after ninety days counts
towards agreement (4).

**Someone who wants as little to do with it as possible**: asking only (5), through a
proxy (3).

## Order of work

With friends first, as [Through friends](through-friends.md) suggests:

1. **Access in front** (1): the docs now, then service tokens between friends.
2. **The network's container, its key and echoes** (6 and 7): the container and key, then
   encryption between servers, then one echo, run by you.

When humpback.network is to open:

3. **The network's own identity**: an address, a key, a name, and asking only (2, 6 and 5),
   with asking through a proxy (3).
4. **Telling servers apart** (4), before many servers hide.
5. **Meeting points** (8).

Whichever comes first, the day's budget needs a share kept back for the server's own
asking and for servers with standing. Otherwise strangers can use it all up and stop the
server asking.

## For you to decide

- Whether the reference server's starting list names your meeting points by default. It
  would still be off until switched on.
- The meeting points' names, and whether they're only on Cloudflare to begin with.
- The ninety days in 4.
- Whether askers with no address get fewer places (5).
