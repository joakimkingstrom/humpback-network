# 6.1. The sound analysis

Analysing a library takes days: every track is decoded and run through models that turn
its sound into numbers. A server that has done it can share what it worked out with servers
that hold the same recordings, so they have "sounds like", radios, and levelling long
before their own analyser gets there, or with no analyser at all.

Unlike an answer from a source ([page 9](../09-earned-trust.md)), an analysis can be checked
at home: a server with an analyser hears the track itself sooner or later, and compares.

## Models

Numbers from different models can't be compared. So every set of numbers is named by
the **kind** it is and the **model** that made it:

| Kind | What it's for | Shape |
|---|---|---|
| `effnet_track` | What sounds alike | One row a track |
| `clap` | Dials, and the map ([page 11](../11-map.md)) | One row a track |

A model's name is the analyser's own name for it (for example
`discogs_track_embeddings-effnet-bs64-1`). Besides the models, an analysis has a
**version**: a number raised whenever the measurements or styles would come out
differently. A server may hold several models' numbers for a track; it uses one of
them for each kind, and shares that one.

## What's on offer

A server that shares its analysis says so in its record of itself
([page 10](../10-census.md)), in one more field:

```json
"analysis": {
  "version": 1,
  "models": { "effnet_track": "<model>", "clap": "<model>" },
  "tracks": 98211
}
```

`tracks` is how many recordings it has analysed and can share. A server that
shares none leaves the field out. Since records are passed on ([page 6.5](5-records.md)),
a server learns which ways of analysing exist on the network, and how much there is of
each, without asking anyone. Like everything in that record, it's the server's word about
itself, and counts once the server has standing.

## Asking

```
POST /federation/open/analysis
```

signed like a meeting, with the asker's key in the body (`key`). Three of these follow a
meeting without taking another place in the round ([limits](../03-limits.md)). What's shared
counts against the day's budget. A server that shares no analysis answers 404.

Recordings are named by their **MusicBrainz recording ID**, and sorted into 256 buckets
by the first byte of the SHA-256 of that ID (as text).

**First, the list.** With `bucket` (0 to 255):

```json
{ "version": 1, "models": { … }, "items": [["<recording id>", 241.3], …] }
```

Each item is a recording of that bucket the server has analysed, and its length in
seconds. At most 5,000.

**Then, the analysis.** With `want`, up to 100 recording IDs, and `models`, the model the
asker goes by for each kind (left out, or empty, by an asker that has none yet):

```json
{
  "version": 1,
  "models": { "effnet_track": "<model>", "clap": "<model>" },
  "items": [
    {
      "id": "<recording id>",
      "audio_id": "<what the giver knows the audio by>",
      "seconds": 241.3,
      "measures": { "loudness_lufs": -9.3, "tempo_bpm": 121.0, "key": "A minor", … },
      "styles": [["Rock---Art Rock", 0.62], …],
      "numbers": { "effnet_track": "<base64>", "clap": "<base64>" }
    }
  ]
}
```

`numbers` are little-endian 16-bit floats, base64. A kind is left out when the asker
named another model for it than the sharing server's.

A server shares **only its own analysis of its own files**. What others shared with it
isn't passed on, so a wrong analysis can't travel further than the server that made it.

## Requesting

- **Of whom.** Only of a server with standing, whose record says it has an analysis by
  the version and the `effnet_track` model the asker goes by. An asker with no analysis
  of its own takes the first such server's way of analysing as its own from then on.
- **Which recordings.** Those it holds, with a recording ID, that nothing has analysed
  yet. One bucket of one server is asked for once a week at most.
- **The same recording, not the same file.** Another master of a recording is taken as
  that recording, when its length is within five seconds of the asker's own file. (The
  `audio_id` tells two servers with the very same audio that it is the same.)
- **Read strictly.** Only what was asked for is kept; numbers must be finite and of a
  sensible size; a track with no `effnet_track` numbers isn't kept.

**What asking gives away.** The list request names only a bucket. The second request
names recordings: the server asked learns that the asker holds them and hasn't analysed
them. The alternative would be to fetch whole buckets of numbers that aren't needed.

## Until the asker's own

What's shared stands in until the asker's own analyser has heard the track. Then:

1. Its own analysis takes the place of what was shared.
2. The shared `effnet_track` numbers are held up against its own for the track, among up
   to 50 other tracks of its own. If hardly any of those (a tenth at most) are more like
   the track than the shared numbers are, the answer was **right**, and counts for the
   sharing server as a checked answer does. If half or more are, the numbers belonged to
   some other music: a **mismatch**, counted against the sharing server like a wrong answer
   from a source, with the same rules for stopping a server
   ([page 9](../09-earned-trust.md)). Anything in between counts neither way.

A server that is stopped has everything it shared removed; those tracks wait for the
asker's own analyser, or for another server.

A server that has analysed nothing of its own can't check, so one server's numbers aren't
enough for it. It keeps what each server shares apart, under the sharing server's own key.
It uses none of it until servers with standing on three unrelated networks ([page
9](../09-earned-trust.md)) have shared numbers alike for the track: a cosine of 0.9 or
more between their numbers of the same model. It then uses the numbers most like the
others'. The numbers needn't be exactly the same: two masters of one recording
differ a little. Once the server has analysed music of its own, one server's numbers are
enough again, since it can check them.

## What listeners taught the dials

