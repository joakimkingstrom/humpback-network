// The buoy's work, apart from Cloudflare: letting a server in, passing messages between
// servers, counting what each sends, and what it shows of itself (spec page 13).
//
// It never reads what it passes on, and keeps nothing about who sends to whom: only each
// key's counts for today, nonces for ten minutes, and when the servers that want introducing
// were first and last connected, so it can introduce them to each other.

import type { Signer } from './signed'

export const TO = 'buoy'
const HEAD = 21 // kind (1), key id (16), number (4)
const MOST_SEALED = 8 * 1024 * 1024
const MOST_TEXT = 1024
const NONCE_KEPT = 10 * 60 * 1000
const FLUSH_AFTER = 60 * 1000
const BOX_SIGNED = new TextEncoder().encode('humpback-echo-box:')
const KEY_ID = /^[0-9a-f]{32}$/
const DAY = 24 * 60 * 60 * 1000
const MOST_MET = 3 // servers in one introduction
const LONG_KNOWN = 30 * DAY
const KNOWN = 7 * DAY
const LET_GO = 3 * DAY // a server not connected for this long is forgotten

/** A connected server, as kept with its connection. */
export interface Peer {
  keyId: string
  key: string
  box: string
  boxSignature: string
  group: string | null // the network it connects from, as a group only (`group`)
  open?: boolean // it wants introducing: it's introduced to others, and others to it
}

/** When a server that wants introducing was first and last connected. */
interface Seen {
  first: number
  last: number
}

export interface Socket {
  send(data: string | ArrayBuffer | Uint8Array): void
}

/** The connections the buoy holds. */
export interface Sockets {
  find(keyId: string): { socket: Socket; peer: Peer } | undefined
  count(): number
  peers(): Peer[]
}

/** Where the buoy keeps the little it keeps (the Durable Object's storage). */
export interface Store {
  get<T>(key: string): Promise<T | undefined>
  put(key: string, value: unknown): Promise<void>
  delete(keys: string[]): Promise<void>
  list<T>(prefix: string): Promise<Map<string, T>>
}

export interface Limits {
  messagesADay: number
  bytesADay: number
  connectsADay: number
  mostConnected: number
  build: string
}

export class Refused extends Error {
  constructor(
    readonly status: number,
    detail: string,
  ) {
    super(detail)
  }
}

interface Used {
  messages: number
  bytes: number
  connects: number
}

interface Counts {
  day: string
  keys: Record<string, Used>
}

const day = (now: number) => new Date(now).toISOString().slice(0, 10)

function unb64(text: string): Uint8Array | null {
  try {
    return Uint8Array.from(atob(text), (c) => c.charCodeAt(0))
  } catch {
    return null
  }
}

const hex = (bytes: Uint8Array) => [...bytes].map((b) => b.toString(16).padStart(2, '0')).join('')
const unhex = (text: string) => Uint8Array.from(text.match(/../g) ?? [], (pair) => parseInt(pair, 16))

/** Whether a box key was signed by the network key it comes with. */
export async function boxSigned(key: string, box: string, signature: string): Promise<boolean> {
  const [rawKey, rawBox, rawSignature] = [unb64(key), unb64(box), unb64(signature)]
  if (rawKey?.length !== 32 || rawBox?.length !== 32 || rawSignature?.length !== 64) return false
  try {
    const imported = await crypto.subtle.importKey('raw', rawKey, { name: 'Ed25519' }, false, ['verify'])
    return await crypto.subtle.verify('Ed25519', imported, rawSignature, new Uint8Array([...BOX_SIGNED, ...rawBox]))
  } catch {
    return false
  }
}

export class Hub {
  private counts: Counts | null = null
  private dirty = false

  constructor(
    private readonly limits: Limits,
    private readonly store: Store,
    private readonly sockets: Sockets,
    /** Asks for `flush` to be called within a minute or so. */
    private readonly later: (at: number) => void,
  ) {}

  private async today(now: number): Promise<Counts> {
    if (!this.counts) this.counts = (await this.store.get<Counts>('counts')) ?? { day: day(now), keys: {} }
    if (this.counts.day !== day(now)) {
      this.counts = { day: day(now), keys: {} }
      this.touch(now)
    }
    return this.counts
  }

  private used(counts: Counts, keyId: string): Used {
    counts.keys[keyId] ??= { messages: 0, bytes: 0, connects: 0 }
    return counts.keys[keyId]
  }

  private touch(now: number) {
    if (this.dirty) return
    this.dirty = true
    this.later(now + FLUSH_AFTER)
  }

