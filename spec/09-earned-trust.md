# 9. Earned trust

*In use. Catching a server that tells different servers different things is still to come.*

A server of the [open network](08-open-network.md) is believed about nothing. This page is
how one comes to have **standing**: by giving answers that keep turning out to be what the
source says, over weeks. Standing is each server's own judgement of another, made from its
own checks. It is never passed on and never taken on anyone's word.

## Buckets

Every claim key ([page 5](05-metadata.md)) is in one of 256 buckets: the first byte of the
SHA-256 of the key's text.

```
bucket("country/a74b1b7f-71a5-4011-9441-d0b5e4122711") = sha256(key)[0]
```

Servers of the open network ask each other for whole buckets, never for single keys. A
server asks for a bucket because it wants something in it, but doesn't say what: a bucket
of a large library holds hundreds of answers, so the asking shows little of what the
asking server has. (Summaries of what a server holds go to paired servers only.)

## Asking for a bucket

```
POST /federation/open/claims
```

Signed like a meeting ([page 8](08-open-network.md)): with the asking server's key, which
it sends in the body, and no nonce.

```json
{
  "name": "Anna's music",
  "address": "https://music.example.org",
  "key": "<the asking server's public key, base64>",
  "bucket": 113,
  "after": "country/5b11f4ce-a62d-471e-81fc-a69a8278c7da"
}
```

`bucket` is 0 to 255. `after` is left out for a bucket's first page.

The answer is a pack ([page 5](05-metadata.md)), signed by the answering server, of what
it **fetched from the source itself** in that bucket: never what another server gave it.
Claims are in the order of their keys, all after `after`, 200 at most. `next` is the key
to send as `after` for the following page, or `null` when there is no more.

```json
{ "pack": "<the pack's text>", "signature": "<base64>", "next": null }
```

| Answer | When |
|---|---|
| `200` | The page |
| `400` | Not a bucket |
| `401` | Not signed as it should be |
| `403` | The answering server has stopped the asking one (below) |
| `404` | The server isn't taking part |
| `429` with `Retry-After` | No place this round |

**Places.** A bucket's pages asked in the round of a meeting are part of that exchange:
up to two pages follow a meeting without taking another place. A server that hasn't met
this round takes a place for its first page, by the same rules as a meeting.

The asking server must refuse a page when the signature isn't the answering server's, the
pack's `from` isn't its key id, a claim is from another bucket, out of order or not after
`after`, or a claim's `asked` isn't the address its kind has.

## What the asking server does with it

- **Keeps only what it wants:** answers to keys it would otherwise ask the source about.
  The rest of the page is dropped.
- **Keeps it apart.** These answers are used for nothing. The reference server keeps the
  answers of five servers at most for one key.
- **Asks again rarely:** the same bucket of the same server once a week at most.
- **Judges for free where it can:** when its own lookups reach a key first, the answers it
  holds for that key are judged by what it found, with no extra request.

## Checks

A few of each server's answers a day (three, in the reference server) are asked of the
source as well. What the source says becomes the checking server's own answer: it was
going to ask anyway, so a check costs nothing extra. Every server's answer to that key is
then judged by it, by the rules for a match on [page 5](05-metadata.md), and let go.

## Standing

A server has standing with another once:

- fifty of its answers have matched the source (*same*, not *near*: [page 5](05-metadata.md)),
- the first of them at least twenty-one days ago,
- and it hasn't been stopped.

These are the reference server's figures; a server may ask for more. They make standing
cost weeks and real lookups, so a thousand new servers have none between them.

## Stopping

An answer that is only *near* (a spelling, an accent, a date's exactness) is never held
against a server. One that doesn't match at all may still be an honest edit at the source
since. A run of them isn't: at three mismatches that are more than a tenth of what was checked, the server is
**stopped**:

- what it gave is taken out;
- it is no neighbour, and isn't taken up again when another server tells of it;
- nothing more is asked of it, and its requests for buckets get `403`;
- the signed packs holding the mismatches are kept. A pack is signed by its maker, so it
  is evidence anyone can check.

Being stopped by one server says nothing to the others: each judges by its own checks.

## Agreement

An answer may be used without the server asking the source itself when **three servers
with standing give it alike, from unrelated networks**:

- *alike*: the answers are the *same* as each other by [page 5](05-metadata.md), not
  merely *near*;
- *unrelated networks*: the servers' addresses resolve into different ranges, a /16 for
  IPv4 and a /32 for IPv6. A thousand servers at one hosting company count as one. A
  server whose address can't be resolved doesn't count.

Three is the reference server's figure; a server may ask for more, never fewer than two.

What a server does with an agreed answer is its own business. The reference server is
cautious with it:

- it is only ever for what an album's tags hold (genres, dates, labels, release types),
  never for titles;
- it is offered to the admin for review unless the admin chooses to have blanks filled
  with it, and it never replaces what is there;
- the agreeing servers' answers stay subject to the daily checks, so an agreed answer
  that is wrong is found like any other and counts against each server that gave it;
- the source's own answer takes its place the moment the server has it;
- when a server that agreed loses its standing or is stopped, the agreement is worked
  out again without it.

## Still to come

- **Different stories:** servers passing on the hashes of the packs they got, so one that
  tells different servers different things is caught by its own signatures.
