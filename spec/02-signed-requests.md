# 2. Signed requests

*In use.*

Every request from one server to another is signed with HTTP Message Signatures
([RFC 9421](https://www.rfc-editor.org/rfc/rfc9421)), in one fixed profile. The signature
is in the request, not in TLS, so it survives tunnels and proxies that end TLS first.

Requests go to paths under `/federation`. They carry no cookies.

## Headers

| Header | When | Value |
|---|---|---|
| `Humpback-To` | Always | The receiving server's key id. A request can't be replayed to another server that knows the signer. |
| `Humpback-On-Behalf-Of` | When it is for a person | That person's name on the signing server. |
| `Content-Digest` | When there is a body | `sha-256=:<base64 of the body's SHA-256>:` |
| `Signature-Input` | Always | `hb=<signature params>` |
| `Signature` | Always | `hb=:<base64 signature>:` |

## What is covered

In this order, and exactly these:

```
"@method" "@path" "@query" ["content-digest"] "humpback-to" ["humpback-on-behalf-of"]
```

`content-digest` is covered when, and only when, there is a body.
`humpback-on-behalf-of` is covered when, and only when, the header is present.

## Signature params

```
("@method" "@path" …);created=<unix seconds>;nonce="<nonce>";keyid="<signer's key id>";alg="ed25519";tag="humpback"
```

- `created`: now. The receiver accepts 300 seconds either side.
- `nonce`: 16 to 64 characters of `A-Z a-z 0-9 _ -`, random, never reused.
- The parameters appear in exactly this order.

## The signature base

One line per covered component, then the params line, joined with `\n` and no trailing
newline:

```
"@method": POST
"@path": /federation/claims
"@query": ?
"content-digest": sha-256=:CVZgv20lL+hLyWUVBoQNj8jVF50GpwoFxRjIptnOWec=:
"humpback-to": 24f6ed6acbfe1009c030d7ca567c33ca
"@signature-params": ("@method" "@path" "@query" "content-digest" "humpback-to");created=1796990400;nonce="bm9uY2UtZm9yLXRoZS1leGFtcGxl";keyid="56475aa75463474c0285df5dbf2bcab7";alg="ed25519";tag="humpback"
```

- `@method` is upper case.
- `@path` is the path from `/federation` on (`/federation/claims`). When the receiver's address has a path of its own (`https://example.org/music`), the request goes to `/music/federation/claims` but `/federation/claims` is what is signed.
- `@query` is `?` followed by the query string as sent (`?` alone when there is none).
- Header values are trimmed of surrounding whitespace.

The signature is Ed25519 over those bytes. This example, with its keys, is in
[`examples/vectors.json`](../examples/vectors.json).

## Checking a request

The receiver must refuse a request unless all of these hold:

1. `Signature-Input` and `Signature` use the label `hb` and the params match the form above.
2. The covered components are exactly those this request must cover.
3. `Humpback-To` is the receiver's own key id.
4. With a body: `Content-Digest` is the digest of the body received.
5. `created` is within 300 seconds of now.
6. `keyid` is the key of a server it is paired with, and the signature checks out against
   that key.
7. The nonce hasn't been seen from that server before. (Nonces need keeping for twenty
   minutes.)

Whatever is wrong, the answer is the same `401`, so nothing is given away about which
servers are paired.

Pairing itself is the one exception to step 6: see [pairing](04-pairing.md).

## Answers

Answers are not signed. What must be believed beyond the connection is signed in the body
(see [metadata](06-metadata.md)).
