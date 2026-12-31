# 10. The network's figures

*In use, as each server's own view, with records passed on. A public page fed by an
observer is still to come.*

The figures say how many servers take part, and how many different tracks, albums, and
artists they hold between them. They're counted without any central service.

## A record each

A server of [humpback.network](07-humpback-network.md) that is willing to be counted makes a
record of itself about once an hour:

```json
{
  "from": "<its key id>",
  "key": "<its public key>",
  "made": "2026-12-11T20:00:00+00:00",
  "version": "1.4.0",
  "counts": { "tracks": 101199, "albums": 7012, "artists": 2533, "answers": 6400 },
  "sketches": { "tracks": "<base64>", "albums": "<base64>", "artists": "<base64>" }
}
```

| Field | Meaning |
|---|---|
| `from` | The server's key id |
| `key` | Its public key, base64: the key `from` is made from ([page 1](01-servers-and-keys.md)). So a server that has never met it can check the record. Records made before it was added leave it out |
| `made` | When the record was made. Not in the future |
| `version` | What the server runs, as it says: free text, 40 characters at most |
| `counts` | Its library's tracks, albums, and artists, and `answers`: what it has looked up at sources itself |
| `sketches` | One for each of tracks, albums, and artists (below) |
| `analysis` | Left out, or what sound analysis the server has to share: its version, its models, and how many recordings ([page 6.1](06-metadata/1-analysis.md)) |

The record is JSON text, signed like a pack ([page 6](06-metadata.md)) but over
`humpback-census:` followed by the text. It carries counts and sketches only, with no
name, no address, and nothing about what the library holds.

## Sketches

Adding up every server's track count could count one track 1,000 times. A sketch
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

## Sharing and requesting

A server shares its record with servers that meet it, and they pass it on as it was signed
([page 6.5](06-metadata/5-records.md)), as kind `census`.

A server keeps a record when it reads as a record and the signature is by the server named
in `from`. For a server it knows, that's checked with the key it knows that server by. For
a server it has never met, it's checked with the record's own `key`, which must be the one
`from` is made from. It keeps one record a server, the newest. A record of a server never
met is accepted only from a server with standing ([below](#vouched-for)), and accepting it
doesn't make that server one to meet or ask.

A server that would rather not be counted leaves `census` out. Nothing else changes.

## Adding up

A record is a server's word about itself, and a sketch can be made up to look like a
million tracks. So a server adds up its own record and those of servers that have
**earned standing with it** ([page 9](09-earned-trust.md)); records older than 30
days aren't counted. A burst of new servers counts for nothing, as with metadata.

### Vouched for

A server passes on only its own records and those of servers with standing with it ([page
6.5](06-metadata/5-records.md)), so a server with standing that lists a record **vouches**
for it. Some records are of servers the counting server hasn't checked itself, whether it
knows them or has never met them. Such a record is counted once **three servers with
standing with it, on unrelated networks** ([page 9](09-earned-trust.md)), have each listed
it within the last 30 days. That's the same rule as for agreeing on an answer. A server
stopped here isn't counted, whoever vouches for it, and a vouch counts only while the
server that shared it has standing.

The figures are *as seen from one server*: two servers may show somewhat different
totals, and one that has just joined sees itself and how many records are waiting. A
server showing them should say so.

## Between paired servers

*Written; not yet in use between servers.*

Paired servers ([page 4](04-pairing.md)) share their records with each other too, in signed
requests ([page 2](02-signed-requests.md)), whether or not they take part in
humpback.network. Each side has a switch for each pairing, as for the analysis
([page 6.1](06-metadata/1-analysis.md#between-paired-servers)): shared until the admin turns it off,
requested once the admin turns it on. The same request returns the record of the library's
shape ([page 11](11-map.md#between-paired-servers)).

```
GET /federation/figures
```

The answer holds the server's own records, exactly as made for humpback.network
([above](#a-record-each), and [page 11](11-map.md#a-servers-record)), each with its
signature:

```json
{
  "census": { "record": "<the record's text>", "signature": "<base64>" },
  "map": { "record": "<the record's text>", "signature": "<base64>" }
}
```

Either is `null` when the server has none, or when its admin lets none go out: not
counted, or not sharing the library's shape. 403 when it shares nothing with the asker. The
request names nothing.

- **Requesting**: every hour at most. Each record is read as above, signed with the paired
  server's own key and named `from` it, and kept when it's newer than the one held. One
  the server no longer shares goes.
- **Adding up**: a paired server's record is counted beside this server's own and those
  of servers with standing, as soon as it's requested: the admin chose to request it. Records
  older than 30 days aren't counted. A server that is both paired and met on
  humpback.network counts once ([the network key](07-humpback-network.md#the-network-key)).
- **Let go** when the admin turns off requesting, or the pairing ends.
- Never passed on from there.

A server off humpback.network shows its own figures and its paired servers': the same
figures, as seen from fewer servers.

## Still to come

- An observer that takes part and feeds a public page.