  /** Whether a server may connect. Throws `Refused` when it may not. */
  async admit(
    signer: Signer,
    box: string,
    boxSignature: string,
    now: number,
    from: string | null = null,
    open = false,
  ): Promise<Peer> {
    if (!(await boxSigned(signer.key, box, boxSignature))) throw new Refused(401, 'Not signed as it should be.')
    const nonce = `n:${signer.nonce}`
    if ((await this.store.get<number>(nonce)) !== undefined) throw new Refused(401, 'Not signed as it should be.')
    await this.store.put(nonce, now + NONCE_KEPT)
    this.touch(now)
    const used = this.used(await this.today(now), signer.keyId)
    if (used.connects >= this.limits.connectsADay) throw new Refused(429, 'Connected too often today.')
    if (used.messages >= this.limits.messagesADay || used.bytes >= this.limits.bytesADay) {
      throw new Refused(429, "Today's allowance is used up.")
    }
    if (!this.sockets.find(signer.keyId) && this.sockets.count() >= this.limits.mostConnected) {
      throw new Refused(503, 'This buoy is full.')
    }
    used.connects += 1
    if (open) {
      const seen = await this.store.get<Seen>(`k:${signer.keyId}`)
      await this.store.put(`k:${signer.keyId}`, { first: seen?.first ?? now, last: now })
    }
    return { keyId: signer.keyId, key: signer.key, box, boxSignature, group: await this.group(from), open }
  }

  /** Which network an address connects from, as a group and nothing more: the same for
   * addresses in one /16 (IPv4) or /48 (IPv6), told apart by a keyed hash whose key never
   * leaves the buoy. Servers use it to tell whether others are unrelated (spec page 9);
   * nobody can tell the address from it. Null when the address can't be read. */
  async group(address: string | null): Promise<string | null> {
    const range = address ? rangeOf(address) : null
    if (range === null) return null
    let secret = await this.store.get<string>('group-key')
    if (secret === undefined) {
      secret = hex(crypto.getRandomValues(new Uint8Array(32)))
      await this.store.put('group-key', secret)
    }
    const key = await crypto.subtle.importKey('raw', unhex(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign'])
    const mac = new Uint8Array(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(range)))
    return hex(mac.slice(0, 8))
  }

  /** The first thing a connected server is told: what it may use today. */
  async hello(keyId: string, now: number): Promise<string> {
    const used = this.used(await this.today(now), keyId)
    const resets = new Date(`${day(now)}T00:00:00Z`)
    resets.setUTCDate(resets.getUTCDate() + 1)
    return JSON.stringify({
      hello: {
        key_id: keyId,
        allowance: { messages: this.limits.messagesADay, bytes: this.limits.bytesADay },
        used: { messages: used.messages, bytes: used.bytes },
        resets: resets.toISOString().replace('.000Z', 'Z'),
      },
    })
  }

  /** A message from a connected server: passed on, or answered. */
  async message(from: Peer, data: string | ArrayBuffer | Uint8Array, reply: Socket, now: number): Promise<void> {
    const size = typeof data === 'string' ? data.length : data.byteLength
    const used = this.used(await this.today(now), from.keyId)
    this.touch(now)
    const refuse = (why: string, to: string | null = null, kind: number | null = null, id: number | null = null) =>
      reply.send(JSON.stringify({ refused: { to, kind, id, why } }))

    if (typeof data === 'string') {
      let asked: unknown
      try {
        asked = data.length <= MOST_TEXT ? JSON.parse(data) : null
      } catch {
        asked = null
      }
      if (asked !== null && typeof asked === 'object' && 'introduce' in asked) {
        if (this.over(used, size)) return refuse('allowance')
        this.count(used, size)
        const picked = await this.introduce(from, now)
        reply.send(JSON.stringify({ introduced: picked.map(foundOf) }))
        return
      }
      const look = (asked as { look?: unknown } | null)?.look
      if (typeof look !== 'string' || !KEY_ID.test(look)) return refuse('malformed')
      if (this.over(used, size)) return refuse('allowance', look)
      this.count(used, size)
      const there = this.sockets.find(look)
      reply.send(JSON.stringify(there ? { found: foundOf(there.peer) } : { away: look }))
      return
    }

    const bytes = data instanceof Uint8Array ? data : new Uint8Array(data)
    if (bytes.length < HEAD) return refuse('malformed')
    const kind = bytes[0] as number
    const to = hex(bytes.subarray(1, 17))
    const id = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).getUint32(17)
    if (kind !== 1 && kind !== 2) return refuse('malformed', to, kind, id)
    if (bytes.length > HEAD + MOST_SEALED) return refuse('too large', to, kind, id)
    if (this.over(used, size)) return refuse('allowance', to, kind, id)
    this.count(used, size)
    const found = this.sockets.find(to)
    if (!found) return refuse('away', to, kind, id)
    const passed = new Uint8Array(bytes)
    passed.set(unhex(from.keyId), 1)
    try {
      found.socket.send(passed)
    } catch {
      refuse('away', to, kind, id)
    }
  }

