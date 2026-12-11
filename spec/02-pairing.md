# 2. Pairing

*In use.*

Two servers know each other because their admins paired them. Pairing shares nothing by
itself; everything else is switched on separately.

## The invite link

An admin makes a link on their server and sends it however they like:

```
<address>/pair/<token>.<key id>
```

- `token`: 20 to 80 characters of `A-Z a-z 0-9 _ -`, random, good once, for seven days. The
  inviting server keeps only its SHA-256.
- `key id`: the inviting server's key id.

The link travels outside the network, and it names the inviter's key. So the first contact
can't be answered by someone in the middle.

## Using a link

The other server's admin pastes the link in. That server then:

1. Fetches `<address>/.well-known/humpback` and reads the key.
2. **Stops unless that key's id is the one in the link.**
3. Posts to `<address>/federation/pair`, [signed](03-signed-requests.md) with its own key
   and addressed to the inviter's key id:

   ```json
   {"token": "<token>", "name": "Ben's music", "address": "https://ben.example", "key": "<its public key>"}
   ```

The inviting server:

1. Reads the signature as for any request, and checks it against the key *in the body*
   (the signer's key id must be that key's id).
2. Refuses if the key is its own.
3. Uses up the token: one that is unknown, used or expired is refused with `403`.
4. Keeps the other server's name, address and key, and answers `200`:

   ```json
   {"name": "Anna's music", "key_id": "<its key id>"}
   ```

Both servers now hold each other's key. A malformed request is answered `400`.

## Saying hello

`GET /federation/hello`, signed. Answers whether the pairing still stands:

```json
{"name": "Anna's music", "you": "Ben's music", "person": "ben", "may": ["library"]}
```

`person` and `may` are filled in when the request is on a person's behalf: what that
person may do here.

## Ending a pairing

Ending is deleting the other server's key. From that moment nothing it signs is believed.

The server ending it tells the other with a signed `DELETE /federation/pairing` (answered
`204`), which ends it there too. If the other can't be reached, it finds out at its next
request, which is refused.

## Changing a key

A server may replace its key. The old key signs the new one:

```
proof = sign(old private key, "humpback-key:" + new public key bytes)
```

- It tells each paired server: `POST /federation/key`, signed **with the old key**, body
  `{"key": "<new public key>", "proof": "<proof>"}`. Answered `204`, or `400` when the
  proof isn't the known key's.
- It publishes the proof in `/.well-known/humpback` as
  `"previous": {"key_id": "<old key id>", "proof": "<proof>"}`.

A paired server that missed the announcement and finds its requests refused reads
`/.well-known/humpback`; if `previous.key_id` is the key it knows and the proof checks out,
it takes the new key. Two changes missed in a row can't be followed: pair again.
