# 5. Shared libraries

*In use between paired servers. This page is still to be written; what follows is an
outline.*

A library is shared with named people at a paired server, never with a server as a whole,
and never with servers that haven't been paired. A library may be shared with a fixed, small number of people
(ten), and a person accepts a fixed, small number of libraries (ten).

**The catalogue is copied; the music isn't.** The receiving server keeps a copy of what the
library holds, so its people can browse and search it as their own. A track is played
straight from the sharing server, with a short-lived link the receiving server asked for on
the listener's behalf. Nothing passes through the receiving server.

The requests, all [signed](02-signed-requests.md) and on a person's behalf:

| Request | What |
|---|---|
| `GET /federation/shares` | What is shared with whom at the asking server |
| `POST /federation/shares/changed` | "Who it's shared with has changed": ask again |
| `GET /federation/people` | The names its people sign in with, to choose from: only when its admin lets the asking server see them (else 403) |
| `GET /federation/people/known?name=<name>` | Whether someone there signs in with that name, case aside: asked before sharing with it |
| `GET /federation/catalogue` | Artists, albums, and tracks, a page at a time |
| `GET /federation/analysis` | The sound analysis of the library's tracks |
| `GET /federation/picture/<sha1>` | A cover or an artist's picture |
| `POST /federation/stream` | A link to play one track, good for an hour |
| `GET /federation/play/<token>` | The track itself, in byte ranges (not signed: the token is the permission) |

Their bodies and answers will be written up here.