  /** Up to three connected servers that want introducing, never the asker: one first
   * connected more than thirty days ago, one seven to thirty days ago, and one at random,
   * from different networks where it can. A burst of new servers can't fill an answer. */
  async introduce(asker: Peer, now: number): Promise<Peer[]> {
    const seen = await this.store.list<Seen>('k:')
    const others = this.sockets.peers().filter((peer) => peer.open && peer.keyId !== asker.keyId)
    const age = (peer: Peer) => now - (seen.get(`k:${peer.keyId}`)?.first ?? now)
    const picked: Peer[] = []
    const groups = new Set<string>()
    const take = (pool: Peer[]) => {
      const left = pool.filter((peer) => !picked.includes(peer))
      const apart = left.filter((peer) => peer.group === null || !groups.has(peer.group))
      const from = apart.length ? apart : left
      if (!from.length || picked.length >= MOST_MET) return
      const peer = from[Math.floor(Math.random() * from.length)] as Peer
      picked.push(peer)
      if (peer.group !== null) groups.add(peer.group)
    }
    take(others.filter((peer) => age(peer) > LONG_KNOWN))
    take(others.filter((peer) => age(peer) >= KNOWN && age(peer) <= LONG_KNOWN))
    while (picked.length < Math.min(MOST_MET, others.length)) take(others)
    return picked
  }

  private over(used: Used, size: number) {
    return used.messages + 1 > this.limits.messagesADay || used.bytes + size > this.limits.bytesADay
  }

  private count(used: Used, size: number) {
    used.messages += 1
    used.bytes += size
  }

  /** Today's counts kept, nonces past their ten minutes let go, and servers that want
   * introducing forgotten three days after they were last connected. */
  async flush(now: number): Promise<void> {
    const counts = await this.today(now)
    this.dirty = false
    await this.store.put('counts', counts)
    const nonces = await this.store.list<number>('n:')
    const gone = [...nonces].filter(([, until]) => until <= now).map(([key]) => key)
    const seen = await this.store.list<Seen>('k:')
    for (const peer of this.sockets.peers()) {
      const was = seen.get(`k:${peer.keyId}`)
      if (peer.open && was) {
        was.last = now
        await this.store.put(`k:${peer.keyId}`, was)
      }
    }
    gone.push(...[...seen].filter(([, was]) => was.last < now - LET_GO).map(([key]) => key))
    if (gone.length) await this.store.delete(gone)
    // (Connected servers are marked seen whenever this runs, so one is only let go once
    // it has been away three days.)
    if (nonces.size > gone.filter((key) => key.startsWith('n:')).length) this.touch(now)
  }

  /** What anyone may see of the buoy: never a key id or an address. */
  async stats(now: number) {
    const counts = await this.today(now)
    const all = Object.values(counts.keys)
    return {
      service: 'humpback buoy',
      build: this.limits.build,
      about: 'humpback.network, page 13 of the specification: Buoys',
      connected: this.sockets.count(),
      today: {
        keys: all.length,
        messages: all.reduce((sum, used) => sum + used.messages, 0),
        bytes: all.reduce((sum, used) => sum + used.bytes, 0),
      },
    }
  }
}

/** What the buoy says of a connected server: what lets the asker check its box key itself. */
function foundOf(peer: Peer) {
  return {
    key_id: peer.keyId,
    key: peer.key,
    box: peer.box,
    box_signature: peer.boxSignature,
    group: peer.group ?? null,
  }
}

/** The range an address is in: its /16 for IPv4, its /48 for IPv6 (as text). */
export function rangeOf(address: string): string | null {
  const v4 = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(address)
  if (v4) {
    const parts = v4.slice(1).map(Number)
    return parts.every((n) => n <= 255) ? `${parts[0]}.${parts[1]}.0.0/16` : null
  }
  if (!/^[0-9a-f:]+$/i.test(address) || address.split('::').length > 2) return null
  const [head, tail] = address.toLowerCase().split('::')
  const front = head ? head.split(':') : []
  const back = tail === undefined ? [] : tail ? tail.split(':') : []
  const groups = tail === undefined ? front : [...front, ...Array(8 - front.length - back.length).fill('0'), ...back]
  if (groups.length !== 8 || groups.some((g) => !/^[0-9a-f]{1,4}$/.test(g))) return null
  return `${groups.slice(0, 3).map((g) => parseInt(g, 16).toString(16)).join(':')}::/48`
}
