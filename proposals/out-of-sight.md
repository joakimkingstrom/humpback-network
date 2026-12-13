# Out of sight

*A proposal, 13 December 2026. Not part of the specification, and nothing here is built.
Its companion is [Through friends](through-friends.md).*

How a server can take part without giving away where it is, and how the network can be
opened without anybody publishing their own server.

**With friends first** ([Through friends](through-friends.md)), two of these parts matter
now:

- **1**, Cloudflare Access in front, with service tokens between friends;
- **7**, relays, for friends who can't reach each other.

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
| 2 | An address for the network | The network never sees the address people use | Pages 1 and 8; a setting | Medium |
| 3 | Asking through a proxy | Servers asked don't see the IP | One rule on page 3; a setting | Small |
| 4 | Telling servers apart | Hidden servers neither break agreement nor make it cheap | Page 9 | Medium |
| 5 | Asking only | Taking part with no address at all | Page 8; a setting | Small |
| 6 | A key for the network | Nothing links the server on the network to the one its friends know | Page 1; a second key | Medium |
| 7 | Relays | Being reached without a domain, a tunnel or an open port | A new page; a service | Large |
| 8 | Meeting points | Getting in without anybody publishing their own server | Page 8; a service | Medium |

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
  ([page 3](../spec/03-signed-requests.md)), so adding these changes nothing else.
- Pairing hands them over. The inviting admin can put the token in when making the
  invite, and the pairing answer carries it, as an optional `"headers": {…}`. The server
  that pairs sends its own the same way, in the pairing request. A signed request changes
  them when a token is renewed.
