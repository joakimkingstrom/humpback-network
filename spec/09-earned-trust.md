# 9. Earned trust

*In use. Proving from two signed packs alone that a server told two servers different
things is still to come.*

A server of [humpback.network](07-humpback-network.md) is believed about nothing. This page is
how one comes to have **standing**: by giving answers that keep turning out to be what the
source says, over weeks. Standing is each server's own judgement of another, made from its
own checks. It is never passed on and never accepted on anyone's word.

## Buckets

Every claim key ([page 6](06-metadata.md)) is in one of 256 buckets: the first byte of the
SHA-256 of the key's text.

```
bucket("country/a74b1b7f-71a5-4011-9441-d0b5e4122711") = sha256(key)[0]
```

Servers of humpback.network ask each other for whole buckets, never for single keys. A
server asks for a bucket because it wants something in it, but doesn't say what: a bucket
of a large library holds hundreds of answers, so the asking shows little of what the
asking server has. (Summaries of what a server holds go to paired servers only.)

## Asking for a bucket

```
POST /federation/open/claims
```

Signed like a meeting ([page 7](07-humpback-network.md)): with the asking server's key, which
it sends in the body, and answered once, as a meeting is.

```json
{
  "name": "Anna's music",
  "address": "https://music.example.org",
  "key": "<the asking server's public key, base64>",
  "bucket": 113,
  "after": "country/5b11f4ce-a62d-471e-81fc-a69a8278c7da"
}
```

`bucket` is 0 to 255. `after` is left out for a bucket's first page.

The answer is a pack ([page 6](06-metadata.md)), signed by the answering server, of what
it **fetched from the source itself** in that bucket: never what another server shared with it.
Claims are in the order of their keys, all after `after`, 200 at most. `next` is the key
to send as `after` for the following page, or `null` when there is no more.

```json
{ "pack": "<the pack's text>", "signature": "<base64>", "next": null }
```

| Answer | When |
|---|---|
| `200` | The page |
| `400` | Not a bucket |
| `401` | Not signed as it should be |
| `403` | The answering server has stopped the asking one (below) |
| `404` | The server isn't taking part |
| `429` with `Retry-After` | No place this round, or the answering server has shared all it shares with humpback.network today |

**Places.** Bucket requests in the round of a meeting are part of that exchange: up to
four follow a meeting without taking another place. An asking server takes about two
pages' worth of answers (400) a meeting. That's several small buckets from a small server,
or part of one big bucket from a big one, continued (`after`) at its next meeting with
that server. A server that hasn't met this round takes a place for its first page, by the
same rules as a meeting.

The asking server must refuse a page when:

- the signature isn't the answering server's;
- the pack's `from` isn't its key id;
- a claim is from another bucket, out of order, or not after `after`;
- a claim's `asked` isn't the address its kind has.

## What the asking server does with it

- **Keeps only what it wants:** answers to keys it would otherwise ask the source about.
  The rest of the page is dropped.
- **Keeps it apart.** These answers are used for nothing. A server should cap how many
  servers' answers it keeps for one key (the reference server: eight). When a key's places
  are all taken, a server with standing takes the place of one without, so a crowd of new
  servers can't shut out the answers that count.
- **Asks again rarely:** the same bucket of the same server once a week at most, once it
  has had all of it. A bucket whose page was refused is left for as long.
- **Judges for free where it can:** when its own lookups reach a key first, the answers it
  holds for that key are judged by what it found, with no extra request.

## Checks

A few of each server's answers a day (three, in the reference server) are asked of the
source as well. What the source says becomes the checking server's own answer: it was
going to ask anyway, so a check costs nothing extra. Every server's answer to that key is
then judged by it, by the rules for a match on [page 6](06-metadata.md), and let go.

## Standing

A server has standing with another once:

- 50 of its answers have matched the source (*same*, not *near*: [page 6](06-metadata.md)),
- the first of them at least 21 days ago,
- and it hasn't been stopped.

These are the reference server's figures; a server may ask for more. They make standing
cost weeks and real lookups, so 1,000 new servers have none between them.

## Stopping

