# 6.3. Biographies, reviews, and ratings

What's written about an artist or an album comes from a source that can be asked, such
as Wikipedia. Asking takes several requests (from the MusicBrainz ID to the page, then
the page), and the sources want requests to come slowly. So servers pass on the texts they
fetched themselves.

A text is long and anybody could have written it, so it's treated more carefully than a
release answer. It's **used only where several servers with standing share the very same
one**, and then **checked against the source**.

## What's listed

A key names an artist or an album by MusicBrainz ID: `artist/<artist id>` or
`album/<release or release group id>`. For a key and a source a server lists:

| Field | |
|---|---|
| source | Where the text is from: `wikipedia`, `lastfm`, `discogs`, or `critiquebrainz` |
| language | `en` so far |
| revision | The revision of the source's page the text was taken from, as the source gives it; empty where it gives none |
| hash | SHA-256, in hex, of the page's address, a line feed, and the text, as UTF-8 |
| length | Characters in the text, 20,000 at most |

What each source's text is, its address, its revision, and its licence:

| Source | About | Text | Address | Revision | Licence |
|---|---|---|---|---|---|
| `wikipedia` | Artists, albums | The article's lead section as plain text (the API's `extracts` with `exintro` and `explaintext`), white space trimmed at the ends | `https://en.wikipedia.org/wiki/…` | The page's revision number | CC BY-SA 4.0 |
| `lastfm` | Artists, albums | The biography or album text, up to the link back to Last.fm, as plain text | `https://www.last.fm/music/…/+wiki` | Its `published` date, as given | CC BY-SA |
| `discogs` | Artists | The profile without its markup | `https://www.discogs.com/artist/<n>` | None | CC0 |
| `critiquebrainz` | Albums | The most popular English review | `https://critiquebrainz.org/review/<id>` | Its `last_updated`, as given | The review's own (a Creative Commons licence) |

An address of any other form is never taken, so no server can send a listener anywhere.

## Asking

```
POST /federation/open/texts
```

signed like a meeting, with the asker's key in the body (`key`). Two of these follow a
meeting without taking another place in the round ([limits](../03-limits.md)); what's shared
counts against the day's budget. A server that shares no texts answers 404.

**A bucket of the list**: `bucket` (0 to 255), the first byte of the SHA-256 of the
key's text.

```json
{ "items": [["artist/<id>", "wikipedia", "en", "1234567", "<hash>", 1840], …] }
```

Everything the server lists in that bucket, in key order, at most 1,000. The request
names no artist or album, so nothing in it says what the asker holds.

**Texts by key**: `want`, up to 20 pairs of key and source.

```json
{ "texts": [["artist/<id>", "wikipedia", "1234567", "https://en.wikipedia.org/wiki/…", "The text…", "CC BY-SA 4.0"], …] }
```

The last is the text's licence. Only CritiqueBrainz's is taken from it, and only a
Creative Commons licence (`CC BY…` with a version); the other sources' are fixed.

This request does name the artists and albums. A server that would rather not say can
turn requesting off and ask the source itself.

A server shares **only texts it fetched from the source itself**, never one it received from
another server, so an agreement can't feed itself. Texts from elsewhere (brought over
from another program, written by a person) aren't passed on at all: passing a text on is
publishing it, and only the source's licence says that's allowed.

## Requesting

