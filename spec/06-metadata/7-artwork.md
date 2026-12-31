# 6.7. Album covers

*Written; not yet in use between servers.*

An album's cover is the only metadata servers send each other as a picture, not as a fact
or an id. A cover goes only **between paired servers** ([page 4](../04-pairing.md)), in
signed requests ([page 2](../02-signed-requests.md)), straight from one to the other:
never through a buoy ([page 12](../12-buoys.md)), never passed on, and never to a server
it isn't paired with.

A cover isn't a fact either, so nothing is agreed on. A server says which covers its
people chose for its albums; a paired server uses them to fill its own gaps, and offers
the rest to its people as one more place to choose from.

Only covers chosen from a **cover source** travel: the Cover Art Archive, Deezer, iTunes,
Tidal, or fanart.tv. They're pictures anyone could fetch from that source again. Covers a
person uploaded or found elsewhere, covers read from the music files, and covers that
came from another server stay on the server they're on.

Each side has a switch for each pairing, as for the analysis
([page 6.1](1-analysis.md#between-paired-servers)): shared until the admin turns it off,
requested once the admin turns it on.

## What's said

A key names an album by its release's MusicBrainz ID: `covers/<release id>`. Its value
says which cover the server shows for it:

```json
{ "picture": "3f786850e387550fdab836ed7e6dc881de23001b", "width": 1400, "height": 1400,
  "source": "deezer" }
```

| Field | What |
|---|---|
| `picture` | The picture's id on that server: 40 lowercase hex digits. Only a name to ask for it by: it says nothing about the picture's bytes |
| `width`, `height` | The picture's size in pixels as it was chosen, 1 to 20,000 each |
| `source` | Where it was chosen from: `coverartarchive`, `deezer`, `itunes`, `tidal`, or `fanart` |

Every field is there; a value with any of them missing or out of bounds is nothing.

A server says only the covers chosen on it from a source, for albums it has a MusicBrainz
ID for, and only while that cover is the one it shows.

## Asking

```
GET /federation/artwork/summary[?known=<version>]
```

A summary of the albums the server has a cover to share for, made as metadata's is
([page 6](../06-metadata.md#the-summary)), over the keys above:

```json
{ "version": "<64 hex>", "same": false, "count": 1840, "hashes": 7, "bits": "<base64>" }
```

Sent back as `known` when nothing has changed, the answer is `{"version": …, "same":
true}`. A server that shares nothing with the asker answers with `"count": 0`.

```
POST /federation/artwork
```

with `{"keys": [up to 1,000 keys]}`. The answer is a pack, signed over
`humpback-artwork:` and the text:

```json
{ "pack": "<the pack's text>", "signature": "<base64>" }
```

The text is `{"from": "<its key id>", "made": "<time>", "items": [["covers/<id>", {…}],
…]}`, compact JSON with sorted keys: the keys asked for that it has a cover for. 403 when
it shares nothing with the asker. An example is in `examples/vectors.json`
(`artwork_pack`).

```
GET /federation/artwork/picture/<picture>
```

The picture itself, as a JPEG, by the id a pack named. 404 when the server doesn't share
that cover with the asker now, when the picture is bigger than **5 MB**, or when it has
already sent the asker **500** pictures that day (UTC). The asker reads at most 5 MB and
drops anything that isn't a picture.

## Requesting

- **Requesting**: every hour at most, the albums the asker has that the summary may hold.
  Keys in a bucket that the server had nothing for aren't asked for again for a week,
  unless the summary changes. What the server no longer says is let go.
- A picture is fetched only when it's used: for one of the asker's gaps, below, or when
  one of its people chooses it.

## Using it

A cover is used where the asker has a **gap**:

- an album with **no cover**, or one that can't be read;
- an album whose cover, as measured, is **under its low-resolution limit** on its shorter
  side, which the server's people choose. The reference server's choices are 600, 1,000,
  and 1,500 pixels, 600 until someone chooses; with several owners, the highest any of
  them chose.

The paired server's cover fills a gap only when it's **bigger** on its shorter side than
the cover there, and from the biggest one offered. It's then kept as if chosen there, and
noted as from that server. A cover that a person has marked as fine is never replaced,
and one not measured yet waits until it is. The reference server fills at most 200
albums an hour.

Everywhere else, a paired server's cover is offered to the server's people as one more
source, under the paired server's name. It's also counted when the server looks for the
best match: the biggest cover of that very album, at least 1,000 pixels square.

**Removed** when the admin turns off requesting, or the pairing ends: what the server said
goes. Covers already on albums stay, like any cover chosen there.
