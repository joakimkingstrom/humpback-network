# 1. Servers and keys

*In use.*

## A server's key

Every server has one Ed25519 key pair, made the first time it is needed. The private key
never leaves the server.

- **The public key** is 32 bytes, written as base64.
- **The key's id** is the first 32 hex characters (the first half) of the SHA-256 of those
  32 bytes. A key is always named by its id.

Because the id is made from the key, anything signed by a key proves which key signed it
to anyone who is handed the public key, whether or not they have met the server before.

## A person

A person has one account, on their own server. Elsewhere they are `name@server`. Another
server never makes an account for them: it believes a request is on a person's behalf
because that person's server signed it (see [signed requests](02-signed-requests.md)).

A person's name is 1 to 255 characters with no whitespace, `@`, `"` or `\`.

## What a server says of itself

`GET /.well-known/humpback`, unsigned, answered to anyone:

```json
{
  "humpback": "1.0.0",
  "name": "Anna's music",
  "address": "https://music.example.org",
  "key": "A6EHv/POEL4dcN0Y50vAmWfk1jCbpQ1fHdyGZBJVMbg=",
  "key_id": "56475aa75463474c0285df5dbf2bcab7",
  "previous": null,
  "supports": ["pairing", "hello", "key-change"]
}
```

| Field | Meaning |
|---|---|
| `humpback` | The software's version. Informational. Other software should send its own name and version here as a string. |
| `name` | What the server calls itself, up to 120 characters. |
| `address` | Where it is reached: `http` or `https`, a host, optionally a path, no query. |
| `key` | Its public key. |
| `key_id` | That key's id. |
| `previous` | `null`, or `{"key_id": …, "proof": …}` after a key change (see [pairing](04-pairing.md#changing-a-key)). |
| `supports` | What it can do. A reader must ignore names it doesn't know. `open` means it takes part in [humpback.network](07-humpback-network.md). |
| `network` | Only while it takes part in humpback.network at this address (not through an echo), and optional then: `{"key": …, "key_id": …}`, the key it takes part with there (its [network key](07-humpback-network.md#the-network-key)). |

A reader must check that `key` is 32 bytes and that `key_id` is that key's id, and the same
of `network` when it's there.

## Reaching each other

At least one of two servers needs an address the other can reach. A server with no address
of its own can still pair with one that has, by using that server's invite link; the
server with the address never has to call back for pairing to work.
