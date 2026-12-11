# 11. Names

*Written, not yet running. Humpback itself doesn't ask for a name yet.*

A server that can be reached may ask for a name under `humpback.network`, so it has an
address that opens in a browser with https and stays the same when its own address changes.

This is the one thing here that somebody runs for everybody else, so it is kept apart from
the rest: **nothing in the network needs it.** A server is still its key (page 1); a name
is only where to find it. A server with a domain of its own, or behind a tunnel, has no
use for it.

## What a name is

The first twelve characters of the server's key id, under the domain:

```
key id   56475aa75463474c0285df5dbf2bcab7
name     56475aa75463.humpback.network
```

Names aren't chosen. A name made from the key says nothing about whose server it is, which
matters because certificates are logged in public: every name that has a certificate, and
the address it points at, can be read by anyone.

## Asking

Requests go to `https://names.humpback.network` and are signed as on
[page 3](03-signed-requests.md), with two differences:

- `Humpback-To` is the word `names`. The service has no key of its own.
- `Humpback-Key` carries the signer's public key, as base64. The service has never met the
  server, so step 6 of the checking becomes: the key in `Humpback-Key` has the id in
  `keyid`, and the signature checks out against it. The header isn't covered by the
  signature and needn't be.

Nothing is ever signed on behalf of a person.

| Request | Body | What it does |
|---|---|---|
| `PUT /federation/names/mine` | `{"a": …, "aaaa": …}`, or none | Gives the server its name, or changes where it points |
| `GET /federation/names/mine` | | What the server has now |
| `DELETE /federation/names/mine` | | Gives the name up; its records go |
| `PUT /federation/names/mine/proof` | `{"value": …}` | Sets the TXT record a certificate authority asks for |
| `DELETE /federation/names/mine/proof` | `{"value": …}`, or none for all | Removes it |
| `GET /federation/names` | (unsigned) | `{"zone": …, "room": true}`: whether there are names left |

`a` is an IPv4 address and `aaaa` an IPv6 one; `null` removes that record. With no body the
name points at the address the request came from. A name always points somewhere: to have
none, give it up.

Home addresses (`192.168.…`, `10.…`, `fd…`) are allowed on purpose. A name that points
inside the house, with a certificate, is how a server gets https at home.

All but the last answer with what the server has:

```json
{
  "name": "56475aa75463",
  "host": "56475aa75463.humpback.network",
  "a": "203.0.113.7",
  "aaaa": null,
  "proofs": []
}
```

## A certificate

The server gets its own certificate, from Let's Encrypt or any authority that speaks ACME,
by the DNS challenge. The certificate's key is made on the server and never leaves it; the
service can't read anybody's traffic.

1. The server orders a certificate for its `host`.
2. The authority hands it a value to publish. The server sends that value to
   `PUT …/mine/proof`; the service publishes it as the TXT record
   `_acme-challenge.<host>`.
3. The authority looks, and issues the certificate.
4. The server removes the proof.

`value` is 43 characters of `A-Z a-z 0-9 _ -`. A name has at most two proofs at once (an
order needs one; a renewal that overlaps, a second); a third replaces the oldest. A proof
nobody removes is cleared away within a day.

## Refusals

| Status | When |
|---|---|
| `401` | Anything wrong with the signature. Always the same answer |
| `403` | The name was taken back from this key |
| `404` | The server has no name |
| `409` | Another key has a name starting the same way |
| `422` | Not an address a name can point at, or not a proof |
| `429` | Too many new names from the calling address today |
| `502` | The record couldn't be changed just now; try later |
| `503` | Every name there is room for has been given out |

## What the service doesn't do

- **It carries no traffic.** A name points straight at the server. It doesn't get a server
  through a home router; a tunnel does that.
- **It keeps no list for others to read.** Which names exist is not something it answers.
  (The certificate logs do, for names with a certificate.)
- **It isn't an identity.** A person is known by their server's key. If the domain or the
  service is ever lost, pairings, grants and standing are untouched; only the address
  needs replacing.

## Whoever runs it

The domain's owner answers for what is at its names, so the owner can take a name back:
its records are removed and the same key is refused from then on.

The service is in [`names/`](../names/) in this repository: a small Cloudflare Worker.
