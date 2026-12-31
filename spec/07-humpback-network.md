# 7. humpback.network

*In use, for servers finding each other. Nothing else travels between unpaired servers yet.*

Pairing is for servers whose admins know each other. humpback.network is for the rest:
servers that find each other by themselves. A server takes part only when its admin says
so, and shows it with `open` in the `supports` of
[what it publishes of itself](01-servers-and-keys.md).

Two things hold for every server of humpback.network, whatever is added later:

- **No library is ever shared this way.** That is only for named people at paired servers.
- **Nothing an unpaired server says is believed.** So far they only learn that each other
  exists.

## The network key

A server may take part with a key of its own for humpback.network, apart from the one its
paired servers know it by: its **network key**. It shows it as `network` in
[what it publishes of itself](01-servers-and-keys.md); with no `network` there, its `key`
is its network key. Through a [buoy](12-buoys.md) the network key is the only key a
server shows.

Everything on humpback.network goes by the network key. Requests are signed with it and
addressed to it, and servers are told of and blocked by its id. The records a server
shares ([census](10-census.md), [map](11-map.md), [gigs](06-metadata/4-gigs.md)) are
signed with it, and name it as `from`. Below, "its key" means that key. What paired
servers exchange stays signed with the key they're paired by.

A server that is both paired and met on humpback.network is one server. The reference
server recognises it by its address, the same one it's paired at, and counts it once.

## Addresses

A server of humpback.network is reached either at its own address, `https://…`, or through
a [buoy](12-buoys.md), at a **buoy address**:

```
buoy://buoy.humpback.network/56475aa75463474c0285df5dbf2bcab7
```

that is, `buoy://`, the buoy's host (and port, if not the usual one), `/`, and its network
key id. A request to `<buoy address>/federation/…` goes through that buoy, sealed to that
key, as the path `/federation/…` (page 12). A server that can't reach that buoy can't reach
the server; the reference server reaches servers on the buoy it uses itself.

Which way it's reached is the server's own choice. A server reached through a buoy ties
its network key to nothing. It gives its buoy address where an address goes, leaves out
its name, and doesn't show the network key or `open` in what it publishes at its own
address. It needs no open port, and no address that others can reach. The reference server
takes part through the buoy unless its admin chooses otherwise.

## Meeting

In each [round](08-rounds.md) a server asks two of its neighbours to compare notes:

`POST /federation/open/meet`, [signed](02-signed-requests.md) with its network key,
addressed to the neighbour's network key id, with the body:

```json
{"name": "Anna's music", "address": "https://music.example.org", "key": "<its network key>"}
```

`key` is what counts; `name` and `address` are only what the asking server says of itself.
Through a buoy it leaves `name` out and gives its buoy address. Every other request of
humpback.network carries the same three in its body.

The two need never have met: the request carries the key it is signed with, and a key's
id is made from the key.

The answering server must:

1. answer `404` when it doesn't take part;
2. read the signature as for any request (what is covered, `Humpback-To`, the digest, the
   time), then check it against the key **in the body**, whose id must be the signer's.
   Anything wrong: `401`;
3. answer `429` with `Retry-After` when it has no place left this round
   ([limits](03-limits.md));
4. otherwise answer `200`:

```json
{
  "name": "Ben's music",
  "key_id": "<its key id>",
  "servers": [{"address": "https://third.example", "key_id": "<32 hex>"}]
}
```

`servers` names up to three of its neighbours, chosen at random from those it has itself
reached, never the asker; their addresses may be buoy addresses. `name` is left out by a
server reached through a buoy.

A request is answered once. The answering server keeps the SHA-256 of each answered
request's signature for 20 minutes, and answers the same signature again with `401`. That
still keeps nothing about the asker, since a signature is new with each request. Every
other request of the open network is answered once in the same way.