An answer that is only *near* (a spelling, an accent, a date's exactness) is never held
against a server. One that doesn't match at all may still be an honest edit at the source
since. A run of them isn't. A server is **stopped** at three mismatches that are more than
a tenth of what was checked. It's also stopped at five mismatches within 14 days, however
many of its answers matched before: a long good record doesn't buy a run of lies. Stopped
means:

- what it shared is removed;
- it is no neighbour, and isn't taken up again when another server tells of it;
- nothing more is asked of it, and its requests for buckets get `403`;
- the signed packs holding the mismatches are kept. A pack is signed by its maker, so it
  is evidence anyone can check.

Being stopped by one server says nothing to the others: each judges by its own checks.

## Agreement

An answer may be used without the server asking the source itself when **three servers
with standing give it alike, from unrelated networks**:

- *alike*: the answers are the *same* as each other by [page 6](06-metadata.md), not
  merely *near*;
- *unrelated networks*: the servers' addresses resolve into different ranges, a /16 for
  IPv4 and a /32 for IPv6, **and** they're under different names. 1,000 servers at one
  hosting company count as one, and so do `a.example.org` and `b.example.org` wherever
  they're hosted. The name is the last two labels, or the last three under a name many
  people's servers share, such as a dynamic-DNS name or `co.uk`. Being related carries
  over: a server on one's network and under another's name makes all three one. A server
  whose address can't be resolved doesn't count. A server reached through a buoy goes by
  the group the buoy puts it in ([page 12](12-buoys.md)), and by no name; one the buoy
  gives no group doesn't count.

This is only what a server can see for itself. One person running servers on different
networks under different names looks unrelated; what holds that back is the cost of
standing, earned by each server by itself over weeks, and lost by each at its first
mismatches.

Three is the reference server's figure; a server may ask for more, never fewer than two.

**Where servers with standing differ, nothing is agreed.** If any server with standing
gives an answer to the key that is *different* from the others' (not merely *near*), the
key has no agreed answer, whichever side is bigger. The server asks the source itself, as
it would have without the network. So three servers that earned standing and then lie
together can't outvote the honest ones. The most a server with standing can do by lying is
make others look things up themselves, until its own answers are checked and it's stopped.

What a server does with an agreed answer is its own business. The reference server is
cautious with it:

- it is only ever for what an album's tags hold (genres, dates, labels, release types),
  never for titles;
- it is offered to the admin for review unless the admin chooses to have blanks filled
  with it, and it never replaces what is there;
- the agreeing servers' answers stay subject to the daily checks, so an agreed answer
  that is wrong is found like any other and counts against each server that shared it;
- the source's own answer takes its place the moment the server has it;
- when a server that agreed loses its standing or is stopped, the agreement is worked
  out again without it.

## More servers, more time, more sure

An agreed answer becomes **established** when:

- five servers with standing, on unrelated networks, give it alike;
- each of those five answers has been held by the judging server for 30 days; and
- none of them is doubted (below).

Those days are time in which the judging server's checks, and every other server's,
could have found the answer wrong and said so.

**What counts as evidence** is a server having asked the source itself. A check is that
too: what a server finds when it checks becomes its own answer, which it shares with others
in its buckets like any other. A copy of another server's answer is nobody's evidence,
which is why buckets hold only what a server fetched itself.

"Held for 30 days" is measured from when the judging server first got that answer
from that server, by its own clock. Getting the same answer again doesn't start the time
over; a changed answer does. The `fetched` a claim states is not used for this: a server
could state any date.

The reference server puts an established answer in where a tag is blank, if its admin
chose "fill blanks" for the network; an answer that is only agreed is offered for review
whatever the rule.

## Doubts

A server whose own check found another server's answer wrong tells the servers it meets.
The answer to a meeting ([page 7](07-humpback-network.md)) may carry:

```json
"doubts": [
  { "key": "release/5b11f4ce-a62d-471e-81fc-a69a8278c7da",
    "maker": "<key id of the server whose answer didn't match>",
    "pack": "<the name of the pack it came in>" }
]
```

At most 20, the newest first, from the last 14 days. `pack` may be left out; when
it's there, the teller keeps that pack as evidence and shares it on request
([below](#proof)).

- **First-hand only.** A server tells of mismatches its own checks found. It never passes
  on a doubt it merely heard. So a doubt travels no faster than real lookups confirm it.
- **Acted on, not believed.** A server hearing a doubt from a server with standing sets
  that maker's answer to that key aside: it counts towards no agreement. It then asks the
  source itself, ahead of its other checks, and judges the answer by what it finds. Nothing
  counts against the maker on another server's word.
- **From a server without standing, a doubt is ignored.**
- A made-up doubt costs the hearer one lookup it would have made anyway, and changes
  nothing else. A server should cap how many doubted answers it checks at a time (the
  reference server: five a run).

A doubt raised by an honest edit at the source is no accusation: the hearer's own check
decides, and *near* is never held against anyone.

## Proof

A claim says when the source was asked (`fetched`, [page 6](06-metadata.md)), and one
lookup has one answer. So **two packs signed by one server that give different answers to
the same key, asked at the same address at the same `fetched`**, are proof that it lied
to someone. No lookup is needed, and the proof needs no trust in whoever holds it: anyone
with the two packs and the server's key can check it. Different means different as the
checks judge it: answers off by a spelling, an accent, or a date's exactness are no proof.

A server must therefore never sign two answers for one lookup. Reading an old answer
again in another way (after an upgrade, say) means asking the source again.

**Found** in three ways:

- a server gives another an answer to a lookup it already answered for it, but different;
- a doubt's pack is put beside an answer held from the same server for the same key;
- a server is told of a proof.

**What it does.** The server proved to lie is stopped at once, whatever its record and
standing: nothing more is asked of it or answered to it, and what it shared is removed.
Both packs are kept.

**Told on.** Unlike a doubt, a proof may be passed on, by anyone. The answer to a meeting
may carry up to five, the newest first, from the last 30 days:

```json
"proofs": [
  { "key": "country/…", "maker": "<key id>", "packs": ["<pack name>", "<pack name>"] }
]
```

A server may hear of a proof it doesn't hold, about a server it knows other than the
teller or itself. It then asks the teller for the packs, checks them against the maker's
key as it knows it, and acts on them only if they prove it. It asks for four packs a
meeting at most, so a server telling of made-up proofs costs it one request.

```
POST /federation/open/packs
```

signed like a meeting, with the asker's key in the body (`key`) and `want`, up to four
pack names. The answer is those packs, exactly as signed:

```json
{ "packs": [{ "pack": "<the pack's text>", "signature": "<base64>" }] }
```

Only packs kept as evidence of a mismatch or as part of a proof are shared; any other is
left out. It is part of the meeting's exchange (one request follows a meeting), and what's
shared counts against the day's budget. The answers are:

- `404` when the server doesn't take part;
- `400` when it isn't such a request;
- `401` when it isn't signed as it should be;
- `403` to a server it has stopped;
- `429` with `Retry-After` when there's no place this round, or the day's budget is spent.

## Three attacks

What the rules above are for. The reference server's trial script
(`backend/scripts/open_network_trial.py`) runs all three between real servers.

- **A burst of new servers** that all say the same wrong thing. None has standing. So
  their answers are agreed by nobody, however many they are and however long they're held.
  They aren't in the network's figures ([page 10](10-census.md)), and they can't fill the
  places kept for a key against servers with standing. Their answers are checked like any
  others, and each is stopped at its third mismatch.
- **A server that earns standing, then lies.** While it stands, whatever it says
  differently from the others with standing is agreed by nobody. Five mismatches in
  14 days stop it, whatever its record.
- **A server that tells different servers different things.** Each server judges what it
  was itself told, against the source. The servers it lied to stop it. If it gave the
  same lookup two ways, the doubt's pack beside an answer held elsewhere is proof
  ([above](#proof)), and the proof stops it everywhere it's told, even where it told the
  truth. A server careful to give each lie its own `fetched` leaves no proof, and is
  stopped by the checks of those it lied to.

Not covered:

- A server that surrounds a new one so that it never hears of honest servers. The new one
  then agrees on nothing, and looks everything up itself, which is where it started.
- Enough servers earning standing honestly over weeks, on unrelated networks, to then lie
  alike about a key no honest server with standing holds an answer to.

The second is why the reference server only offers agreed answers for review, and fills
blanks only with what is established.

## Still to come

- **A long-standing server among those that agree:** requiring that one of the three has
  had standing for months, so that servers set up together can't agree by themselves.
  Left for a later draft: a young network would agree on nothing for its first months.
- **A bigger number for what can never be checked:** similar artists, styles, and moods
  ([page 6.2](06-metadata/2-said.md)) and texts no source can be asked about have only agreement to
  go on, so five networks instead of three is the likely figure. Left for a later draft.
