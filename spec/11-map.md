# 11. The network's map

*In use, as each server's own view. Asking what would fill a gap, and making a new world
from the network's records, are still to come.*

The map shows which kinds of music the network has a lot of, and which of those one library
has little of. It's worked out from sound, and nobody says what is in their library.

Servers share **counts, never tracks**: each says what share of its albums falls in each
part of a map every server has. A gap is worked out at home.

## The world

One small file every server has, [`world/world-1.json`](../world/world-1.json). It holds a
way to shrink a track's numbers, and 1,024 **cells**: places in the space of sound.

The numbers are a track's CLAP embedding for the whole track, from the model named in the
file (`laion/clap-htsat-unfused`, Apache 2.0): 512 numbers, the mean of the model's
embeddings of each ten seconds.

| Field | What |
|---|---|
| `format` | `1` |
| `model` | The model the numbers come from. Numbers from another model can't be placed |
| `dims`, `cells` | `64` and `1024` |
| `mean` | 512 16-bit floats: what to subtract |
| `axes` | 64 × 512 16-bit floats: the directions to keep |
| `low`, `high` | 64 32-bit floats each: the range of each direction |
| `centres` | 1,024 × 64 bytes: each cell's centre |
| `where` | 1,024 × 2 unsigned 16-bit numbers: where the cell sits on the map, across and down |
| `names` | 1,024 strings: the narrow genres found in the cell |
| `regions`, `region_names` | A byte for each cell, and the regions' names: cells grouped, so a map can be zoomed |
| `made_from` | How many servers' and tracks' analysis it was made from. Informational |

Arrays are base64 of little-endian numbers, row after row.

**A world's id** is the first 16 hex characters of the SHA-256 of the file's text (without
the newline at its end). Shapes measured in different worlds can't be compared.

## Placing a track

1. Scale the track's 512 numbers to length 1.
2. Subtract `mean`, and multiply by `axes`: 64 numbers.
3. For each, `round((value - low) / (high - low) * 255)`, kept between 0 and 255.
4. The track's cell is the one whose centre is nearest (the smallest sum of squared
   differences; the lower cell number when two are equally near).

## A server's record

Once a day at most, a server that takes part in [humpback.network](07-humpback-network.md)
may make a record of its library's shape and sign it:

```json
{
  "albums": 7412,
  "from": "56475aa75463474c0285df5dbf2bcab7",
  "made": "2026-12-11T21:00:00+00:00",
  "shares": "AAAxAAAA…",
  "world": "f7db56be413ce4af"
}
```

- **`shares`** is one unsigned 16-bit number a cell, base64. They add up to exactly 65,535.
- **An album counts once.** Each of an album's tracks carries an equal part of it, to the
  cell the track falls in; a track with no album counts as one. A 40-track box set
  weighs the same as a single.
- **`albums`** is how many albums were counted. A library with fewer than 50 makes no
  record: its shape would say too much about what is in it.
- The record is JSON with sorted keys and no spaces. The signature is Ed25519, by the
  server's key, over `humpback-map:` followed by the record's bytes.

It is shared with servers that meet this one and passed on by them as it was signed
([page 6.5](06-metadata/5-records.md)), as kind `map`. A server whose admin has said no shares none.

A reader must refuse a record that isn't signed by the server named in `from`, whose shares
don't add up, that says fewer than 50 albums, or whose time has no time zone or is more
than five minutes ahead.

## The world's share of a cell

**The middle value** (the median) of that cell's share across the records a server holds
from servers with [standing](09-earned-trust.md) there, of the same world, no older than
30 days. It's the middle value and not the sum, so that:

- a few servers can't make a cell look full, whatever they say about themselves;
- a library of a million albums weighs the same as one of 1,000.

A server keeps at most 1,000 records. That many give the world's shares as well as
all of them would, so what a server holds doesn't grow with the network.

Fewer than three records make no world to compare with.

## Gaps

A cell is a gap for a library when the world's share of it is at least twice the library's
and at least half of what an even spread would give a cell. Which gaps a library has is
worked out on its own server, and nothing about it is sent.

## Between paired servers

*Written; not yet in use between servers.*

A paired server's record of its library's shape comes in the same request as its census
record ([page 10](10-census.md#between-paired-servers)), with the same switches. It's read
and refused as [above](#a-servers-record), kept when it's newer than the one held, let go
when the admin turns off requesting or the pairing ends, and never passed on from there.

Once requested, it is one of the records the world's share of a cell is the middle value of,
beside those of servers with standing: the admin chose to request it. A server that is both
paired and met on humpback.network counts once. Fewer than three records still make no
world, so a server off humpback.network shows gaps once three paired servers have shared
their shapes.

## What a record tells

A record tells which kinds of music a library has a lot of, to about a thousandth of the
map. It doesn't tell which albums, artists, or tracks it has, or how many tracks. It is as
public as the census record: any server of the network may come to hold it.

## Still to come

- **What would fill a gap.** Asked only when somebody wants to know: "what do you have in
  cell 417?", answered with a few albums' ids by servers whose admins allow it.
- **A world that learns.** The first world was made from one library, so it has many cells
  where that library has much and few elsewhere. A later one is to be made from the
  network's records: crowded cells split, empty ones merged. Each server then places its
  tracks again and makes a new record.
- **Names.** The cells' names come from one library's style tags; a later world should
  name them from the sources' genres.
