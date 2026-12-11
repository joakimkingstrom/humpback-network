# 4. Limits

*In use.*

Each server protects itself. No limit depends on another server behaving.

## Requests an hour

A server answers each paired server a set number of requests an hour (600 unless its admin
changes it; 0 answers nothing). Requests that come many at a time by their nature (a
picture, a link to play a track) have an allowance of their own, twenty times that.

## Busy, try later

Over the limit, the answer is:

```
429 Too Many Requests
Retry-After: <seconds>
```

`Retry-After` is the number of seconds until a request will be answered again. A server
may also answer `503` with `Retry-After` when it is busy for any other reason.

A server that receives `429` or `503` from another server:

- **must not** ask it again before `Retry-After` seconds have passed, for anything that can
  wait (metadata, catalogues, analysis);
- **should** add a random extra of up to half that time, so that servers turned away
  together don't all return together;
- when there is no `Retry-After`, or it can't be read, waits five minutes;
- need not wait longer than a day, whatever it was told;
- **may** still ask for what a person is waiting for (a track to play, saying hello).

A server that keeps asking is within its rights to be answered `429` every time.