- Only of a server with standing ([page 9](../09-earned-trust.md)).
- One bucket of one server once a week at most, the buckets with most use first.
- The asker keeps only listings it has a use for: of its artists and albums with no text
  of their own, from sources it hasn't switched off and hasn't asked about them itself. (A
  server that can't ask a source, such as Last.fm without a key, still accepts its texts.)
  It keeps at most eight servers' listings for each key. What a server no longer lists in
  a bucket is let go.

## Agreeing

A text counts when servers with standing on **three unrelated networks** list the same
revision with the same hash (networks as on [page 9](../09-earned-trust.md)). Where several
revisions are agreed on, the newest (by number where the revision is one). For a
source with no revision (Discogs), it's the text that the most networks agree on. Where
servers with standing list **different hashes for one revision**, somebody is wrong, so
nothing is agreed for that key, whichever side is bigger.

Only then is the text itself asked for, of a server that lists it, and used only if its
address and text hash to what was agreed and the address is a page of that source.

## Checking

The asker fetches a few texts an hour from the source itself, for the sources it asks
itself. Where the page is still at the revision listed, the text has to be the same to the
letter. Then it counts as a checked answer for every server that listed it. Otherwise, it
counts as a mismatch against each ([page 9](../09-earned-trust.md): evidence, and the
rules for stopping a server). Where the page has moved on, or the source gives no
revision, nothing is judged. Either way the source's answer is the asker's own from then
on, and what others listed of that key is let go.

## Using it

The text is shown where the library has none of its own, with the source named, linked
to the page, and its licence. A text of the library's own is never replaced.

## How sources rate an album

A source's rating of an album (out of ten, and how many rated it) can be asked again too,
but it moves as people rate, and servers asked at different times. So ratings are agreed
**with a margin**, as popularity is ([page 6.2](2-said.md)), and not checked.

```
POST /federation/open/ratings
```

signed like a meeting, with the asker's key in the body (`key`) and a `bucket`: the first
byte of the SHA-256 of the album's MusicBrainz ID (release group). One follows a meeting;
what's shared counts against the day's budget. A server that shares no texts answers 404:
ratings go by the same choice.

```json
{ "items": [["<release group id>", "critiquebrainz", 8.2, 14, "https://critiquebrainz.org/release-group/<id>"], …] }
```

Each item is the album, the source (`critiquebrainz` or `discogs` so far), the rating
(above 0, at most 10), the votes, and the source's page for it or null. A page is kept
only when it is the source's own page for the album
(`https://critiquebrainz.org/release-group/<id>`, `https://www.discogs.com/master/<n>`),
so no server can send a listener anywhere else. At most 5,000 a bucket, and only ratings
the server looked up itself, never one it received from the network.

Ratings are requested as texts are: only of servers with standing, one bucket of one
server once a week at most, and only for albums the asker has. The asker keeps at most
eight servers' word for each album and source.

**Agreeing**: each network's rating is the middle of what its servers say, and likewise
its votes. With the middle of those as the reference, the networks within half a point
of it agree; when they are three or more, the rating used is the middle of theirs, and
the votes the middle of theirs. The page is used when three of those networks give the
same one.

**Using it**: an album with no rating of its own from that source gets the agreed one,
marked as from the network, and the source isn't asked until the rating would be due
again. A rating the server looks up itself replaces it, and one it had is never
replaced. When a server is stopped, the ratings that came with its word go.

## Between paired servers

*Written; not yet in use between servers.*

Paired servers ([page 4](../04-pairing.md)) share texts and ratings with each other too, in signed
requests ([page 2](../02-signed-requests.md)). Between them, one server's word is
enough, because an admin chose to accept it. Each side has a switch for each pairing,
as for the analysis ([page 6.1](1-analysis.md#between-paired-servers)): shared until the
admin turns it off, requested once the admin turns it on. Texts are still held up against
the source.

```
GET /federation/texts/summary[?known=<version>]
```

A summary of the keys the server has something of its own for, made as metadata's is
([page 6](../06-metadata.md#the-summary)) and answered as on
[page 6.2](2-said.md#between-paired-servers). A key is the source, a colon, and what it's
about: `wikipedia:artist/<id>` or `critiquebrainz:album/<id>` for a text,
`discogs:rating/<release group id>` for a rating. A server that shares nothing with the asker
answers with `"count": 0`.

```
POST /federation/texts
```

with `{"keys": [up to 50 keys]}`. The answer is a pack, signed over `humpback-texts:` and
the text:

```json
{ "pack": "<the pack's text>", "signature": "<base64>" }
```

The text is `{"from": "<its key id>", "made": "<time>", "items": [ … ]}`, each item a key
and what the server has for it:

```json
["wikipedia:artist/<id>", { "revision": "1234567", "page": "https://en.wikipedia.org/wiki/…",
  "text": "The text…", "licence": "CC BY-SA 4.0", "language": "en" }]
["discogs:rating/<id>", { "rating": 8.6, "votes": 412, "page": "https://www.discogs.com/master/<n>" }]
```

Only what it fetched or looked up itself, never what it received from humpback.network or
another paired server. 403 when it shares nothing with the asker.

- **Requesting**: every hour at most, the keys the asker has a use for that the summary may
  hold: texts as [above](#requesting), and ratings of its albums from sources it hasn't
  switched off, where it found none itself. It doesn't ask for what a paired server has
  already shared. Keys in a bucket that the server had nothing for aren't asked for again
  for a week, unless the summary changes.
- **Read strictly**, as above. A text's page has to be the source's, and its licence one
  it can be shown under. A rating has to be above 0 and at most 10, with at least one
  vote. Its page is kept only when it's the source's page for the album.
- **Using it**: as [above](#using-it), before what humpback.network agrees on, which
  doesn't replace it. It's marked as from that server, so it's never passed on as the
  asker's own, and the source is asked when it would be due, as for texts from the
  network.
- **Checking**: a few texts an hour are fetched from the source, as [above](#checking).
  Where the page is still at the revision given, the text has to be the same to the
  letter, and counts for or against the pairing. When three or more were mismatches, and
  more than a tenth of what was checked, everything the server shared is removed and
  nothing more is requested from it until the admin turns it on again. Ratings aren't judged:
  the source's own replaces them once it's asked.
- **Removed** when the admin turns off requesting, or the pairing ends from either side.

As above, asking names the artists and albums the asker has no text or rating for, but here
it's to a server the asker's admin chose.

## Not yet

- Other languages.
- Pictures.