- Then only `/.well-known/humpback`, `/federation/pair` (the invite's one-time token) and
  `/federation/play/*` need leaving open for other servers. A browser can't add headers
  to a track it plays.

**Later, if wanted**: Humpback could check Access's own token
(`Cf-Access-Jwt-Assertion`) on its pages, so that a server reached around Cloudflare still
makes people sign in. One day it could even sign people in as whoever Access says they are.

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
WireGuard, or a relay (7). A name under `humpback.network`
([page 11](../spec/11-names.md)) points straight at an IP, so it hides nothing.

**Spec.**

- Page 1: a server may answer at more than one address, and its `.well-known` at each
  describes that address. What counts is the address it was fetched from, which is how
  taking a server up already works.
- Page 8: a server that takes part says `open`, and answers `/federation/open/*`, at its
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

**It never goes round the proxy.** When the proxy can't be reached, network requests fail
and wait; they're never sent directly. Otherwise a VPN that drops would give the IP away
without anyone noticing.

**Spec.** One rule on page 3: where a request comes from says nothing about who signed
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
- **How others treat it**: as any stranger ([page 6](../spec/06-rounds.md)'s places for
  strangers). A server may give askers with no address fewer of those places; the
  reference server would give them one of the three a round.

With 3, the network sees a key and nothing else.

**Spec.** On page 8, `address` and `name` become optional in a meeting. A server that
sends neither is asking only: it's never named in `servers` and never taken up. The same
goes for the request bodies on pages 9 and 14 to 17.

A network of askers alone would have nothing to ask. Relays and meeting points (7 and 8)
make giving easy enough that asking only should stay the exception.

## 6. A key for the network

So that nothing links the server on the network to the server its friends know.

- **A second key pair**, made when the server first takes part. The network address's
  `.well-known` shows it; the server's own addresses show its own key, as today.
- **Everything on humpback.network is signed with it**: meetings, buckets, records
  (figures, map, gigs), the analysis and texts.
- **Pairing, shared libraries and paired servers' metadata** keep the server's own key.
- **Friends can know both, if both want.** The `hello` answer
  ([page 2](../spec/02-pairing.md#saying-hello)) may carry
  `"network": {"key_id": …, "address": …}`. It's off unless the admin says so.
- **Changing it** works as on page 2: the old key signs the new one. A server that knows
  the old key, and checks the proof, carries its standing over.

**Spec.** Page 1: a server may use a key of its own for humpback.network, and to the
network that's another server.

It's best done before the network opens. An existing server that moves to a second key
starts its standing again.

## 7. Relays

For being reached without a domain, a tunnel or an open port: by the network, or by a
friend that can't otherwise reach this server.

**What a relay is.** A small service at an https address. A server connects *out* to it
and gets an address under the relay's: `https://relay.example/r/<key id>`. Requests to
that address are passed down the connection to the server, and its answers back up.

**Connecting.** The server opens a WebSocket to `wss://relay.example/connect`. Its first
message is a request signed as on page 3, with `Humpback-To: relay` and its key in
`Humpback-Key`, as the names service has it. The relay gives the address `/r/<key id>`
only to the key that signed.

**What it passes on.**

- **Paths**: only `/.well-known/humpback` and `/federation/*`.
- **Sizes**: within those the spec allows.
- **When**: only while the server is connected; otherwise it answers `503` with
  `Retry-After`.
- **How much**: each server has a day's allowance at the relay as well as its own.

Playing from a friend's shared library through a relay would pass the music through it as
well, so a relay may leave `/federation/play/*` out.

**Nothing else changes.** To other servers it's an address with a path, which page 3
already allows, since what's signed is the path from `/federation` on. They pair with it,
meet it, ask it for buckets and judge it like any other server.

**What a relay can and can't do.** It can't change what matters, since packs and records
are signed by their makers. It sees the traffic, and the connecting server's IP unless
that server connects through a proxy (3). Like any host, it can stop passing things on.

**On Cloudflare.** A Worker routes `/r/<key id>/…` to a Durable Object for that key. The
Durable Object holds the server's WebSocket, hibernating while idle, and passes requests
down it. Cloudflare's paid Workers plan ($5 a month) would cover a small network easily;
the free plan may do to start with.

**Who answers for it.** Whoever runs the relay, as with names (page 11). It can refuse a
key.

**Spec.** A new page. Like page 11, it describes a service somebody runs for others that
nothing in the network needs.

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

- **Getting in.** The starting list (page 8) names meeting points. The reference server
  could offer one list by default, say `https://humpback.network/start.json`, naming
  yours. The network stays off until the admin switches it on.
- **Afterwards.** A server meets a meeting point when it has fewer neighbours than it
  wants, and otherwise now and then (one round in fifty). It never counts one as a
  neighbour, and asks it nothing else.

**How a meeting point learns of servers.** It's the one exception to "a server learns of
others only from the ones it chose to ask": a meeting point takes up the servers that
meet it.

- **The check.** After answering, it checks the asker's address just as a server checks
  one it was told of (page 8): https, on the public internet, and a `.well-known` with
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

**Spec.** Page 8's *Getting in*: meeting points, the exception to how servers learn of
others, what they keep and hand out, and `meeting-point` in `supports`.

## How it could fit together

**Opening the network.** Two meeting points, and the reference server's starting list
naming them. Nobody's own server is published.

**Your own server.**

- A network address on your Cloudflare Tunnel (2), or a relay (7) if you'd rather have no
  tunnel at all.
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
2. **Relays** (7), when friends need to reach each other without a tunnel.

When humpback.network is to open:

3. **The network's own identity**: an address, a key, a name, and asking only (2, 6 and 5),
   with asking through a proxy (3).
4. **Telling servers apart** (4), before many servers hide.
5. **Meeting points** (8).

Whichever comes first, the day's budget needs a share kept back for the server's own
asking and for servers with standing. Otherwise strangers can use it all up and stop the
server asking.

## For you to decide

- Whether every server gets a key of its own for the network (6). I'd say yes, before
  the network opens.
- Whether the reference server's starting list names your meeting points by default. It
  would still be off until switched on.
- The meeting points' names, and whether they're only on Cloudflare to begin with.
- Whether to run a relay (7), and its cost.
- The ninety days in 4.
- Whether askers with no address get fewer places (5).
