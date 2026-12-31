# 12. Buoys

*Written; no buoy is running yet.*

A buoy lets servers reach each other with no address of their own. Each connects out to
it, and it passes messages between them that it can't read. It also introduces servers
that take part to each other, so a new server can join humpback.network without knowing
anyone. Buoys are relays; the name is for what's moored out on the water, where everyone
can find it.

The bytes a server signs and seals with here, `humpback-echo-box:` and `humpback-echo:`,
still use the first name buoys had, because what keys sign is never renamed.

A server uses a key of its own for the network with a buoy, never the key its paired
servers know it by.

## Connecting

```
GET /connect
Upgrade: websocket
```

Signed as on [page 2](02-signed-requests.md), with `Humpback-To: buoy` and the server's
public key in `Humpback-Key` (base64, 32 bytes), since the buoy has never met it. The key
needn't be covered by the signature: it has to hash to the key id that is. Two more
headers carry the key others seal messages to:

| Header | Value |
|---|---|
| `Humpback-Box-Key` | An X25519 public key, base64 (32 bytes) |
| `Humpback-Box-Signature` | Ed25519 by the network key over the bytes of `humpback-echo-box:` followed by the box key's 32 bytes, base64 |

A server that takes part in humpback.network, and wants to be introduced to others, adds
`Humpback-Open: 1`. Without it, the buoy passes its messages on but never introduces it.

The buoy refuses:

- `401` when the request isn't signed as it should be, a nonce comes again, or the box
  key's signature doesn't match;
- `429` when the key has used its day's allowance, or connected too often today;
- `503` with `Retry-After` when it holds as many connections as it takes;
- `426` when it isn't a WebSocket.

A second connection with the same key takes the place of the first, which is closed with
code `4000`.

Once connected, the buoy says what the key may use today:

```json
{ "hello": { "key_id": "<its key id>", "allowance": { "messages": 20000, "bytes": 524288000 },
  "used": { "messages": 12, "bytes": 40211 }, "resets": "2026-12-14T00:00:00Z" } }
```

## Messages

Binary WebSocket messages, in both directions:

| Bytes | |
|---|---|
| 1 | `1` a request, `2` an answer |
| 16 | A key id (its 32 hex characters as 16 bytes): the one it's *to* when sent, the one it's *from* when delivered |
| 4 | A number the asker chooses, big-endian; the answer carries the same |
| the rest | Sealed (below) |

The buoy puts the sender's key id in place of the receiver's and passes it on. It doesn't
look at the rest. When it can't pass a message on, it tells the sender, in a text message:

```json
{ "refused": { "to": "<key id>", "kind": 1, "id": 7, "why": "away" } }
```

`why` is `away` (not connected), `allowance` (the sender's day is used up), `too large`
or `malformed`.

**Looking a server up**, before sealing anything to it: the text message
`{"look": "<key id>"}` is answered with

```json
{ "found": { "key_id": "…", "key": "<base64>", "box": "<base64>", "box_signature": "<base64>",
             "group": "9f2c4e1a7b3d5f60" } }
```

or `{"away": "<key id>"}`. The asker checks that `key` hashes to the key id and that
`box_signature` is right, so the buoy can't put a key of its own in between.

**Being introduced.** The text message `{"introduce": {}}` is answered with up to three
servers that are connected with `Humpback-Open: 1`, never the asker:

```json
{ "introduced": [ { "key_id": "…", "key": "<base64>", "box": "<base64>",
                    "box_signature": "<base64>", "group": "9f2c4e1a7b3d5f60" } ] }
```

Each entry is what `found` gives, checked the same way. The buoy chooses them so that a
burst of new servers can't fill an answer:

- one it first saw more than 30 days ago;
- one it first saw seven to 30 days ago;
- one at random.

It chooses from different groups where it can, and gives fewer when it has fewer. Every
answer is chosen again, so asking again usually brings other servers. An introduced server
is only a server to try: the asker meets it, checks it, and takes it up like any other
server it was told of ([page 7](07-humpback-network.md#meeting)).

`group` stands for the network the server connects from. It's the same for every server
connecting from one /16 (IPv4) or /48 (IPv6). It's made with a keyed hash whose key never
leaves the buoy, so the address can't be worked out from it.
It's what servers go by to tell whether servers reached through the buoy are unrelated
([page 9](09-earned-trust.md)); `null` when the buoy can't tell.

**Limits.** A message is at most 8 MiB and 21 bytes. Every message a key sends, looking
up and asking to be introduced included, counts towards its day's allowance, in messages and in bytes; what it is sent
doesn't. The buoy says the numbers in `hello`.

## Sealing

What servers say to each other through a buoy is sealed with HPKE
([RFC 9180](https://www.rfc-editor.org/rfc/rfc9180)), base mode:
DHKEM(X25519, HKDF-SHA256), HKDF-SHA256 and ChaCha20-Poly1305.

- `info` is the bytes of `humpback-echo:` followed by the message's first 21 bytes *as
  the sender sent them*: kind, the receiver's key id, the number. The receiver puts its
  own key id in that place. A message can't be given to another server, or passed off as
  an answer, without failing to open.
- The sealed part is the encapsulated key (32 bytes) and then the ciphertext, with no
  associated data.

Opened, a request is JSON:

```json
{ "method": "GET", "path": "/federation/…", "query": "", "headers": { "…": "…" }, "body": null }
```

signed exactly as on [page 2](02-signed-requests.md), with `Humpback-To` the receiver's
key id; `body` is base64, or `null`. The receiver checks the signature against the key the
buoy said the message was from, and answers, sealed to that server's box key:

```json
{ "status": 200, "headers": { "content-type": "application/json" }, "body": "<base64>" }
```

**What a server says of itself** through a buoy, at `GET /.well-known/humpback`, is its
network key alone: never a name, an address, or another key it has, which would tie it to
the server known elsewhere. `open` is in `supports` while it takes part in humpback.network.

```json
{ "humpback": "1.4.0", "key": "<base64>", "key_id": "<its key id>", "supports": ["buoy", "open"] }
```

Where other servers write it down, it's its buoy address ([page 7](07-humpback-network.md#addresses)).

What may be asked is what servers ask each other anyway, within the sizes each page
gives. Music and images never go through a buoy: artwork goes as a reference that
each server fetches itself.

## What a buoy sees, keeps, and shows

**Sees**: which keys connect and from which IP address (a VPN's, when the server uses
one), which keys send to which, how much, and when. It doesn't see what is said.

**Keeps**: for each key, today's counts; nonces, for ten minutes; the key it makes groups
with. For each server connected with `Humpback-Open: 1`, its key id and when it was first
and last connected, until three days after it was last connected. Nothing about who sends
to whom, no addresses, and no logs. To a server that looks another up, or is introduced to
it, it gives that server's `group`, never its address.

**Shows**, to anyone:

```
GET /stats
```

```json
{ "service": "humpback buoy", "build": "<the commit it was built from>",
  "connected": 412, "today": { "keys": 530, "messages": 1200000, "bytes": 9100000000 } }
```

It never shows key ids or addresses.

## Running one

Anyone may run a buoy; a server chooses which it uses. `buoy.humpback.network` is the
first, and this repository holds one for Cloudflare ([`buoy/`](../buoy/)). A buoy may
refuse a key, and says what it allows in `hello`. The network doesn't depend on them: a
buoy is a service somebody runs for others.
