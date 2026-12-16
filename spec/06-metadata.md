# 6. Metadata

*In use between paired servers.*

What one server has looked up at a source, another needn't. A server asks the servers it
is paired with before it asks the source, and shares what it has looked up itself.

A **source** is anywhere a server looks metadata up. Today every kind below comes from
MusicBrainz; other sources (LRCLIB for lyrics, SecondHandSongs for covers, and so on) get
kinds of their own as they're added. Nothing about claims, packs, or checks is particular
to one source: a kind says which address it's asked at, and that's all.

Requesting another server's metadata is a choice its admin makes, server by server, and is
off until then. Sharing needs no switch: a paired server may always ask.

## Claims

A **claim** is one answer of a source's, with where it came from.

```json
{
  "key": "country/a74b1b7f-71a5-4011-9441-d0b5e4122711",
  "value": {"code": "GB"},
  "asked": "https://musicbrainz.org/ws/2/artist/a74b1b7f-71a5-4011-9441-d0b5e4122711",
  "fetched": "2026-11-30T09:00:00+00:00",
  "raw": null
}
```

| Field | Meaning |
|---|---|
| `key` | `<kind>/<id>`: what the claim is about. The id is the source's own; for today's kinds, a MusicBrainz ID. |
| `value` | What the source said, in the kind's shape (below). |
| `asked` | The address the source was asked at. It must be exactly the address the kind has, so a claim can't point anywhere else. |
| `fetched` | When the source was asked. Not in the future. |
| `raw` | The SHA-256 of the source's raw answer, or `null`. |

A claim has these five fields and no others.

### Kinds

| Kind | About | `asked` (after `https://musicbrainz.org/ws/2`) |
|---|---|---|
| `release` | A release | `/release/<id>?inc=artist-credits+labels+recordings+release-groups+genres` |
| `country` | An artist | `/artist/<id>` |
| `members` | A band | `/artist/<id>?inc=artist-rels` |
| `cover` | A recording | `/recording/<id>?inc=work-rels` |

Only claims fetched from a source travel today. Claims a person edited, and claims made by
analysing the sound, are planned as separate kinds that are never mixed with these.

### Values

Every value has exactly the fields listed. Dates are `YYYY`, `YYYY-MM` or `YYYY-MM-DD`.

**`release`**

| Field | Type |
|---|---|
| `title`, `artist` | Text, up to 500 characters |
| `type` | Text up to 40 (`Album`, `EP`, `Single`, `Live`, …), or `null` |
| `first_released` | A date, or `null` |
| `label` | Text up to 255, or `null` |
| `genres` | Up to 6 texts of up to 80 |
| `tracks` | Up to 2,000 of `[disc, number, title]` |

or `{"missing": true}` when the source has no such release.

**`country`**: `{"code": "GB"}`, two capital letters, or `null`.

**`members`**: `{"group": true, "members": [...]}`, up to 40 members, each:

| Field | Type |
|---|---|
| `mbid` | A MusicBrainz ID |
| `name` | Text up to 200 |
| `instruments` | Up to 20 texts of up to 80 |
| `begin`, `end` | A date, or `null` |
| `current`, `founder` | `true` or `false` |

**`cover`**: whose song a recording is.

| Field | Type |
|---|---|
| `cover` | `true`, `false`, or `null` when the source doesn't link the recording to a song |
| `work` | The song's MusicBrainz ID, or `null` |
| `title` | The song's title, up to 500, or `null` |
| `by` | Up to 25 artists who have recorded the song as their own: `{"mbid", "name", "count"}` |
| `artist`, `name` | The original artist's ID and name, or both `null`. Only with `cover: true`, and the artist must be one of `by`. |

## Packs

Claims travel in a **pack**: a batch of up to 200, as one text its maker signs.

```json
{"claims":[…],"from":"24f6ed6acbfe1009c030d7ca567c33ca","made":"2026-12-01T10:00:00+00:00"}
```

| Field | Meaning |
|---|---|
| `from` | The key id of the server that made the pack: the one that asked the source. |
| `made` | When it was made. |
| `claims` | The claims. |

- **The signature** is Ed25519 over the bytes `humpback-pack:` followed by the pack's text.
- **The pack's name** is the SHA-256 of its text.
- A pack travels as the exact text that was signed, as a JSON string, next to its
  signature. The receiver checks the signature and takes the hash over the text as it
  arrived, then parses it. So no two implementations ever need to produce the same bytes
  for the same pack.
- A pack is at most 8,000,000 characters.

## Asking

### The summary

Before asking for anything, a server fetches the other's summary of what it holds:

`GET /federation/claims/summary[?known=<version>][&held=<days>]`

```json
{"version": "<64 hex>", "same": false, "count": 3, "hashes": 7, "bits": "<base64>"}
```

- `version` changes when what the server holds changes. Sent back as `known`, the answer is
  `{"version": …, "same": true}` when nothing has.
- `bits` is a Bloom filter over the keys held, at most 4 MiB. A key's places in a filter of
  `n` bits, with `d` the SHA-256 of the key:

  ```
  first = the first 8 bytes of d, as a big-endian number
  step  = the next 8 bytes of d, as a big-endian number, with its lowest bit set
  place(i) = (first + i × step) mod n      for i = 0 … hashes − 1
  ```

  Bit `p` is bit `p mod 8` (counting from the lowest) of byte `p ÷ 8`.
