import { readFileSync } from 'node:fs'
import { beforeEach, describe, expect, it } from 'vitest'
import { boxSigned, Hub, type Limits, type Peer, rangeOf, Refused, type Socket, type Store, TO } from '../src/hub'
import { signer } from '../src/signed'

const vectors = JSON.parse(readFileSync(new URL('../../examples/vectors.json', import.meta.url).pathname, 'utf8'))
type Who = { private_seed_hex: string; key: string; key_id: string }
const A = vectors.a as Who
const B = vectors.b as Who

const bytes = (hex: string) => Uint8Array.from(hex.match(/../g) ?? [], (pair) => parseInt(pair, 16))
const b64 = (data: ArrayBuffer | Uint8Array) => btoa(String.fromCharCode(...new Uint8Array(data)))

async function sign(who: Who, data: Uint8Array): Promise<string> {
  const pkcs8 = new Uint8Array([...bytes('302e020100300506032b657004220420'), ...bytes(who.private_seed_hex)])
  const key = await crypto.subtle.importKey('pkcs8', pkcs8, { name: 'Ed25519' }, false, ['sign'])
  return b64(await crypto.subtle.sign('Ed25519', key, data))
}

const BOX = b64(new Uint8Array(32).fill(7))
const boxSignature = (who: Who, box = BOX) =>
  sign(who, new Uint8Array([...new TextEncoder().encode('humpback-echo-box:'), ...Uint8Array.from(atob(box), (c) => c.charCodeAt(0))]))

let count = 0

/** The connecting request, signed as a Humpback server signs one. */
async function connecting(who: Who, to = TO, nonce?: string): Promise<Request> {
  const covered = ['@method', '@path', '@query', 'humpback-to']
  const params = `(${covered.map((name) => `"${name}"`).join(' ')});created=${Math.floor(Date.now() / 1000)};nonce="${nonce ?? `nonce-for-a-test-${String(count++).padStart(4, '0')}`}";keyid="${who.key_id}";alg="ed25519";tag="humpback"`
  const values: Record<string, string> = { '@method': 'GET', '@path': '/connect', '@query': '?', 'humpback-to': to }
  const base = [...covered.map((name) => `"${name}": ${values[name]}`), `"@signature-params": ${params}`].join('\n')
  return new Request('https://echo.humpback.network/connect', {
    headers: {
      upgrade: 'websocket',
      'humpback-to': to,
      'humpback-key': who.key,
      'signature-input': `hb=${params}`,
      signature: `hb=:${await sign(who, new TextEncoder().encode(base))}:`,
    },
  })
}

class Line implements Socket {
  got: (string | Uint8Array)[] = []
  open = true
  send(data: string | ArrayBuffer | Uint8Array) {
    if (!this.open) throw new Error('closed')
    this.got.push(typeof data === 'string' ? data : new Uint8Array(data))
  }
  said() {
    return this.got.filter((data): data is string => typeof data === 'string').map((text) => JSON.parse(text))
  }
}

class Kept implements Store {
  items = new Map<string, unknown>()
  async get<T>(key: string) {
    return structuredClone(this.items.get(key)) as T | undefined
  }
  async put(key: string, value: unknown) {
    this.items.set(key, structuredClone(value))
  }
  async delete(keys: string[]) {
    for (const key of keys) this.items.delete(key)
  }
  async list<T>(prefix: string) {
    return new Map([...this.items].filter(([key]) => key.startsWith(prefix))) as Map<string, T>
  }
}

const LIMITS: Limits = { messagesADay: 5, bytesADay: 1000, connectsADay: 3, mostConnected: 2, build: 'abc123' }
const NOW = Date.parse('2026-12-13T12:00:00Z')

let store: Kept
let held: Map<string, { socket: Line; peer: Peer }>
let alarms: number[]

function hub(limits = LIMITS) {
  return new Hub(
    limits,
    store,
    { find: (keyId) => held.get(keyId), count: () => held.size },
    (at) => alarms.push(at),
  )
}

