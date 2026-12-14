# 8. Rounds

*The rules are settled and tested in simulation. They are in use for one thing so far:
servers of [humpback.network](07-humpback-network.md) finding each other. Packs don't travel
in rounds yet.*

Between a handful of paired servers, each simply asks the others. A network of hundreds or
thousands needs news to spread without any server doing much. It spreads in rounds.

## The rules

- **A round is five minutes.** In each round a server picks two of its neighbours at random
  and compares notes with each: what each holds that the other lacks.
- **A server keeps about eight neighbours.** It learns of new servers only from the ones it
  chose to ask, and from its buoy's introductions, never from servers that ask it. Now and then (one exchange in ten) a new
  server takes the place of one it had.
- **A server answers at most six exchanges a round,** and any one server once. Half of
  those places are kept for its own: its neighbours, and servers that have lately brought
  it something it lacked. To the rest it answers "busy" ([limits](03-limits.md)) with the
  time until its next round.
- **A server that didn't answer at all** is left for a round, then two, then four, eight at
  most, and dropped as a neighbour after three in a row.
- **Before asking a source for something new, a server waits.** The wait is
  `most × max(0, 1 + ln(u) / ln(n))`, where `u` is random in (0, 1], `n` is roughly how
  many servers there are, and `most` is an hour. About one server in the whole network
  goes straight away and most go late, by which time the first answer has reached them.

## What the simulation showed

With these rules, on made-up networks:

| Network | Rounds until every honest server has a pack |
|---|---|
| 1,000 servers | 6 |
| 10,000 servers | 8 |
| 1,000, a fifth of them never answering | 6 |
| 1,000, a fifth of them asking fifty servers a round and giving nothing | 9 |

No server answered more than six exchanges in any round. When a thousand servers all
wanted the same new thing at once, about ten asked the source.

The simulation covers load. It does not cover servers that pass on false packs; that is
what signatures and [checks](06-metadata.md#checks) are for.
