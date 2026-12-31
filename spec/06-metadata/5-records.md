# 6.5. Records passed on

Three things on the network are **one signed record a server**: its figures
([page 10](../10-census.md)), its library's shape ([page 11](../11-map.md)) and the gigs its
people share ([page 6.4](4-gigs.md)). This page says how they travel.

If a server shared its record only with the servers that meet it, a record would reach the
network one meeting at a time. So a server also **passes on** the records it holds of
others, exactly as they were signed. After one round two servers have a new record, then
four, then eight, among servers that trust its maker.

## The exchange

After a meeting ([page 7](../07-humpback-network.md)), the asking server may ask the same
server for records:

```
POST /federation/open/records
```

signed like a meeting, with the asker's key in the body (`key`). It is part of the
meeting's exchange: two of these requests follow a meeting without taking another place
in the round ([limits](../03-limits.md)).

**First, the list.** With no `want` in the body, the answer says what the server holds:

```json
{
  "held": {
    "census": [["<key id>", "<when it was made>"], …],
    "map":    [["<key id>", "<when it was made>"], …],
    "gigs":   [["<key id>", "<when it was made>"], …]
  }
}
```

Each kind lists at most 500 records. The server's own, when it shares one, is listed
under its own key id.

**Then, the records.** With `want`, a list of up to 40 `[kind, key id]` pairs:

```json
{ "key": "<the asker's public key>", "want": [["gigs", "<key id>"], ["census", "<key id>"]] }
```

the answer is those records, as they were signed:

```json
{
  "records": [
    { "kind": "gigs", "from": "<key id>", "record": "<the record's text>", "signature": "<base64>" }
  ]
}
```

A pair the server doesn't hold is left out. The answer holds at most about 600,000 bytes
of records (one record always goes); what's left is asked for at a later meeting, of this
server or another. What's shared counts against the sharing server's budget for the day.

The answers are:

- `404` when the server doesn't take part;
- `401` when the request isn't signed as it should be;
- `403` to a server it has stopped;
- `429` with `Retry-After` when there's no place this round, or the day's budget is spent.

## What a server passes on

- Its own records.
- Records of servers that have earned [standing](../09-earned-trust.md) with it: what it
  would itself count or show. A server it merely knows of is never vouched for this way.
- Never a record that has gone stale (30 days for the figures and the map, seven for
  gigs).

## What a server accepts

- Records of servers it **knows**: ones it has found at their address, with their key
  ([page 7](../07-humpback-network.md)). The record is checked against that key, so the
  server passing it on can't change it and can't make one up.
- Figures (`census`) of a server it has **never met**, from a server with standing with
  it: checked against the key the record carries ([page 10](../10-census.md#sharing-and-requesting)).
  Listing them vouches for them ([page 10](../10-census.md#vouched-for)). A server may keep
  only so many of these: the reference server keeps 5,000, letting the stalest go.
- A record made later than the one it holds. One that came by way of others need not be
  fetched for every small step: the reference server asks for a passed-on census record only when
  it's twelve hours newer.
- **Accepting a record doesn't mean believing it.** It's counted or shown only once its
  server has standing with the server that holds it, exactly as if it had been shared
  directly.

A server should ask for the answering server's own records first, then ones it has none
of, then the ones it is furthest behind on.

## Letting go

- A server that no longer lists a record of its own has stopped sharing it. The server
  that asked lets go of what it held of that record.
- A record that arrived by way of others stays until a newer one takes its place or it
  goes stale. So a server that wants a record gone everywhere should sign a newer one
  that says less: for gigs, a record with no gigs in it ([page 6.4](4-gigs.md)).
- A server shouldn't sign a record again when nothing in it has changed, more often than
  it must to keep it from going stale: every newer record is passed round the network.

## What this doesn't do

Records don't reach strangers. One reaches a server only through servers that trust its
maker, and is used only by servers that trust its maker themselves. The one exception is
the figures, counted on the word of three servers with standing on unrelated networks
([page 10](../10-census.md#vouched-for)). The map and gigs aren't shown that way.
