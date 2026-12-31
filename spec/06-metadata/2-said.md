# 6.2. Similar artists, styles, and moods

Some of what's known about music has no source that can be asked again: which artists
are like an artist, and the styles and moods of an artist or an album. A server has them
from wherever its library came from, or not at all. There is nothing to check another
server's word against.

So these travel by **agreement**: servers say what they have, and a name is used only
where several servers with standing say it. "Similar" and "melancholy" are opinions, and
agreement only shows that several libraries hold the same one.

## What's said

A key names a kind and a MusicBrainz ID; its value is a list of names.

| Key | About | Value |
|---|---|---|
| `similar/<artist id>` | An artist | Names of similar artists, the most alike first |
| `styles/<artist or release id>` | An artist or an album | Style names |
| `moods/<artist or release id>` | An artist or an album | Mood names |

At most 40 names a key, 120 characters a name. Names are compared with case and spacing
set aside.

## Asking

```
POST /federation/open/said
```

signed like a meeting, with the asker's key in the body (`key`) and a `bucket` (0 to
255): the first byte of the SHA-256 of the key's text. One of these follows a meeting
without taking another place in the round ([limits](../03-limits.md)); what's shared counts
against the day's budget. A server that says nothing answers 404.

```json
{ "items": [["similar/<id>", ["Thom Yorke", "Blur"]], ["styles/<id>", ["Art Rock"]], …] }
```

Everything the server says in that bucket, at most 1,000 keys. The request names no
artist or album, so nothing in it says what the asker holds.

A server shares **only its own word**: what its library came with. What it filled in from
other servers' agreement is never passed on, so an agreement can't feed itself.

## Requesting

- Only of a server with standing ([page 9](../09-earned-trust.md)).
- One bucket of one server once a week at most, the buckets with most use first.
- The asker keeps only keys it has a use for: its artists and albums that have none of
  that kind of their own. It keeps at most eight servers' word for each key.
- What a server no longer says in a bucket is let go.

## Agreeing

A name counts for a key when servers with standing on **three unrelated networks** say
it (networks as on [page 9](../09-earned-trust.md)). Each name is counted by itself: three
servers that share two of their five similar artists agree on those two. The agreed
names are ordered by how many networks say them, then by where they stand in the lists.
A name is spelt the way most of those servers spell it.

## Using it

An artist or album that has none of a kind gets the agreed names. It is kept up as the
agreement changes, and marked as filled from the network. What a library came with, or a
person put there, is never changed. When what's agreed falls away (a server is stopped),
what was filled stays as it is.

## How popular a track is

Music files don't say how many listeners a track has, so counts of listeners travel the
same way. The numbers move, though, and servers got theirs at different times, so they're
agreed **with a margin**.

There are two counts. They can't be compared, so they're never mixed:

| In the answer | What it counts |
|---|---|
| `items` | Listeners as a library got them from wherever it came from |
| `listenbrainz` | Listeners on ListenBrainz, from servers that asked it themselves |

ListenBrainz's data is in the public domain, so it can be passed on. **What a server asked
another source for itself is never shared** where that source's terms don't allow it,
whether by itself or combined with other numbers: a combined number is derived from it, and
can give it away.

```
POST /federation/open/popularity
```

signed and limited as above, with a `bucket`: the first byte of the SHA-256 of the
recording's MusicBrainz ID. One follows a meeting.

```json
{
  "items": [["<recording id>", 184200], …],
  "listenbrainz": [["<recording id>", 2310], …]
}
```

At most 5,000 of each a bucket; only the server's own numbers, never one it received from
the network. A server may leave `listenbrainz` out, and one that doesn't know it ignores
it. Both are requested as above (servers with standing, a bucket a week, eight servers a
recording and kind of number, only recordings the asker has no such number for).

**Agreeing**, for each kind by itself: each network's value is the middle of what its
servers say. With the middle of those as the reference, the networks within a factor of
two of it agree; when they are three or more, the number used is the middle of theirs. A
server far off isn't counted, and can't move the result.

## Between paired servers

*Written; not yet in use between servers.*

Paired servers ([page 4](../04-pairing.md)) share the same with each other: similar artists,
styles, moods, and popularity, in signed requests ([page 2](../02-signed-requests.md)).
Between them, one server's word is enough, because an admin chose to accept it.
Each side has a switch for each pairing, as for the analysis
([page 6.1](1-analysis.md#between-paired-servers)): shared until the admin turns it off,
requested once the admin turns it on.

```
GET /federation/said/summary[?known=<version>]
```

A summary of the keys the server has its own word for, made as metadata's is
([page 6](../06-metadata.md#the-summary)). Keys are as above, and `popularity/<recording id>`
and `listenbrainz/<recording id>` for a recording's two numbers:

```json
{ "version": "<64 hex>", "same": false, "count": 5120, "hashes": 7, "bits": "<base64>" }
```

Sent back as `known` when nothing has changed, the answer is `{"version": …, "same":
true}`. A server that shares nothing with the asker answers with `"count": 0`.

```
POST /federation/said
```

with `{"keys": [up to 1,000 keys]}`. The answer is a pack, signed over `humpback-said:`
and the text:

```json
{ "pack": "<the pack's text>", "signature": "<base64>" }
```

The text is `{"from": "<its key id>", "made": "<time>", "items": [["similar/<id>",
["Thom Yorke", "Blur"]], ["popularity/<recording id>", 184200], …]}`: the keys asked for
that it has its own word for, never what it filled in from elsewhere. 403 when it shares
nothing with the asker.

- **Requesting**: every hour at most, the keys the asker has a use for (as above: an artist
  or album with none of a kind, a track with no number) that the summary may hold. Keys
  in a bucket that the server had nothing for aren't asked for again for a week, unless the
  summary changes. Names are read as above, numbers as whole numbers from 0 to 10¹¹.
- **Using it**: only where the library has nothing of its own, and before what
  humpback.network agrees on. Where several paired servers say something, the names most
  of them say come first, then by where they stand in their lists; a number is the middle
  of theirs. It's marked as filled, so it's kept up as they change and never passed on
  as the server's own.
- **Removed** when the admin turns off requesting, or the pairing ends: what it filled goes,
  and is filled again only from what others say.

None of this can be checked, so it never goes further than one step.

## Not yet

- A way to see, for one artist, who said what.
