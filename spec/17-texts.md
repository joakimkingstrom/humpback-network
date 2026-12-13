# 17. Biographies, reviews and ratings

What's written about an artist or an album comes from a source that can be asked, such
as Wikipedia. Asking takes several requests (from the MusicBrainz ID to the page, then
the page), to sources that ask to be asked slowly. So servers pass on the texts they
fetched themselves.

A text is long and anybody could have written it, so it is treated more carefully than a
release answer: a text is **used only where several servers with standing give the very
same one**, and it is then **checked against the source**.

## What's listed

A key names an artist or an album by MusicBrainz ID: `artist/<artist id>` or
`album/<release or release group id>`. For a key and a source a server lists:

| Field | |
|---|---|
| source | Where the text is from: `wikipedia`, `lastfm`, `discogs` or `critiquebrainz` |
| language | `en` so far |
| revision | The revision of the source's page the text was taken from, as the source gives it; empty where it gives none |
| hash | SHA-256, in hex, of the page's address, a line feed, and the text, as UTF-8 |
| length | Characters in the text, 20,000 at most |

What each source's text is, its address, its revision and its licence:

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
meeting without taking another place in the round ([limits](04-limits.md)); what's given
counts against the day's budget. A server that gives no texts answers 404.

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
turn taking off and ask the source itself.

A server gives **only texts it fetched from the source itself**, never one it took from
another server, so an agreement can't feed itself. Texts from elsewhere (brought over
from another program, written by a person) aren't passed on at all: passing a text on is
publishing it, and only the source's licence says that's allowed.

## Taking

- Only of a server with standing ([page 9](09-earned-trust.md)).
- One bucket of one server once a week at most, the buckets with most use first.
- Kept are only listings of keys the asker has a use for: its artists and albums with no
  text of their own, from sources it hasn't switched off and hasn't asked about them
  itself. (A server that can't ask a source, as Last.fm without a key, still takes its
  texts.) Eight servers'
  listings a key at most. What a server no longer lists in a bucket is let go.

## Agreeing

A text counts when servers with standing on **three unrelated networks** list the same
revision with the same hash (networks as on [page 9](09-earned-trust.md)). Where several
revisions are agreed on, the newest (by number where the revision is one). A source with
no revision (Discogs): the text the most networks agree on. Where servers with standing list **different hashes
for one revision**, somebody is wrong: nothing is agreed for that key, whichever side is
bigger.

Only then is the text itself asked for, of a server that lists it, and used only if its
address and text hash to what was agreed and the address is a page of that source.

## Checking

A few texts an hour, the asker fetches from the source itself, of the sources it asks
itself. Where the page is still at the revision listed, the text has to be the same to the letter: then it counts as a
checked answer for every server that listed it, and otherwise as a mismatch against each
([page 9](09-earned-trust.md): evidence, and the rules for stopping a server). Where the
page has moved on, or the source gives no revision, nothing is judged. Either way the source's answer is the asker's own
from then on, and what others listed of that key is let go.

## Using it

The text is shown where the library has none of its own, with the source named, linked
to the page, and its licence. A text of the library's own is never replaced.

## How sources rate an album

A source's rating of an album (out of ten, and how many rated it) can be asked again too,
but it moves as people rate, and servers asked at different times. So ratings are agreed
**with a margin**, as popularity is ([page 16](16-said.md)), and not checked.

```
POST /federation/open/ratings
```

signed like a meeting, with the asker's key in the body (`key`) and a `bucket`: the first
byte of the SHA-256 of the album's MusicBrainz ID (release group). One follows a meeting;
what's given counts against the day's budget. A server that gives no texts answers 404:
ratings go by the same choice.

```json
{ "items": [["<release group id>", "critiquebrainz", 8.2, 14, "https://critiquebrainz.org/release-group/<id>"], …] }
```

Each item is the album, the source (`critiquebrainz` or `discogs` so far), the rating
(above 0, at most 10), the votes, and the source's page for it or null. A page is kept
only when it is the source's own page for the album
(`https://critiquebrainz.org/release-group/<id>`, `https://www.discogs.com/master/<n>`),
so no server can send a listener anywhere else. At most 5,000 a bucket, and only ratings
the server looked up itself, never one it took from the network.

Taken as texts are: of servers with standing, a bucket of a server once a week at most,
only albums the asker has, eight servers' word an album and source at most.

**Agreeing**: each network's rating is the middle of what its servers say, and likewise
its votes. With the middle of those as the reference, the networks within half a point
of it agree; when they are three or more, the rating used is the middle of theirs, and
the votes the middle of theirs. The page is used when three of those networks give the
same one.

**Using it**: an album with no rating of its own from that source gets the agreed one,
marked as from the network, and the source isn't asked until the rating would be due
again. A rating the server looks up itself replaces it, and one it had is never
replaced. When a server is stopped, the ratings that came with its word go.

## Not yet

- Other languages.
- Pictures.
