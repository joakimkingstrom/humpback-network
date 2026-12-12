# 17. Biographies and reviews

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
| source | Where the text is from. So far `wikipedia` |
| language | `en` so far |
| revision | The revision of the source's page the text was taken from |
| hash | SHA-256, in hex, of the page's address, a line feed, and the text, as UTF-8 |
| length | Characters in the text, 20,000 at most |

For `wikipedia` the text is the article's lead section as plain text (the API's
`extracts` with `exintro` and `explaintext`), with white space trimmed at the ends, and
the address is the article's (`https://en.wikipedia.org/wiki/…`).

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
{ "texts": [["artist/<id>", "wikipedia", "1234567", "https://en.wikipedia.org/wiki/…", "The text…"], …] }
```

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
  text of their own, which it hasn't asked the source about itself. Eight servers'
  listings a key at most. What a server no longer lists in a bucket is let go.

## Agreeing

A text counts when servers with standing on **three unrelated networks** list the same
revision with the same hash (networks as on [page 9](09-earned-trust.md)). Where several
revisions are agreed on, the newest. Where servers with standing list **different hashes
for one revision**, somebody is wrong: nothing is agreed for that key, whichever side is
bigger.

Only then is the text itself asked for, of a server that lists it, and used only if its
address and text hash to what was agreed and the address is a page of that source.

## Checking

A few texts an hour, the asker fetches from the source itself. Where the page is still
at the revision listed, the text has to be the same to the letter: then it counts as a
checked answer for every server that listed it, and otherwise as a mismatch against each
([page 9](09-earned-trust.md): evidence, and the rules for stopping a server). Where the
page has moved on, nothing is judged. Either way the source's answer is the asker's own
from then on, and what others listed of that key is let go.

## Using it

The text is shown where the library has none of its own, with the source named, linked
to the page, and its licence. A text of the library's own is never replaced.

## Not yet

- Other sources and other languages.
- Texts from sources that can't be asked (agreement only, never checked).
- Pictures.
