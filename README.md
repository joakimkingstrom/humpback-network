<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="branding/svg/humpback-network-lockup-dark.svg">
    <img src="branding/svg/humpback-network-lockup-light.svg" alt="Humpback network" width="420">
  </picture>
</p>

# The Humpback network

How Humpback music servers talk to each other, written down so that other software can
take part.

[Humpback](https://gethumpback.app) is a self-hosted music server. Two servers can be paired
by their admins and then share what they have looked up (metadata from sources like MusicBrainz, so each
thing is looked up once between them) and, between friends, let named people play from each
other's libraries. There is no central service: no directory, no accounts anywhere but on
your own server, nothing the network stops working without.

**What it's for.**

- **Going easy on the sources.** Sources like MusicBrainz and fanart.tv are kept going by
  their communities, and every music server leans on them. On the network they stay what
  they are, the source of truth: every answer began at one of them and is checked against
  it. What they're spared is handing the same answer to every server that asks. A thing is
  looked up once, and then travels from server to server.
- **Making a music server of your own easier to keep.** What one server has looked up,
  the next needn't. A new library fills in faster, a server asks less and waits less, and
  the work one self-hoster's server has done is there for the rest.
- **Making something good to listen with, together.** People who run their own music
  servers, helping each other to a way of listening that is theirs: a library that's
  yours, with what a streaming service gives you besides (knowing what's out there,
  what's on near you, what you're missing) coming from each other, not from a company
  that decides what gets heard and what an artist is paid for it.
- **Sharing what the music sounds like.** Working out what a track sounds like takes a
  computer a while. Done once, it can be passed on, and so can what people have taught
  their servers about sound, so that everyone's radios and playlists get better for it.
  Between friends' libraries the analysis travels today; the rest is where this is going.

This repository holds the specification, worked examples and a small checker. It is for
anyone writing a server, a plug-in or a tool that speaks the same protocol.

## Status: draft 0.1

This describes what Humpback does today, between servers whose admins have paired them. It
is a draft: nothing here is frozen, and parts will change before the network opens to
servers that haven't been paired. Each page says what is in use and what is only planned.

| Page | What | State |
|---|---|---|
| [1. Servers and keys](spec/01-servers-and-keys.md) | A server's key, its id, and what it says of itself | In use |
| [2. Pairing](spec/02-pairing.md) | Invite links, ending a pairing, changing a key | In use |
| [3. Signed requests](spec/03-signed-requests.md) | How every request between servers is signed and checked | In use |
| [4. Limits](spec/04-limits.md) | Requests an hour, "busy, try later" | In use |
| [5. Metadata](spec/05-metadata.md) | Claims, signed packs, summaries, passing on, checks | In use |
| [6. Rounds](spec/06-rounds.md) | How news spreads through a large network | The rules; in use for finding servers (page 8) |
| [7. Shared libraries](spec/07-shared-libraries.md) | Playing from a friend's library | In use; page still to be written |
| [8. humpback.network](spec/08-humpback-network.md) | Servers finding each other without being paired | In use for finding each other |
| [9. Earned trust](spec/09-earned-trust.md) | Answers by the bucket, checks, standing, stopping a server | In use |
| [10. The network's figures](spec/10-census.md) | Each server's signed record of itself, and counting different tracks without lists, also between paired servers | In use, as each server's own view; between paired servers built, not yet tried |
| [11. Names](spec/11-names.md) | A name under `humpback.network` for a server that asks, and its own https certificate | Written, not yet running |
| [12. The network's map](spec/12-map.md) | A shared map of sound, each server's signed record of its library's shape, and gaps, also between paired servers | In use, as each server's own view; between paired servers built, not yet tried |
| [13. Gigs](spec/13-gigs.md) | Gigs people chose to share, in each server's signed record, also between paired servers | In use; between paired servers built, not yet tried |
| [14. Records passed on](spec/14-records.md) | How the figures, the map and gigs travel: each server passes on the signed records it holds | In use |
| [15. The sound analysis](spec/15-analysis.md) | Servers giving each other what they worked out about a recording's sound, by named models, checked at home, on humpback.network and between paired servers; what listeners taught the dials, as a direction, on both too | Built, not yet tried between real servers |
| [16. Similar artists, styles, moods and popularity](spec/16-said.md) | What no source can be asked about, used only where several servers with standing say the same; between paired servers, one server's word | Built, not yet tried between real servers |
| [17. Biographies, reviews and ratings](spec/17-texts.md) | Texts from a source like Wikipedia, used only where several servers with standing give the very same one, then checked against the source; how sources rate albums, agreed with a margin; between paired servers, one server's word, texts still checked | Built, not yet tried between real servers |
| [18. Echoes](spec/18-echoes.md) | Relays: servers with no address reach each other through a service they connect out to, sealed so it can't read them | Written and built, not yet running |

## Examples

[`examples/vectors.json`](examples/vectors.json) has test keys, two signed requests with
their signature bases, a meeting on humpback.network, a signed pack, a pack passed on, a
pack of analysis, a summary and a key change.
[`examples/verify.py`](examples/verify.py) checks all of them with only the `cryptography`
package:

```sh
pip install cryptography
python examples/verify.py
```

An implementation that builds the same signature bases and accepts the same signatures
reads and signs as this specification says.

## The site

[humpback.network](https://humpback.network) is this specification as a site. It is made
from these files on every change (`site/`): nothing is written twice.

```sh
cd site && npm install && npm run dev
```

## Principles

- **Self-hosted, with no centre.** Nothing here needs a service anyone else runs.
- **A server proves who it is with its key,** never with an address or a certificate.
- **Whoever asked the source vouches for the answer.** Metadata travels in packs signed by
  the server that looked it up, and keeps that signature however many servers pass it on.
- **Nobody is believed blindly.** What comes from another server is read strictly and
  checked against the source at random.
- **Music is never copied between servers.** Libraries are shared with named people, as
  streams, and only between servers whose admins paired them.
- **Each server looks after itself.** Limits are enforced by the server they protect.

## Conventions

- JSON, UTF-8. Times are ISO 8601 with a time zone. Keys and signatures are standard base64
  (with padding). Hashes are SHA-256, in lower-case hex.
- "Must", "should" and "may" mean what they usually mean in specifications.
- All paths are relative to a server's address, which may include a path of its own
  (`https://example.org/music`). Signatures cover the path without it.

## Licence

The specification and everything else written here is under
[Creative Commons Attribution 4.0](LICENSE): use it, change it and build on it, for any
purpose, as long as you say where it came from. The code and data in [`examples/`](examples/)
are under the [MIT licence](examples/LICENSE).
The logos in [`branding/`](branding/) are not: they are under their own
[brand licence](branding/LICENSE), which lets anyone use them for the Humpback network but not
for anything else. Software that takes part may show them to say so: see
[`branding/README.md`](branding/README.md) for the marks and which to use where.

Neither puts any condition on software that implements the protocol. Humpback itself is
under the GNU AGPL; a server written from this text doesn't have to be.