async function connect(echo: Hub, who: Who, from: string | null = null): Promise<Line> {
  const peer = await echo.admit(await signer(await connecting(who), new Uint8Array(), Math.floor(Date.now() / 1000), TO), BOX, await boxSignature(who), NOW, from)
  const socket = new Line()
  held.set(peer.keyId, { socket, peer })
  return socket
}

const frame = (kind: number, to: string, id: number, sealed: number[] = [1, 2, 3]) => {
  const out = new Uint8Array(21 + sealed.length)
  out[0] = kind
  out.set(bytes(to), 1)
  new DataView(out.buffer).setUint32(17, id)
  out.set(sealed, 21)
  return out
}

beforeEach(() => {
  store = new Kept()
  held = new Map()
  alarms = []
})

describe('connecting', () => {
  it('lets a server in with its signed box key, and tells it its allowance', async () => {
    const echo = hub()
    await connect(echo, A)
    const hello = JSON.parse(await echo.hello(A.key_id, NOW))
    expect(hello).toEqual({
      hello: {
        key_id: A.key_id,
        allowance: { messages: 5, bytes: 1000 },
        used: { messages: 0, bytes: 0 },
        resets: '2026-12-14T00:00:00Z',
      },
    })
  })

  it('checks the signature is for the echo', async () => {
    await expect(signer(await connecting(A, 'names'), new Uint8Array(), Math.floor(Date.now() / 1000), TO)).rejects.toThrow()
  })

  it('refuses a box key the network key didn’t sign, and a nonce that comes again', async () => {
    const echo = hub()
    const who = await signer(await connecting(A, TO, 'the-same-nonce-twice'), new Uint8Array(), Math.floor(Date.now() / 1000), TO)
    await expect(echo.admit(who, BOX, await boxSignature(B), NOW)).rejects.toThrow(Refused)
    await echo.admit(who, BOX, await boxSignature(A), NOW)
    await expect(echo.admit(who, BOX, await boxSignature(A), NOW)).rejects.toThrow(Refused)
    expect(await boxSigned(A.key, BOX, await boxSignature(A))).toBe(true)
  })

  it('takes no more than it has room for, and not too many connections a day', async () => {
    const echo = hub({ ...LIMITS, mostConnected: 1 })
    await connect(echo, A)
    await expect(connect(echo, B)).rejects.toMatchObject({ status: 503 })
    await connect(echo, A) // the same server again takes its own place
    await connect(echo, A)
    await expect(connect(echo, A)).rejects.toMatchObject({ status: 429 })
  })
})