**The answering server keeps nothing about the asker**, neither its address nor its name. A
server learns of others only from the ones it chose to ask, and from its buoy's
introductions ([Getting in](#getting-in)).

## Taking a server up

When the asking server is told of another server, it takes it as a neighbour only after it
has:

1. checked the address is `https`, with a host and no query, or a buoy address naming
   the key id it was told;
2. fetched `<address>/.well-known/humpback` itself (through the buoy, for a buoy
   address);
3. found there, as its network key, the key whose id it was told, and `open` in
   `supports`.

A server reached through a buoy has no name to show; the reference server shows the first
twelve characters of its key id.

The asking server then meets it in later rounds, like any other neighbour.

## Addresses from strangers

An address learnt from another server is untrusted input. A buoy address is only ever
asked through the buoy it names, never looked up. Any other a server must fetch only:

- over `https`;
- when every address the host name resolves to is on the public internet (not private,
  loopback, link-local, or reserved ranges), connecting to an address it checked, not to a
  second lookup's answer;
- without following redirects;
- with short time limits and a cap on the size of the answer.

Otherwise any server of the network could point another at that server's own home network.

## Neighbours

By the [rounds](08-rounds.md) rules: about eight, with one swapped for a newly heard-of
server about one exchange in ten. One that doesn't answer is left for a round, then two,
then four. After three in a row, it stops being a neighbour. A server may remember more
servers than it has neighbours (the reference server keeps up to 500), to fill places that
come free.

When each server's round falls should differ from server to server. The reference server
takes the first 32 bits of its key id modulo 300 as the second within each five minutes.

## Getting in

A server needs somewhere to start. There are three ways in:

- **Through its buoy.** A server connected to a [buoy](12-buoys.md) asks it to introduce
  servers that take part, whenever it has room for neighbours. Each answer names up to
  three, chosen again every time.
- **Through a paired server** that takes part.
- **At an address its admin enters**, its own or a buoy address.

A server it's introduced to or told of is only a server to try. It becomes a neighbour by
the same rules as any other: found at its address, with its key, saying it takes part.

## Blocking

A server's admin may block another server by its key (by its address too, before it's met:
the key found there is what's blocked; a buoy address names it). A blocked server is treated
like one stopped for its answers ([page 9](09-earned-trust.md)): it isn't a neighbour or
asked anything, what it shared is removed, and its requests are answered `403`, `meet`
included. Unlike a stop, a block
can be undone. A block is the admin's own: it isn't passed on.

## The day's budget

What a server does with the network, asking and answering, may be held to a budget a day.
The reference server counts megabytes, shared and requested together (1,000 a day unless
its admin changes it), and requests, asked and answered together (50,000). With either
spent it asks nobody until the next day (UTC) and answers `429` with `Retry-After` until
then. So that strangers can't spend it all, servers without standing ([page
9](09-earned-trust.md)) may spend only part of it. The reference server answers them `429`
once three quarters of either half is spent. The rest is kept for its own asking, and for
servers with standing.

The answer to a meeting may also carry `doubts`: answers the answering server's own checks
found wrong ([page 9](09-earned-trust.md)). A server that doesn't know a field ignores it.

It may also carry `proofs`: proof that a server lies, from two packs it signed, for the
asker to check for itself ([page 9](09-earned-trust.md#proof)).

It may also carry `you`: how the answering server sees the asker, in one word, from what
it has itself seen of it ([page 9](09-earned-trust.md)):

| `you` | Meaning |
|---|---|
| `new` | None of the asker's answers has been checked there yet, or it isn't known there |
| `checking` | Some have been checked, not enough for standing |
| `standing` | It has standing there |
| `long_standing` | It has had standing there for 90 days or more |
| `doubted` | An answer of its didn't match the source there in the last 14 days |

A server stopped there is answered `403` and told nothing more. The word is the answering
server's own view, and there's no shared ranking. Counts aren't told: a server that knew how
many of its answers were found wrong could stay just short of being stopped. The asking
server may keep the word, to show its admin where it stands.

After a meeting the asking server may ask for signed records: the answering server's own
(its figures, its library's shape, the gigs its people share) and those it passes on
([page 6.5](06-metadata/5-records.md)).

A server leaves by turning it off: `open` goes from `supports`, `meet` answers `404`, and
the server asks nothing of the others. They let it go after three rounds unanswered.
Whether it keeps what it learnt about them is up to its admin. One that means to come back
may keep the list. When it comes back, it tries each server afresh, and checks one it had
let go as it would a server newly told of. The reference server keeps the list until its
admin chooses to forget it.
