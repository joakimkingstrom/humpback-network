# Through friends

*A proposal, 13 December 2026. Not part of the specification, and nothing here is built.
Its companion, [Out of sight](out-of-sight.md), is about servers keeping where they are to
themselves.*

Paired servers already trust each other. This proposal makes pairing the network:
what humpback.network was to carry between strangers travels between paired servers
instead, and on from them to theirs. So it can cross the whole network while only ever
going between servers whose admins chose each other. humpback.network itself stays built
and switched off until there's a reason to open it.

## The idea

A group of five paired servers. One of them is also paired with a group of three, and one
of those with a group of four, and so on. Each server only ever talks to the servers it's
paired with. What one server looks up or works out reaches its friends, then theirs, then
theirs: a little later at each step, always under its maker's signature, and never with
anyone's address.

Pairing needn't mean sharing a library. Two admins who trust each other pair their
servers to pass on the sound analysis and what's hard to look up. Playing from each
other's libraries stays a switch of its own, as it is today: pairing shares nothing by
itself ([page 4](../spec/04-pairing.md)).

## What's there already

- **Pairing, signed requests and limits** ([pages 4 to 4](../spec/04-pairing.md)).
- **Metadata passed on** ([page 6](../spec/06-metadata.md#passing-on)). A server gives
  its friends what it looked up itself, and what it took from its other friends once it
  has held it for the days they ask for (`held`). Each pack goes exactly as its maker
  signed it, with the sender's word for since when it has had it. What's taken this way
  counts as the sender's: a wrong one counts against the friend it came from.

That last part is the whole idea, for one kind. This proposal does the same for the rest.

## Every kind between friends

The kinds humpback.network carries become kinds that paired servers exchange too:

| Kind | Page | Between friends today | Can it be checked? |
|---|---|---|---|
| Metadata | 5 | Yes, and passed on | Against the source |
| Sound analysis | 15 | Only with a shared library | At home, once the server's own analyser hears the track |
| Biographies and reviews | 17 | No | Against the source |
| Ratings | 17 | No | No |
| Similar artists, styles, moods, popularity | 16 | No | No |
| What listeners taught the dials | 15 | No | No |
| Gigs | 13 | No | No |
| Figures and the map | 10, 12 | No | No |

They're exchanged the way metadata is: first a summary of what the friend holds, then a
request for what's wanted, by key, then signed packs. Asking a friend by key tells it
what you hold. That is already so for metadata, and a friend is someone you'd tell.

What that needs:

- **Everything that can be passed on is signed by its maker.** Analysis, texts, ratings
  and the rest travel in packs of their kind, signed the way metadata packs are (over
  `humpback-analysis:` and the pack's text, and so on). Records (figures, map, gigs)
  already are signed.
- **A switch for each kind and each friend**, on both sides: what to give it, and what to
  take from it. Today taking metadata is off until the admin says so, and giving needs no
  switch. The analysis is large, so it may want a switch for giving too.

## Passed on, a step at a time

Every kind is passed on by page 6's rules:

- only once the server has held it for as long as the friend asking wants (a default for
  each kind: perhaps a week for metadata and two for analysis);
- only if it still takes from the friend it got it from, and has found nothing wrong in
  it;
- never back to its maker, or to the friend it came from;
- with **a count of steps** from its maker in the sender's word, and never further than
  the asker allows (Humpback: four).

Two things from page 6 matter more here than they did:

- **Each server asks for itself.** A request is never sent on for somebody else: a server
  gathers what its own library needs, and passes on from what it holds. So nobody further
  away learns who wanted what, and a maker never learns who uses what it made.
- **What you take from a friend is your friend's word.** A wrong pack counts against the
  friend it came from, wherever it was made. A friend that passes on too much that's
  wrong isn't taken from until the admin says so. Sorting that out is a conversation
  between two people who know each other, not a judgement among strangers.

And, per maker: a server whose own check finds a maker's pack wrong stops taking that
maker's packs, through whichever friend they come. It tells its friends, as a *doubt*
([page 9](../spec/09-earned-trust.md#doubts)): first-hand only, acted on by checking, never
simply believed.

Because each server asks only for what its own library needs, things travel along chains
of libraries that hold them. Well-known music crosses the network quickly. Little-known
music goes only as far as the friends who have it, unless a bridge (below) carries it.

## What can't be checked

Ratings, similar artists, styles, moods, popularity, dial directions, gigs and figures
have no source to check against. To begin with they travel **one step only**: a friend's
own word, never passed on. A value is used when two friends say it (the admin may choose
one), only where the library has nothing of its own, and it's marked as coming from
friends. Going further is for later, once it's clear how they behave.

## The analysis

The analysis is what's worth most here: days of a computer's work, done once.

- **A friend's own analysis** is taken as [page 6.1](../spec/06-metadata/1-analysis.md) says, and
  checked when this server's analyser hears the track (*right*, *mismatch*, or nothing
  either way). It counts for or against the friend.
- **Passed on** is analysis of tracks the passing server hasn't analysed itself (if it
  had, it would give its own). So the analysis reaches servers without an analyser,
  through other servers without one, from the few that run one.
- **A server that can't check** (it has no analyser) uses passed-on analysis only when two
  makers' numbers agree (a cosine of 0.9 or more, as page 6.1 has it), or when it came
  straight from a friend who made it.

## When only one side can reach the other

Many servers at home can't be reached at all. Pairing already works one way: the server
with the address never needs to call back
([page 1](../spec/01-servers-and-keys.md#reaching-each-other)). Giving doesn't, though,
since today a server only gives when it's asked. So:

- **Wants ride on answers.** When a server answers a friend it can't reach, it may say
  what it would like from it: keys of a kind, or whole buckets.
- **Gifts ride on requests.** The friend's next request carries the packs for those keys
  (`POST /federation/give`, signed, with the packs as page 6's answers carry them).

That's enough for a server with no address to give as well as take, both to friends and
to bridges.

## Islands, and bridges

Groups of friends will mostly be islands: five servers here, three there, and nobody
paired across. Most will stay that way unless something joins them up. Freenet set out
as a network of friends only and added a way to meet strangers, because too few people
had friends on it to connect.

**A bridge** is a server that many groups pair with, to join them up. It's what you
called a humpback proxy-server.

- **It holds no library.** It takes widely from every server paired with it (whole
  buckets, not just what one library needs), holds it for the wait, and passes it on to
  all of them. So what one island makes reaches the others a step later, little-known
  music included.
- **It's careful whom it believes.** A bridge is paired with servers it doesn't know, so
  it treats them as humpback.network treats strangers
  ([page 9](../spec/09-earned-trust.md)). It takes from a new server and checks some of
  its answers against the source each day. It passes nothing of that server's on until
  the server has *standing*: fifty answers that matched the source, over three weeks. It
  checks more often than an ordinary server, since what it passes on reaches many. A
  server that lies is stopped, and what it gave is taken out.
- **It passes on only what can be checked, or what's agreed**: metadata and texts checked
  against their sources, and analysis only where two makers with standing agree. Nothing
  that can't be checked.
- **It tells nobody where anybody is.** What it passes on names makers by their keys:
  no address and no name. Servers paired with the same bridge never learn of each other
  unless they pair themselves.
- **To the servers paired with it, it's a friend like any other.** A wrong pack from it
  counts against it, and a bridge that passes on what's wrong is soon taken from by
  nobody.

So humpback.network's machinery (standing, checks, stopping, agreement) does its work
inside the bridges, the one place where servers meet strangers. Every other server deals
only with its friends and with the bridges it chose.

**Pairing with a bridge.** A bridge may have a **standing invite**: one link that many
servers can use (page 4's links are good once). A server needs no address of its own to
pair with a bridge, and gives to it by gifts on its requests. If it also asks through a
proxy ([Out of sight](out-of-sight.md#3-asking-through-a-proxy)), the bridge doesn't see
its IP either.

**Bridges pair with each other**, so islands joined to different bridges are joined too.

**Who runs them.** You, to start with: a few, perhaps one in the cloud. Then anyone. A
bridge is a Humpback server in a mode of its own (no music and no people, just a page to
make invites and see who's paired), on a small virtual server. The network stays mostly
decentralised: bridges are a help, not a hub everything depends on. If they all went,
every group would carry on as it was.

**What a bridge learns**: what each server paired with it looks up (that's what it's
given), and the server's address and IP, unless it pairs with no address and through a
proxy. Its operator is trusted the way the names service's is.

## What's private, and from whom

| | Your friends | Their friends and further | A bridge you pair with |
|---|---|---|---|
| Your server's address | Yes | No | Only if you give it one |
| Your IP | Yes | No | Unless you ask through a proxy |
| What you look up | Yes | Your packs, under your key, but never your address | Yes |
| What you want | Yes | No: each server asks for itself | Yes |
| Your library | Only if shared with named people | No | No |

## Artwork between paired servers

*Added 13 December 2026.*

Servers otherwise send each other no files. Paired servers are the exception, for artwork
and images like it (album covers, artist pictures): sent directly, never through a buoy
([Out of sight, 7](out-of-sight.md#7-buoys)) and never to servers that aren't paired.

- **A switch for each pairing**, as for the other kinds: given until turned off, taken once
  turned on.
- **Asked for by key**, as texts are, and given only for images the server fetched from
  sources itself.
- **At most 5 MB an image** (a 3,000-pixel JPEG), and an allowance a day for each paired
  server.
- **Let go** when taking is turned off or the pairing ends.
- Music files never.

## The public part

humpback.network stays built and switched off. Its pieces get used: standing and checks
run the bridges, and the bucket requests are how bridges take widely. Opening it later
comes down to the parts of [Out of sight](out-of-sight.md): buoys that introduce servers,
an address and key for the network, and asking through a proxy.

## Order of work

1. **Every kind between friends, one step**: signed packs for each kind, and switches for
   each friend. The analysis first: written up in
   [page 6.1](../spec/06-metadata/1-analysis.md#between-paired-servers), and built on Humpback's
   `friends` branch (given unless switched off, taken once switched on). Then similar
   artists, styles, moods and popularity
   ([page 6.2](../spec/06-metadata/2-said.md#between-paired-servers)): one friend's word is used
   where the library has none, rather than waiting for two to agree. Then biographies,
   reviews and ratings ([page 6.3](../spec/06-metadata/3-texts.md#between-paired-servers)): one
   friend's word too, its texts held up against the source. Then what listeners taught
   the dials ([page 6.1](../spec/06-metadata/1-analysis.md#what-listeners-taught-the-dials-1)),
   gigs ([page 6.4](../spec/06-metadata/4-gigs.md#between-paired-servers)), and the figures and the
   map ([page 10](../spec/10-census.md#between-paired-servers),
   [page 11](../spec/11-map.md#between-paired-servers)). Every kind is now built on that
   branch, not yet tried between real servers.
2. **Gifts on requests**, so servers with no address can give.
3. **Passing on** for the analysis and the rest, with step counts and waits.
4. **Bridges**: Humpback's bridge mode and standing invites.
5. **Cloudflare Access between friends**, with service tokens
   ([Out of sight, 1](out-of-sight.md#1-cloudflare-access-in-front)), and **buoys** (relays) for
   friends who can't reach each other ([Out of sight, 7](out-of-sight.md#7-buoys)).

## For you to decide

- Which kinds friends give each other by default, and which need switching on.
- The waits and how many steps (a week for metadata, two weeks for the analysis, and four
  steps, say).
- Whether what can't be checked stays at one step.
- Whether you'll run bridges, where, and whether they take anyone with the standing
  invite or only servers you invite yourself.