describe('messages', () => {
  it('passes a request on with the sender’s key id in place of the receiver’s, and the answer back', async () => {
    const echo = hub()
    const a = await connect(echo, A)
    const b = await connect(echo, B)
    await echo.message(held.get(A.key_id)!.peer, frame(1, B.key_id, 7), a, NOW)
    expect(b.got).toEqual([frame(1, A.key_id, 7)])
    await echo.message(held.get(B.key_id)!.peer, frame(2, A.key_id, 7, [9]).buffer, b, NOW)
    expect(a.got).toEqual([frame(2, B.key_id, 7, [9])])
  })

  it('says when the receiver isn’t there, or the message isn’t one', async () => {
    const echo = hub()
    const a = await connect(echo, A)
    await echo.message(held.get(A.key_id)!.peer, frame(1, B.key_id, 3), a, NOW)
    await echo.message(held.get(A.key_id)!.peer, frame(5, B.key_id, 4), a, NOW)
    await echo.message(held.get(A.key_id)!.peer, new Uint8Array(4), a, NOW)
    await echo.message(held.get(A.key_id)!.peer, 'hello?', a, NOW)
    expect(a.said()).toEqual([
      { refused: { to: B.key_id, kind: 1, id: 3, why: 'away' } },
      { refused: { to: B.key_id, kind: 5, id: 4, why: 'malformed' } },
      { refused: { to: null, kind: null, id: null, why: 'malformed' } },
      { refused: { to: null, kind: null, id: null, why: 'malformed' } },
    ])
  })

  it('looks a server up, giving what lets the asker check its box key itself', async () => {
    const echo = hub()
    const a = await connect(echo, A)
    await connect(echo, B)
    await echo.message(held.get(A.key_id)!.peer, JSON.stringify({ look: B.key_id }), a, NOW)
    await echo.message(held.get(A.key_id)!.peer, JSON.stringify({ look: 'f'.repeat(32) }), a, NOW)
    const [found, away] = a.said()
    expect(found.found).toMatchObject({ key_id: B.key_id, key: B.key, box: BOX })
    expect(await boxSigned(found.found.key, found.found.box, found.found.box_signature)).toBe(true)
    expect(away).toEqual({ away: 'f'.repeat(32) })
  })

  it('tells which network a server connects from as a group only', async () => {
    expect(rangeOf('203.0.113.9')).toBe('203.0.0.0/16')
    expect(rangeOf('2001:db8:85a3::8a2e:370:7334')).toBe('2001:db8:85a3::/48')
    expect(rangeOf('2001:db8::1')).toBe('2001:db8:0::/48')
    expect(rangeOf('::1')).toBe('0:0:0::/48')
    for (const bad of ['300.1.1.1', 'nonsense', '1::2::3', '']) expect(rangeOf(bad)).toBeNull()
    const echo = hub()
    const a = await connect(echo, A, '203.0.113.9')
    await connect(echo, B, '203.0.7.1')
    const group = held.get(A.key_id)!.peer.group
    expect(group).toMatch(/^[0-9a-f]{16}$/)
    expect(held.get(B.key_id)!.peer.group).toBe(group) // (one /16)
    expect(group).not.toContain('203')
    expect(await echo.group('198.51.100.1')).not.toBe(group)
    await echo.message(held.get(A.key_id)!.peer, JSON.stringify({ look: B.key_id }), a, NOW)
    expect(a.said()[0].found.group).toBe(group)
  })

  it('stops a sender at its day’s allowance, and counts only what it sends', async () => {
    const echo = hub({ ...LIMITS, messagesADay: 2 })
    const a = await connect(echo, A)
    const b = await connect(echo, B)
    for (const id of [1, 2, 3]) await echo.message(held.get(A.key_id)!.peer, frame(1, B.key_id, id), a, NOW)
    expect(b.got).toHaveLength(2)
    expect(a.said()).toEqual([{ refused: { to: B.key_id, kind: 1, id: 3, why: 'allowance' } }])
    expect(JSON.parse(await echo.hello(B.key_id, NOW)).hello.used).toEqual({ messages: 0, bytes: 0 })
    await expect(connect(echo, A)).rejects.toMatchObject({ status: 429 })
    // A new day, a new allowance.
    await echo.message(held.get(A.key_id)!.peer, frame(1, B.key_id, 4), a, NOW + 24 * 3600 * 1000)
    expect(b.got).toHaveLength(3)
  })
})

describe('what it keeps and shows', () => {
  it('keeps today’s counts and lets nonces go, and shows no key ids', async () => {
    const echo = hub()
    const a = await connect(echo, A)
    await connect(echo, B)
    await echo.message(held.get(A.key_id)!.peer, frame(1, B.key_id, 1), a, NOW)
    expect(alarms.length).toBeGreaterThan(0)
    await echo.flush(NOW + 11 * 60 * 1000)
    expect([...store.items.keys()]).toEqual(['counts'])
    const again = hub()
    const stats = await again.stats(NOW)
    expect(stats).toEqual({
      service: 'humpback echo',
      build: 'abc123',
      about: 'humpback.network, page 13 of the specification: Echoes',
      connected: 2,
      today: { keys: 2, messages: 1, bytes: 24 },
    })
    expect(JSON.stringify(stats)).not.toContain(A.key_id)
  })
})
