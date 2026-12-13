# 7. humpback.network

*In use, for servers finding each other. Nothing else travels between unpaired servers yet.*

Pairing is for servers whose admins know each other. humpback.network is for the rest:
servers that find each other by themselves. A server takes part only when its admin says
so, and says it does with `open` in the `supports` of
[what it publishes of itself](01-servers-and-keys.md).

Two things hold for every server of humpback.network, whatever is added later:

- **No library is ever shared this way.** That is only for named people at paired servers.
- **Nothing an unpaired server says is believed.** So far they only learn that each other
  exists.

## The network key

A server may take part with a key of its own for humpback.network, apart from the one its
paired servers know it by: its **network key**. It shows it as `network` in
[what it publishes of itself](01-servers-and-keys.md); with no `network` there, its `key`
is its network key. Through an [echo](13-echoes.md) the network key is the only key a
server shows.

Everything on humpback.network goes by the network key: requests are signed with it and
addressed to it, servers are told of and blocked by its id, and the records a server gives
([census](10-census.md), [map](11-map.md), [gigs](06-metadata/4-gigs.md)) are signed with
it and name it as `from`. Below, "its key" means that key. What paired servers exchange
stays signed with the key they're paired by.

A server that is both paired and met on humpback.network is the one server: the reference
server takes the one met at the address it's paired at to be it, and counts it once.

## Addresses

A server of humpback.network is reached either at its own address, `https://…`, or through
an [echo](13-echoes.md), at an **echo address**:

```
echo://echo.humpback.network/56475aa75463474c0285df5dbf2bcab7
```

that is, `echo://`, the echo's host (and port, if not the usual one), `/`, and its network
key id. A request to `<echo address>/federation/…` goes through that echo, sealed to that
key, as the path `/federation/…` (page 13). A server that can't reach that echo can't reach
the server; the reference server reaches servers on the echo it uses itself.

Which way it's reached is the server's own choice. Taken through an echo, it ties its
network key to nothing: it gives its echo address where an address goes, no name, and
doesn't show the network key or `open` in what it publishes at its own address. It needs no
address of its own that others can reach, and no port open. The reference server takes part
through the echo unless its admin chooses otherwise.

## Meeting

In each [round](08-rounds.md) a server asks two of its neighbours to compare notes:

`POST /federation/open/meet`, [signed](02-signed-requests.md) with its network key,
addressed to the neighbour's network key id, with the body:

```json
{"name": "Anna's music", "address": "https://music.example.org", "key": "<its network key>"}
```

`key` is what counts; `name` and `address` are only what the asking server says of itself.
Through an echo it leaves `name` out and gives its echo address. Every other request of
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

`servers` names up to three of its neighbours, picked at random from those it has itself
reached, never the asker; their addresses may be echo addresses. `name` is left out by a
server reached through an echo.

No nonce needs keeping for this request: the answer holds nothing that isn't for any
server of the network or for the asker itself, and a server is answered once a round.

**The answering server keeps nothing of the asker.** Not its address, not its name. A
server learns of others only from the ones it chose to ask.

## Taking a server up

A server told of becomes a neighbour only after the asking server has:

1. checked the address is `https`, with a host and no query, or an echo address naming
   the key id it was told;
2. fetched `<address>/.well-known/humpback` itself (through the echo, for an echo
   address);
3. found there, as its network key, the key whose id it was told, and `open` in
   `supports`.

A server reached through an echo has no name to show; the reference server shows the first
twelve characters of its key id, as [names](12-names.md) do.

It then asks it in later rounds like any other neighbour.

## Addresses from strangers

An address learnt from another server is untrusted input. An echo address is only ever
asked through the echo it names, never looked up. Any other a server must fetch only:

- over `https`;
- when every address the host name resolves to is on the public internet (not private,
  loopback, link-local or reserved ranges), connecting to an address it checked, not to a
  second lookup's answer;
- without following redirects;
- with short time limits and a cap on the size of the answer.

Otherwise any server of the network could point another at its own home network.

## Neighbours

By the [rounds](08-rounds.md) rules: about eight, one swapped for a newly heard-of server
about one exchange in ten; one that doesn't answer is left for a round, then two, then
four, and stops being a neighbour after three in a row. A server may remember more servers
than it has neighbours (the reference server keeps up to 500), to fill places that come free.

When each server's round falls should differ from server to server. The reference server
takes the first 32 bits of its key id modulo 300 as the second within each five minutes.

## Getting in

A server needs one address to start from: one its admin gives it, a paired server that
takes part, or a **starting list**. A starting list is a file anyone may publish, at an
https address, listing servers that take part:

```json
{"servers": [{"address": "https://music.example.org", "key_id": "56475aa75463…"}]}
```

`key_id` may be left out; when it's there, a server found at the address with another key
is not taken up. A reader ignores fields it doesn't know, entries whose address it wouldn't
fetch ([Addresses from strangers](#addresses-from-strangers)), and anything past the first
200 servers or 200 kB. It reads the list at most once a day, and only while it has room for
neighbours and nobody else to ask; a server from the list is then taken up like any other
(found at its address, with its key, saying it takes part). Which list a server reads is its
admin's choice. Who publishes one is open; the reference server reads none until its admin
gives an address.

## Blocking

A server's admin may block another server by its key (by its address too, before it's met:
the key found there is what's blocked; an echo address names it). A blocked server is treated as one stopped for its
answers ([page 9](09-earned-trust.md)): it's no neighbour, it's asked nothing, what it gave
is taken out, and its requests are answered `403`, `meet` included. Unlike a stop, a block
can be undone. A block is the admin's own: it isn't passed on.

## The day's budget

What a server does with the network, asking and answering, may be held to a budget a day.
The reference server counts megabytes, given and taken together (1,000 a day unless its
admin changes it), and requests, asked and answered together (50,000). With either spent
it asks nobody until the next day (UTC) and answers `429` with `Retry-After` until then.
So that strangers can't spend it all, servers without standing ([page 9](09-earned-trust.md))
may spend only part of it: the reference server answers them `429` once three quarters of
either half is spent, keeping the rest for its own asking and for servers with standing.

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
| `long_standing` | It has had standing there for ninety days or more |
| `doubted` | An answer of its didn't match the source there in the last fourteen days |

A server stopped there is answered `403` and told nothing more. The word is the answering
server's own view; there is no rank for all. Counts aren't told: a server that knew how
many of its answers were found wrong could stay just short of being stopped. The asking
server may keep the word, to show its admin where it stands.

After a meeting the asking server may ask for signed records: the answering server's own
(its figures, its library's shape, the gigs its people share) and those it passes on
([page 6.5](06-metadata/5-records.md)).

Leaving is turning it off: `open` goes from `supports`, `meet` answers `404`, and the
server asks nothing of the others. They let it go after three rounds unanswered. Whether
it keeps what it learnt of them is its own business: one that means to come back may keep
the list and, when it does, try each server afresh (checking it as it would a server newly
told of, if it had been let go). The reference server keeps the list until its admin
chooses to forget it.