Two dials every server has, soft to heavy (`heavy`) and calm to energetic (`energy`), are
taught by listening rounds: which of two tracks is heavier, or more energetic. The answers
are about one library's tracks, so they don't travel. What travels is what they taught:
the dial's **direction** in one model's numbers (CLAP's, `clap` on the models' list),
which holds for any track analysed by that model.

```
POST /federation/open/dials
```

signed like a meeting, with the asker's key in the body (`key`). One follows a meeting;
what's shared counts against the day's budget. A server that shares no analysis answers 404:
the dials go by the same choice.

```json
{ "items": [["heavy", "<clap model's name>", 240, 0.83, "<base64>"], …] }
```

Each item is the dial, the model's name ([Models](#models)), how many answers named a
track, how often the dial agreed with answers it wasn't taught with (0 to 1), and the
direction: a unit vector as little-endian float32s, in base64.

A server shares a dial only once 20 answers or more named a track and its direction by
CLAP's numbers alone agrees with 70% or more of the answers held back from it. It shares
**only what its own listeners taught**: the dial taught by its own answers alone, never
one that went by the network.

**Requesting**: of servers with standing, once a week each. The asker keeps only the two
dials, in the model it goes by, with 20 answers or more and an agreement of 0.6 or more. A
direction must have between 16 and 4,096 numbers, all finite, and is scaled to length one
when it's kept. It replaces what the server said before.

**Agreeing**: each network's direction is the mean of its servers', at length one. The
networks whose direction has a cosine of 0.5 or more with the mean of all of them agree;
when they are three or more, their mean is used.

**Using it**: a dial with too few answers of its own goes by it only as a first guess. A
dial with answers tries it as one more way, scored by every one of them, and goes by it
only while nothing taught at home agrees better.

## Between paired servers

*Written; not yet in use between servers.*

Paired servers ([page 4](../04-pairing.md)) share their analysis with each other too, with no
library shared: by recording, as above, in signed requests
([page 2](../02-signed-requests.md)). Each side has a switch for each pairing. A server shares
its analysis with a paired server until its admin turns that off, and requests a paired
server's only once its admin turns that on.

### The summary

```
GET /federation/analysis/summary[?known=<version>]
```

What the server has to share: the recordings its own analyser has heard, in a Bloom filter
over their recording IDs, made as metadata's summary is
([page 6](../06-metadata.md#the-summary)), with the version and models of its analysis:

```json
{
  "version": "<64 hex>",
  "same": false,
  "count": 98211,
  "hashes": 7,
  "bits": "<base64>",
  "analysis": { "version": 1, "models": { "effnet_track": "<model>", "clap": "<model>" } }
}
```

`version` changes when what the server has to share does. Sent back as `known` when nothing
has, the answer is only `version`, `"same": true`, and `analysis`. A server that shares nothing
with the asker (its admin turned that off, or it has analysed nothing of its own) answers
`"count": 0` and `"analysis": null`.

### The analysis

```
POST /federation/analysis/recordings
```

with `want`, up to 100 recording IDs the summary may hold, and `models`, as above. The
answer is a **pack**, as metadata's are: one text, signed by the server that made it over
`humpback-analysis:` and the text.

```json
{ "pack": "<the pack's text>", "signature": "<base64>" }
```

The text is `{"from": "<its key id>", "made": "<time>", "version": 1, "models": {…},
"items": [ … ]}`, its items as [above](#asking). A pack is at most 8,000,000 characters.
A server that shares nothing with the asker answers 403.

### Requesting

- **When.** Every hour at most. The asker asks for the recordings it holds that nothing
  has analysed yet, those the summary may hold. What the summary said "maybe" to and the
  pack didn't have isn't asked for again for a week, unless the summary changes.
- **Read strictly**, as above, and only when the signature is the paired server's own and
  `from` is its key id.
- **Believed at once**, when the pack was made by the version and `effnet_track` model the
  asker goes by. Its admin chose to trust that server. An asker with no analysis of its
  own takes the first way of analysing it receives as its own, as above.
- **Checked** as [above](#until-the-askers-own), once the asker's own analyser hears the
  track, and counted for or against the pairing. When three or more were mismatches, and
  more than a tenth of what was checked, everything the server shared is removed and
  nothing more is requested from it until the admin turns it on again.
- **Removed** as a whole, too, when the admin turns off requesting, or the pairing ends from
  either side.

As on humpback.network, a server shares only its own analyser's work, so nothing shared
between paired servers goes further. As above, asking tells the other server which
recordings the asker holds and hasn't analysed, but here it's a server the asker's admin
chose.

### What listeners taught the dials

With a switch of its own for each pairing, shared until the admin turns it off and
requested once the admin turns it on:

```
GET /federation/dials
```

The answer is a pack, signed over `humpback-dials:` and the text:

```json
{ "pack": "<the pack's text>", "signature": "<base64>" }
```

The text is `{"from": "<its key id>", "made": "<time>", "items": [ … ]}`, its items as
[above](#what-listeners-taught-the-dials), and as above only what the server's own
listeners taught. 403 when it shares nothing with the asker. The request names nothing, so
there's no summary.

- **Requesting**: once a day at most, read as above. What the server said before is replaced.
- **Using it**: as above, and before what humpback.network agrees on. Several paired
  servers: the mean of their directions, at length one.
- **Removed** when the admin turns off requesting, or the pairing ends: the dials go by
  what's left at their next update.

Nothing can show a direction wrong (a dial's own answers only say how well it does), so
nothing is checked.

## Not yet

- The numbers for every ten seconds of a track (what dials are drawn along a track by).
- The likeness rounds.