- A server asks only for keys whose places are all set. The filter never says "no" for a
  key that is held; about one time in 100 it says "maybe" for one that isn't.

### The claims

`POST /federation/claims` with `{"keys": [up to 200 keys], "held": <days>}` (`held` is
optional; see passing on). The answer:

```json
{"pack": "<the pack's text>", "signature": "<base64>"}
```

The pack holds the server's own claims for the keys it has; keys it has nothing for are
simply absent.

## Reading a pack

The receiver refuses the whole answer, and keeps nothing from it, unless:

1. the signature is the sending server's, over `humpback-pack:` and the text;
2. the text has `from`, `made`, and `claims`, and nothing else, and `from` is the sender;
3. every claim was asked for, has its kind's `asked` address, and has exactly five fields;
4. every value has its kind's shape, within its sizes.

## Passing on

*Added in draft 0.1.*

A server also shares what it received from other servers, once it has had it for a while. The
time matters: it is how long that server's own checks had to catch a wrong answer.

The asking server says how many days it wants (`held`, in the summary's query and the
claims request; 0 or absent means "only your own"). The reference server asks for 30 days
unless its admin chooses otherwise. With `held`, the summary also covers what can be
passed on, and the claims answer may carry three more fields:

```json
{
  "pack": "…", "signature": "…",
  "passed": [{"pack": "<text>", "signature": "<its maker's>", "key": "<its maker's public key>"}],
  "vouch": "{\"from\":\"<sender's key id>\",\"held\":{\"<pack hash>\":\"<since when>\"},\"made\":\"…\"}",
  "vouch_signature": "<base64>"
}
```

- `passed`: up to 20 packs, **exactly as their makers signed them**, each with its maker's
  public key. A key's id is made from the key, so the pack proves who made it.
- `vouch`: the sending server's word for since when it has had each pack, as a text it
  signs over `humpback-vouch:` followed by the text.

**A server passes a pack on only if:**

- it has held it for at least `held` days;
- it still requests metadata from the server it got it from;
- it has found nothing wrong in it;
- it didn't make it itself;
- it wouldn't be sending it back to its maker, or to the server it came from.

It passes on only for keys it has no claim of its own for.

**A server takes a passed pack only if:**

1. the vouch is signed by the sending server and names the pack by its hash;
2. the pack's signature checks out against the key that came with it, and `from` is that
   key's id;
3. the time vouched for is at least `held` days ago, and not before the pack was `made`;
4. the pack reads as a pack should.

From such a pack it keeps the claims it asked for and ignores the rest (a pack made for
someone else holds claims nobody here asked about). If any pack fails, nothing from the
answer is kept.

What is accepted this way counts as the sending server's from then on: it is used and checked
as that server's own claims are, and a wrong one counts against the server that passed it
on. It still records the maker, and a maker's pack can be passed on again by the same rule,
waiting out the days at each server on the way.

## Checks

A server doesn't take another's word blindly.

- About one claim in 100 is also asked of the source, and a server's first claim
  always is.
- A claim that doesn't match may be an honest edit at the source since. It is noted, the
  source's answer is used, and ten more of that server's claims are checked (first those
  from the same maker, when the claim was passed on).
- A server with three or more mismatches that are more than a tenth of what was checked is
  stopped: nothing more is requested until its admin says so. The signed packs with the
  mismatches are kept as evidence.
- Everything a server shared can be removed whole, because every claim keeps the server it
  came from and the pack it came in.

### What counts as matching

| Kind | Matches when |
|---|---|
| `country` | The code is the same |
| `members` | The same people, each with the same `current` |
| `release` | Title, artist, label, and each track's title are the same *text* (below); the type is the same; the first release date is the same or one says more of it than the other (`1997` and `1997-05-21`); the tracks are as many, with the same numbers; and at least half the genres given are still there (genres are votes, and drift) |
| `cover` | `cover` and `work` are the same, and the artist named is among those the source lists |

A check has three outcomes, not two:

- **same:** the rows above hold to the letter (genres aside);
- **near:** they hold only by the looser reading below. The claim isn't right, so the
  checking server uses the source's own answer; but it must not count it towards stopping
  the server that shared it, and needn't count it in that server's favour either;
- **different:** a mismatch.

**Near.** Sources are tidied all the time: an apostrophe added, an umlaut put right, a
typo fixed, a date made exact. A claim made before such an edit isn't a lie. A date is
near when one says more of it than the other. Two texts are near when they aren't equal,
and:

1. fold both: Unicode NFKD, case-folded, keeping only letters and digits (no accents,
   punctuation or spaces);
2. the folded texts are equal; or
3. they are within a few single-letter edits of each other (a letter added, dropped or
   changed, or two neighbouring letters swapped). For a folded text of 8 letters or more,
   that's one edit, or a twentieth of the longer one's length when that is more. Shorter
   texts must be equal once folded.

A text against no text is never near. A server may be stricter than this, never looser.

## Using it

What a server does with a claim is its own business and not part of this protocol. The
reference server lets its admin choose, field by field and separately for its own lookups
and for other servers': never, fill blanks, suggest, or replace.
