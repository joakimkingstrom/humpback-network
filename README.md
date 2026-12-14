<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="branding/svg/humpback-network-lockup-dark.svg">
    <img src="branding/svg/humpback-network-lockup-light.svg" alt="Humpback network" width="420">
  </picture>
</p>

# The Humpback network

How the servers of the Humpback network talk to each other, written down so that any
software can take part.

The Humpback network joins self-hosted music servers. Admins can pair two servers, which
then share what they have looked up: metadata from sources like MusicBrainz, so each thing
is looked up once between them. Between friends, paired servers can also let named people
play from each other's libraries. Servers that haven't been paired can find each other on
humpback.network. There's no central service: no directory, no accounts anywhere but on
your own server, and nothing the network stops working without.

**The aim.** Add your music to an app that speaks the network, and leave the fiddly part
to it. As long as your files or folders say which recordings they are (their MusicBrainz
IDs), the rest fills in automatically: tags, album covers, artists' pictures, logos, and
everything else that's known about the music. It comes from sources like MusicBrainz, and
from what other servers have already found. None of it is destructive. Every change is kept
as a version, so you can always see where something came from and go back to what was
there. Whatever you chose yourself comes first.

**What it's for.**

- **Going easy on the sources.** Communities keep sources like MusicBrainz and fanart.tv
  going, and every music server leans on them. On the network, they stay the source of
  truth: every answer began at one of them and is checked against it. They're spared
  handing the same answer to every server that asks. A thing is looked up once, and then
  travels from server to server.
- **Making your own music server easier to keep.** What one server has looked up, the
  next needn't. A new library fills in faster, a server asks less and waits less, and the
  work one self-hoster's server has done is there for the rest.
- **Making something good to listen with, together.** People who run their own music
  servers, helping each other to a way of listening that's theirs. A library that's yours,
  with the extras a streaming service offers (what's out there, what's on near you, and
  what you're missing). They come from each other, not from a company that decides what
  gets heard and what an artist is paid for it.
- **Sharing what the music sounds like.** Working out what a track sounds like takes a
  computer a while. Once done, servers can share it, and what people have taught their
  servers about sound, so everyone's radios and playlists get better. Between friends'
  libraries, the analysis travels today; the rest is where this is going.

This repository holds the specification, worked examples, and a small checker. It's for
anyone writing a server, a plug-in, or a tool that speaks the same protocol.

## Status: draft 0.1

This describes the network as it works today. It's a draft: nothing here is frozen, and
parts will change. Each page says what's in use and what's only planned.

| Page | What | State |
|---|---|---|
| [1. Servers and keys](spec/01-servers-and-keys.md) | A server's key, its ID, and what it says about itself | In use |
| [2. Signed requests](spec/02-signed-requests.md) | How every request between servers is signed and checked | In use |
| [3. Limits](spec/03-limits.md) | Requests an hour, "busy, try later" | In use |
| [4. Pairing](spec/04-pairing.md) | Invite links, ending a pairing, and changing a key | In use |
| [5. Shared libraries](spec/05-shared-libraries.md) | Playing from a friend's library | In use; page still to be written |
| [6. Metadata](spec/06-metadata.md) | Claims, signed packs, summaries, passing on, and checks | In use |
| [6.1. The sound analysis](spec/06-metadata/1-analysis.md) | What servers worked out about a recording's sound, by named models, checked at home; what listeners taught the dials, as a direction | Written; not yet in use between servers |
| [6.2. Similar artists, styles, and moods](spec/06-metadata/2-said.md) | What no source can be asked about, and how popular tracks are, used only where several servers with standing say the same; between paired servers, one server's word | Written; not yet in use between servers |
| [6.3. Biographies, reviews, and ratings](spec/06-metadata/3-texts.md) | Texts from a source like Wikipedia, used only where several servers with standing share the very same one, then checked against the source; how sources rate albums | Written; not yet in use between servers |
| [6.4. Gigs](spec/06-metadata/4-gigs.md) | Gigs people chose to share, in each server's signed record | In use on humpback.network; between paired servers written, not yet in use |
| [6.5. Records passed on](spec/06-metadata/5-records.md) | How the figures, the map, and gigs travel: each server passes on the signed records it holds | In use |
| [6.6. Artist pictures](spec/06-metadata/6-pictures.md) | Which of a picture source's pictures people chose for an artist, and how they showed them, counted for what's popular, never agreed on | Written; not yet in use between servers |
| [6.7. Album covers](spec/06-metadata/7-artwork.md) | Covers chosen from a cover source, sent as pictures between paired servers only, to fill gaps and as one more place to choose from | Written; not yet in use between servers |
| [7. humpback.network](spec/07-humpback-network.md) | Servers finding each other without being paired | In use for finding each other |
| [8. Rounds](spec/08-rounds.md) | How news spreads through a large network | The rules; in use for finding servers (page 7) |
| [9. Earned trust](spec/09-earned-trust.md) | Answers by the bucket, checks, standing, stopping a server, doubts, and proof from two signed packs | In use |
| [10. The network's figures](spec/10-census.md) | Each server's signed record of itself, counting different tracks without lists, and records vouched for by three servers with standing | In use, as each server's own view; between paired servers written, not yet in use |
| [11. The network's map](spec/11-map.md) | A shared map of sound, each server's signed record of its library's shape, and gaps | In use, as each server's own view; between paired servers written, not yet in use |
| [12. Names](spec/12-names.md) | A name under `humpback.network` for a server that asks, and its own https certificate | Written; not yet running |
| [13. Buoys](spec/13-buoys.md) | Servers with no address reach each other through a service they connect out to, sealed so it can't read them, and are introduced to each other there | Written; not yet running |

## Examples

[`examples/vectors.json`](examples/vectors.json) has test keys, two signed requests with
their signature bases, a meeting on humpback.network, a signed pack, a pack passed on, a
pack of analysis, a summary, and a key change.
[`examples/verify.py`](examples/verify.py) checks all of them with only the `cryptography`
package:

```sh
pip install cryptography
python examples/verify.py
```

An implementation that builds the same signature bases and accepts the same signatures
reads and signs as this specification says.

## The site

[humpback.network](https://humpback.network) is this specification as a site. It's built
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
  streams, and only between servers their admins paired.
- **Each server looks after itself.** Limits are enforced by the server they protect.

## Conventions

- JSON, UTF-8. Times are ISO 8601 with a time zone. Keys and signatures are standard base64
  (with padding). Hashes are SHA-256, in lower-case hex.
- "Must", "should", and "may" mean what they usually mean in specifications.
- All paths are relative to a server's address, which may include a path of its own
  (`https://example.org/music`). Signatures cover the path without it.
- *The reference server* is the first server written to this text. Where a page gives its
  figures (how many days, how many servers), another server may choose its own within what
  the page allows.

## Licence

The specification and everything else written here is under
[Creative Commons Attribution 4.0](LICENSE): use it, change it, and build on it, for any
purpose, as long as you say where it came from. The code and data in [`examples/`](examples/)
are under the [MIT licence](examples/LICENSE).
The logos in [`branding/`](branding/) are not: they are under their own
[brand licence](branding/LICENSE), which lets anyone use them for the Humpback network but not
for anything else. Software that takes part may show them to say so: see
[`branding/README.md`](branding/README.md) for the marks and which to use where.

Neither puts any condition on software that implements the protocol: a server written from
this text may be under any licence.
