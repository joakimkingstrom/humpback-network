# 10. The network's figures

*In use, as each server's own view. Passing records on, and a public page fed by an
observer, are still to come.*

How many servers take part, and how many different tracks, albums and artists they hold
between them, counted with no centre.

## A record each

A server of [humpback.network](08-humpback-network.md) that is willing to be counted makes a
record of itself about once an hour:

```json
{
  "from": "<its key id>",
  "made": "2026-12-11T20:00:00+00:00",
  "version": "1.4.0",
  "counts": { "tracks": 101199, "albums": 7012, "artists": 2533, "answers": 6400 },
  "sketches": { "tracks": "<base64>", "albums": "<base64>", "artists": "<base64>" }
}
```

| Field | Meaning |
|---|---|
| `from` | The server's key id |
| `made` | When the record was made. Not in the future |
| `version` | What the server runs, as it says: free text, 40 characters at most |
| `counts` | Its library's tracks, albums and artists, and `answers`: what it has looked up at sources itself |
| `sketches` | One for each of tracks, albums and artists (below) |
| `analysis` | Left out, or what sound analysis the server has to give: its version, its models and how many recordings ([page 15](15-analysis.md)) |

The record is JSON text, signed like a pack ([page 5](05-metadata.md)) but over
`humpback-census:` followed by the text. It carries counts and sketches only: no name, no
address, nothing of what the library holds.

## Sketches

Adding up every server's track count would count one track a thousand times. A sketch
lets different things be counted across servers without anyone listing theirs.

A sketch is a HyperLogLog with 1,024 registers, one byte each (so 1,024 bytes, then
base64). For each MusicBrainz ID in the library (recordings for `tracks`, releases for
`albums`, artists for `artists`), as its lower-case text:

1. take the first 8 bytes of the SHA-256 of the text as a 64-bit number, big-endian;
2. the top 10 bits are the register's index;
3. the register is set to the larger of its value and the *rank*: one more than the
   number of leading zero bits in the remaining 54 bits (55 when they are all zero).

Sketches are merged by taking, register by register, the larger value. The estimate from
a merged sketch is the usual HyperLogLog one, with the small-range correction; it is
within a few per cent. A sketch can't be turned back into a list of IDs.

A register above 55 can't come from a hash: a record with one is refused.

## Giving and taking

A server gives its record to servers that meet it, and they pass it on as it was signed
([page 14](14-records.md)), as kind `census`.

A server keeps a record when the signature is by the server named in `from`, whose key
it knows, and it reads as a record. It keeps one record a server, the newest.

A server that would sooner not be counted leaves `census` out. That changes nothing else.

## Adding up

A record is a server's word about itself, and a sketch can be made up to look like a
million tracks. So a server adds up its own record and those of servers that have
**earned standing with it** ([page 9](09-earned-trust.md)); records older than thirty
days aren't counted. A burst of new servers counts for nothing, as with metadata.

The figures are *as seen from one server*: two servers may show somewhat different
totals, and one that has just joined sees itself and how many records are waiting. A
server showing them should say so.

## Still to come

- Passing records on, so every server ends up with every other's. A record is signed, so
  it can be; what's missing is a rule for which servers to count when the counting server has
  met none of them itself.
- An observer that takes part and feeds a public page.
