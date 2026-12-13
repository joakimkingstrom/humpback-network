# 13. Gigs

*In use, between servers of humpback.network. Agreement about a gig, and a way to report
a wrong one, are still to come.*

Upcoming gigs that people chose to share, passed between servers.

A gig here is whatever a person chose to share: one they typed in, one from a calendar,
or one a gig service found for them. The protocol doesn't say where a gig came from and
puts no rule on it. Listings from a gig service come under that service's terms, which
often don't allow passing them on; whether to share those is for the person sharing and
the server's admin to answer for, and software should tell them so where they choose.

## A server's record

A server gathers the gigs its people share into one record and signs it:

```json
{
  "from": "56475aa75463474c0285df5dbf2bcab7",
  "gigs": [
    {
      "acts": [
        {"mbid": "a74b1b7f-71a5-4011-9441-d0b5e4122711", "name": "Radiohead"},
        {"name": "The Support"}
      ],
      "city": "Stockholm",
      "country": "SE",
      "date": "2027-03-04",
      "id": "0b7c0e6de9a44f0c8f1e7f6d2a0c9e11",
      "lat": 59.317,
      "lon": 18.074,
      "name": "Radiohead, The Support",
      "time": "20:00",
      "venue": "Debaser"
    }
  ],
  "made": "2026-12-11T21:00:00+00:00"
}
```

| Field | | What |
|---|---|---|
| `id` | Always | 8 to 32 hex characters, the same for the same gig each time the record is made |
| `date` | Always | The day it starts, `YYYY-MM-DD`, at the venue |
| `name` | Always | Up to 300 characters |
| `acts` | Always | 1 to 30, the headliner first. `name`, and `mbid` (the artist's MusicBrainz ID) when known |
| `time` | | `HH:MM`, at the venue |
| `end` | | The last day, for one that runs over several |
| `festival` | | `true` for a festival |
| `venue`, `city` | | Up to 200 characters each |
| `country` | | Two capital letters |
| `lat`, `lon` | | Where it is. Without them a reader can't tell how far it is, and may leave it out |
| `url` | | An `http` or `https` link about it |

- At most 200 gigs: the soonest. Gigs that are over are left out.
- **Nothing of who shared it**: no person's name, and nothing of where anybody is.
- The record is JSON with sorted keys and no spaces. The signature is Ed25519, by the
  server's key, over `humpback-gigs:` followed by the record's bytes.

It is given to servers that meet this one and passed on by them as it was signed
([page 14](14-records.md)), as kind `gigs`: so a gig reaches the network in a few rounds,
not one meeting at a time.

- A server signs its record again only when what's shared has changed, or once a day.
- A server that stops sharing signs a record with **no gigs**, which takes the place of
  the last one wherever that had got to.

A reader must refuse a record that isn't signed by the server named in `from`, that doesn't
read as above, or whose time has no time zone or is more than five minutes ahead. It
keeps the newest record a server.

## What a gig is worth

A gig somebody typed in can't be checked against a source, as a release can. It is only
ever the word of the server that signed it.

- Gigs are shown only from servers with [standing](09-earned-trust.md), from records no
  older than a week, and marked as shared by another server.
- The same gig told of by several servers (the same day, first act and venue) is shown
  once.
- A gig from another server is never put in a server's **own** record: that holds only
  what its own people shared. The other server's record is passed on whole, under that
  server's signature ([page 14](14-records.md)).

## Who sees what

Which gigs are near a person, and by artists they listen to, is worked out on that
person's own server from the records it holds. Nothing is asked of anybody, so no server
learns where anyone is or what they listen to.

## Between paired servers

*Added on the `proposals` branch: the first step of [Through friends](../proposals/through-friends.md).*

Paired servers ([page 2](02-pairing.md)) give each other their records too, in signed
requests ([page 3](03-signed-requests.md)), whether or not they take part in
humpback.network. Each side has a switch for each pairing, as for the analysis
([page 15](15-analysis.md#between-paired-servers)): given until the admin turns it off,
taken once the admin turns it on.

```
GET /federation/gigs
```

The answer is the server's own record, exactly as [above](#a-servers-record), signed over
`humpback-gigs:`:

```json
{ "record": "<the record's text>", "signature": "<base64>" }
```

403 when it gives the asker nothing. The request names nothing.

- **Taking**: every hour at most, read as above, signed with the paired server's own key,
  and kept when it's newer than the one held.
- **Shown** as gigs from servers with standing are: from records no older than a week,
  marked as shared by another server, once where several tell of the same gig.
- **Let go** when the admin turns taking off, or the pairing ends.
- Never passed on from there.

## Each person's choice

In Humpback each person chooses what they share: source by source (gigs they add
themselves, gigs from their calendar links, gigs a service found) and gig by gig, the
gig's own choice winning. Nothing is shared until they say so. The server's admin has a switch over all of it, and
each person can choose not to be shown other servers' gigs. Other software needn't offer
the same choices, but must not share a person's gigs without their say.
