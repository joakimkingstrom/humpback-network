# 8. The open network

*In use, for servers finding each other. Nothing else travels between unpaired servers yet.*

Pairing is for servers whose admins know each other. The open network is for the rest:
servers that find each other by themselves. A server takes part only when its admin says
so, and says it does with `open` in the `supports` of
[what it publishes of itself](01-servers-and-keys.md).

Two things hold for every server of the open network, whatever is added later:

- **No library is ever shared this way.** That is only for named people at paired servers.
- **Nothing an unpaired server says is believed.** So far they only learn that each other
  exists.

## Meeting

In each [round](06-rounds.md) a server asks two of its neighbours to compare notes:

`POST /federation/open/meet`, [signed](03-signed-requests.md) with its own key, addressed
to the neighbour's key id, with the body:

```json
{"name": "Anna's music", "address": "https://music.example.org", "key": "<its public key>"}
```

The two need never have met: the request carries the key it is signed with, and a key's
id is made from the key.

The answering server must:

1. answer `404` when it doesn't take part;
2. read the signature as for any request (what is covered, `Humpback-To`, the digest, the
   time), then check it against the key **in the body**, whose id must be the signer's.
   Anything wrong: `401`;
3. answer `429` with `Retry-After` when it has no place left this round
   ([limits](04-limits.md));
4. otherwise answer `200`:

```json
{
  "name": "Ben's music",
  "key_id": "<its key id>",
  "servers": [{"address": "https://third.example", "key_id": "<32 hex>"}]
}
```

`servers` names up to three of its neighbours, picked at random from those it has itself
reached, never the asker.

No nonce needs keeping for this request: the answer holds nothing that isn't for any
server of the network, and a server is answered once a round.

**The answering server keeps nothing of the asker.** Not its address, not its name. A
server learns of others only from the ones it chose to ask.

## Taking a server up

A server told of becomes a neighbour only after the asking server has:

1. checked the address is `https`, with a host and no query;
2. fetched `<address>/.well-known/humpback` itself;
3. found there the key whose id it was told, and `open` in `supports`.

It then asks it in later rounds like any other neighbour.

## Addresses from strangers

An address learnt from another server is untrusted input. A server must fetch it only:

- over `https`;
- when every address the host name resolves to is on the public internet (not private,
  loopback, link-local or reserved ranges), connecting to an address it checked, not to a
  second lookup's answer;
- without following redirects;
- with short time limits and a cap on the size of the answer.

Otherwise any server of the network could point another at its own home network.

## Neighbours

By the [rounds](06-rounds.md) rules: about eight, one swapped for a newly heard-of server
about one exchange in ten; one that doesn't answer is left for a round, then two, then
four, and stops being a neighbour after three in a row. A server may remember more servers
than it has neighbours (Humpback keeps up to 500), to fill places that come free.

When each server's round falls should differ from server to server. Humpback takes the
first 32 bits of its key id modulo 300 as the second within each five minutes.

## Getting in

A server needs one address to start from: one its admin gives it, or a paired server that
takes part. A published list to start from is planned.

The answer to a meeting may also carry `doubts`: answers the answering server's own checks
found wrong ([page 9](09-earned-trust.md)). A server that doesn't know a field ignores it.

After a meeting the asking server may ask for signed records: the answering server's own
(its figures, its library's shape, the gigs its people share) and those it passes on
([page 14](14-records.md)).

Leaving is turning it off: `open` goes from `supports`, `meet` answers `404`, and the
server asks nothing of the others. They let it go after three rounds unanswered. Whether
it keeps what it learnt of them is its own business: one that means to come back may keep
the list and, when it does, try each server afresh (checking it as it would a server newly
told of, if it had been let go). The reference server keeps the list until its admin
chooses to forget it.
