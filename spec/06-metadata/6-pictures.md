# 6.6. Artist pictures

An artist's page has a wide picture behind its name, often with the artist's logo over
it, and a small round picture shown in lists. People spend time choosing them: which
picture, which part of it shows, which logo, and how a round picture is made from it.

A picture isn't a fact, so there's nothing to agree on or check. Servers say which
pictures their people chose, and the choices are **counted**. The most chosen are the
**popular** ones. A server offers them first when someone chooses, and uses them where
nobody on it has chosen, as its admin decides.

Only pictures anyone can fetch again from the same picture source, by their id, travel.
Today that source is fanart.tv. No picture's bytes travel, only ids: a server fetches the
picture itself, with its own access to the source (album covers between paired servers are
the one exception: [page 6.7](7-artwork.md)). An id that the source doesn't list
for that artist is dropped, so counting can only bring forward one of the source's own
pictures for the artist. Pictures a person uploaded or found elsewhere stay on the server
they were chosen on.

## What's said

A key names an artist by its MusicBrainz ID: `pictures/<artist id>`. Its value says what
the server's people chose for the artist:

```json
{
  "background": { "id": "123456", "view": { "spot": 0.42, "zoom": 1.6, "across": 0.55 } },
  "logo": { "id": "98765" },
  "round": { "id": "98765", "transform": { "fit": true, "zoom": 1.0, "contrast": 1.0,
             "invert": false, "greyscale": false, "white": false, "tint": null,
             "background": "#000000" } }
}
```

| Part | What | Shape |
|---|---|---|
| `background` | The wide picture behind the artist's name | `id`, and `view` when only part of it shows |
| `logo` | The artist's logo over it | `id` |
| `round` | The small round picture, made from one of the artist's logos | `id`, and `transform`: how it was made |

Any of the three may be missing; a value with none of them is nothing.

- **`id`**: the picture's id at the source, 1 to 12 digits.
- **`view`**: which part of the wide picture shows, as fractions of the whole picture,
  so they mean the same on any server for the same picture. `spot` (0 to 1, or null: as
  it is) is how far down, `zoom` (1 to 8) how far in, and `across` (0 to 1) how far
  across the middle is. Missing: the whole picture, as it is.
- **`transform`**: how the round picture was made from the logo. `fit` (whether the logo
  fits into 80% of the square), `zoom` (0.25 to 4, when it doesn't fit), `contrast` (0 to
  3), `invert`, `greyscale`, and `white` (every visible pixel white) are true or false.
  `tint` (a colour multiplied over the result, or null) and `background` (the square's
  colour) are colours as `#rrggbb`. Every field is there, and nothing else: a transform
  with any other field, or a value out of bounds, is nothing.

A server shares **only the choices made on it**: never one it received from other servers,
so a count can't feed itself. A logo a server put on every artist
automatically isn't a person's choice, and isn't said.

## Asking

```
POST /federation/open/pictures
```

signed like a meeting, with the asker's key in the body (`key`) and a `bucket` (0 to
255): the first byte of the SHA-256 of the key's text. One follows a meeting without
taking another place in the round ([limits](../03-limits.md)); what's shared counts against
the day's budget. A server that doesn't share its choices answers 404.

```json
{ "items": [["pictures/<id>", { "logo": { "id": "98765" } }], …] }
```

Everything the server says in that bucket, at most 1,000 keys. The request names no
artist, so nothing in it says what the asker holds.

## Requesting

- Only of a server with standing ([page 9](../09-earned-trust.md)), and never of one it's
  paired with (a paired server counts once, by the pairing, below).
- One bucket of one server once a week at most, the buckets with most of the asker's
  artists first.
- The asker keeps only keys for artists it has, read strictly as above, and at most 50
  servers' choices for each artist.
- What a server no longer says in a bucket is let go.

## Counting

For each artist and part, each server's choice counts once for its picture: the number
of servers that chose a picture is how popular it is. The reference server breaks ties by
the source's own order (on fanart.tv, the most liked first).

- A wide picture's `view` is the **middle** of the views of the servers that chose it:
  each of `spot`, `zoom`, and `across` by itself, `spot` from those that have one. A zoom
  is then cut back to what leaves 1,000 pixels across on the picture as fetched.
- A round picture's `transform` is the one **most** of the servers that chose its logo
  made it with (a tie: the first, as compact JSON with sorted keys).

## Using it

A choice made on a server by one of its people always stays: nothing from elsewhere
replaces it, until a person there lets go of it. Where nobody has chosen, the server's
admin decides what the counts are for:

- **Most popular**: the most chosen picture, shown as most chose to show it. With none
  chosen anywhere, a wide picture or logo is the source's own first; a round picture is
  made only from what servers chose.
- **Random popular**: one of the five most popular, chosen at random and kept until a
  person there has it chosen again (for the artist, or for every artist).
- **Shuffle**: any of the pictures, chosen at random again as often as the admin sets.

The reference server's shuffle chooses a wide picture and a logo from all the source's
pictures for the artist, each visit, or hourly, daily, weekly, or monthly, and a round
picture from every recipe counted, at most hourly. A round picture is made only for an
artist with no picture of its own, in its files or anywhere else.

## Between paired servers

*Written; not yet in use between servers.*

Paired servers ([page 4](../04-pairing.md)) share the same with each other, in signed requests
([page 2](../02-signed-requests.md)), and each counts once, like a server of the open
network. Each side has a switch for each pairing, as for the analysis
([page 6.1](1-analysis.md#between-paired-servers)): shared until the admin turns it off,
requested once the admin turns it on.

```
GET /federation/pictures/summary[?known=<version>]
```

A summary of the artists the server has its people's choices for, made as metadata's is
([page 6](../06-metadata.md#the-summary)), over the keys above:

```json
{ "version": "<64 hex>", "same": false, "count": 812, "hashes": 7, "bits": "<base64>" }
```

Sent back as `known` when nothing has changed, the answer is `{"version": …, "same":
true}`. A server that shares nothing with the asker answers with `"count": 0`.

```
POST /federation/pictures
```

with `{"keys": [up to 1,000 keys]}`. The answer is a pack, signed over
`humpback-pictures:` and the text:

```json
{ "pack": "<the pack's text>", "signature": "<base64>" }
```

The text is `{"from": "<its key id>", "made": "<time>", "items": [["pictures/<id>",
{…}], …]}`, compact JSON with sorted keys: the keys asked for that it has choices for.
403 when it shares nothing with the asker.

- **Requesting**: every hour at most, the artists the asker has that the summary may hold.
  Keys in a bucket that the server had nothing for aren't asked for again for a week,
  unless the summary changes.
- **Removed** when the admin turns off requesting, or the pairing ends: the server's
  choices go, and everything is counted again without them.
