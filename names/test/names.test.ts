import { readFileSync } from 'node:fs'
import { beforeEach, describe, expect, it } from 'vitest'
import { v4, v6 } from '../src/addresses'
import type { Dns } from '../src/dns'
import { type Env, handle, tidy } from '../src/index'
import { signer } from '../src/signed'
import { database } from './d1'

const vectors = JSON.parse(readFileSync(new URL('../../examples/vectors.json', import.meta.url).pathname, 'utf8'))
const A = vectors.a as { private_seed_hex: string; key: string; key_id: string }
const B = vectors.b as { private_seed_hex: string; key: string; key_id: string }

const bytes = (hex: string) => Uint8Array.from(hex.match(/../g) ?? [], (pair) => parseInt(pair, 16))
const b64 = (data: ArrayBuffer | Uint8Array) => btoa(String.fromCharCode(...new Uint8Array(data)))

interface Sent {
  method: string
  path: string
  body?: object
  who?: typeof A
  from?: string
  created?: number
  nonce?: string
  to?: string
}

let count = 0

/** A request signed as a Humpback server signs one. */
async function request(sent: Sent): Promise<Request> {
  const who = sent.who ?? A
  const body = sent.body ? JSON.stringify(sent.body) : ''
  const headers: Record<string, string> = {
    'humpback-to': sent.to ?? 'names',
    'humpback-key': who.key,
    'cf-connecting-ip': sent.from ?? '203.0.113.7',
  }
  const covered = ['@method', '@path', '@query', ...(body ? ['content-digest'] : []), 'humpback-to']
  if (body) {
    headers['content-digest'] =
      `sha-256=:${b64(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(body)))}:`
  }
  const nonce = sent.nonce ?? `nonce-for-a-test-${String(count++).padStart(4, '0')}`
  const created = sent.created ?? Math.floor(Date.now() / 1000)
  const params = `(${covered.map((name) => `"${name}"`).join(' ')});created=${created};nonce="${nonce}";keyid="${who.key_id}";alg="ed25519";tag="humpback"`
  const values: Record<string, string> = {
    '@method': sent.method,
    '@path': sent.path,
    '@query': '?',
    'content-digest': headers['content-digest'] ?? '',
    'humpback-to': headers['humpback-to'] as string,
  }
  const base = [...covered.map((name) => `"${name}": ${values[name]}`), `"@signature-params": ${params}`].join('\n')
  const pkcs8 = new Uint8Array([...bytes('302e020100300506032b657004220420'), ...bytes(who.private_seed_hex)])
  const key = await crypto.subtle.importKey('pkcs8', pkcs8, { name: 'Ed25519' }, false, ['sign'])
  const signature = await crypto.subtle.sign('Ed25519', key, new TextEncoder().encode(base))
  headers['signature-input'] = `hb=${params}`
  headers.signature = `hb=:${b64(signature)}:`
  return new Request(`https://names.humpback.network${sent.path}`, {
    method: sent.method,
    headers,
    body: body || undefined,
  })
}

/** The zone, as far as the test goes. */
class Zone implements Dns {
  records = new Map<string, { type: string; name: string; content: string }>()
  next = 1
  async add(type: 'A' | 'AAAA' | 'TXT', name: string, content: string) {
    const id = `r${this.next++}`
    this.records.set(id, { type, name, content })
    return id
  }
  async change(record: string, content: string) {
    const found = this.records.get(record)
    if (!found) return false
    found.content = content
    return true
  }
  async remove(record: string) {
    this.records.delete(record)
  }
  of(type: string) {
    return [...this.records.values()].filter((record) => record.type === type)
  }
}

let env: Env
let zone: Zone
const NAME = A.key_id.slice(0, 12)
const HOST = `${NAME}.humpback.network`

beforeEach(() => {
  zone = new Zone()
  env = {
    DB: database(),
    ZONE: 'humpback.network',
    ZONE_ID: 'zone',
    MAX_NAMES: '3',
    NEW_A_DAY: '2',
    DNS_TOKEN: 'dns',
    ADMIN_TOKEN: 'the-owner',
  }
})

const send = async (sent: Sent) => handle(await request(sent), env, zone)
const MINE = '/federation/names/mine'
const PROOF = '/federation/names/mine/proof'
const VALUE = 'LoqXcYV8q5ONbJQxbmR7SCTNo3tiAXDfowyjxAjEuX0'

describe('the signature', () => {
  it('reads the spec’s own example as the server does', async () => {
    const example = vectors.request
    const made = new Request(`https://names.humpback.network${example.path}`, {
      method: example.method,
      headers: { ...example.headers, 'humpback-to': 'names', 'humpback-key': A.key },
      body: example.body,
    })
    // Signed for another server, not for the names service: refused, and only for that.
    await expect(signer(made, new TextEncoder().encode(example.body), 1796990400)).rejects.toThrow(
      "the signature doesn't match",
    )
  })

  it('refuses whatever is wrong, always the same way', async () => {
    const now = Math.floor(Date.now() / 1000)
    const wrong: Sent[] = [
      { method: 'PUT', path: MINE, to: B.key_id },
      { method: 'PUT', path: MINE, created: now - 301 },
      { method: 'PUT', path: MINE, who: { ...A, key: B.key } },
    ]
    for (const sent of wrong) {
      const answer = await send(sent)
      expect(answer.status).toBe(401)
      expect(await answer.json()).toEqual({ detail: 'Not signed as it should be.' })
    }
    const changed = await request({ method: 'PUT', path: MINE, body: { a: '203.0.113.7' } })
    const other = new Request(changed, { body: '{"a": "203.0.113.8"}' })
    expect((await handle(other, env, zone)).status).toBe(401)
    expect(zone.records.size).toBe(0)
  })

  it('takes a signed request once', async () => {
    expect((await send({ method: 'PUT', path: MINE, nonce: 'the-same-nonce-twice' })).status).toBe(200)
    expect((await send({ method: 'PUT', path: MINE, nonce: 'the-same-nonce-twice' })).status).toBe(401)
  })
})

describe('a name', () => {
  it('is made from the key and points where the request came from', async () => {
    const answer = await send({ method: 'PUT', path: MINE })
    expect(answer.status).toBe(200)
    expect(await answer.json()).toEqual({ name: NAME, host: HOST, a: '203.0.113.7', aaaa: null, proofs: [] })
    expect(zone.of('A')).toEqual([{ type: 'A', name: HOST, content: '203.0.113.7' }])
  })

  it('follows the server to a new address, in the record it had', async () => {
    await send({ method: 'PUT', path: MINE, body: { a: '192.168.1.20' } })
    await send({ method: 'PUT', path: MINE, body: { a: '192.168.1.21', aaaa: '2001:db8::1' } })
    expect(zone.of('A')).toEqual([{ type: 'A', name: HOST, content: '192.168.1.21' }])
    expect(zone.of('AAAA')).toEqual([{ type: 'AAAA', name: HOST, content: '2001:db8::1' }])
    expect(zone.next).toBe(3)
    const now = await (await send({ method: 'PUT', path: MINE, body: { a: null } })).json()
    expect(now).toMatchObject({ a: null, aaaa: '2001:db8::1' })
    expect(zone.of('A')).toEqual([])
    expect((await send({ method: 'PUT', path: MINE, body: { aaaa: null } })).status).toBe(422)
  })

  it('makes its record again when somebody removed it by hand', async () => {
    await send({ method: 'PUT', path: MINE, body: { a: '198.51.100.1' } })
    zone.records.clear()
    await send({ method: 'PUT', path: MINE, body: { a: '198.51.100.2' } })
    expect(zone.of('A')).toEqual([{ type: 'A', name: HOST, content: '198.51.100.2' }])
  })

  it('won’t point at this machine, nowhere, or nonsense', async () => {
    for (const a of ['127.0.0.1', '0.0.0.0', '224.0.0.1', '1.2.3', 'example.org', 7]) {
      expect((await send({ method: 'PUT', path: MINE, body: { a } })).status).toBe(422)
    }
    for (const aaaa of ['::1', '::', 'fe80::1', 'ff02::1', '1.2.3.4']) {
      expect((await send({ method: 'PUT', path: MINE, body: { aaaa } })).status).toBe(422)
    }
    expect(zone.records.size).toBe(0)
  })

  it('can be asked about, and given up', async () => {
    expect((await send({ method: 'GET', path: MINE })).status).toBe(404)
    await send({ method: 'PUT', path: MINE })
    await send({ method: 'PUT', path: PROOF, body: { value: VALUE } })
    expect(await (await send({ method: 'GET', path: MINE })).json()).toMatchObject({ host: HOST, proofs: [VALUE] })
    expect((await send({ method: 'DELETE', path: MINE })).status).toBe(204)
    expect(zone.records.size).toBe(0)
    expect((await send({ method: 'GET', path: MINE })).status).toBe(404)
  })

  it('is one server’s only: another key gets another name', async () => {
    await send({ method: 'PUT', path: MINE })
    const other = await (await send({ method: 'PUT', path: MINE, who: B, from: '203.0.113.9' })).json()
    expect(other).toMatchObject({ name: B.key_id.slice(0, 12), a: '203.0.113.9' })
    expect(zone.of('A')).toHaveLength(2)
  })
})

describe('limits', () => {
  it('gives one address only so many new names a day', async () => {
    env.NEW_A_DAY = '1'
    expect((await send({ method: 'PUT', path: MINE })).status).toBe(200)
    expect((await send({ method: 'PUT', path: MINE, who: B })).status).toBe(429)
    // The server that has its name already still changes it.
    expect((await send({ method: 'PUT', path: MINE, body: { a: '198.51.100.9' } })).status).toBe(200)
  })

  it('stops when there is no more room', async () => {
    env.MAX_NAMES = '1'
    expect(await (await handle(new Request('https://x/federation/names'), env, zone)).json()).toMatchObject({
      room: true,
    })
    await send({ method: 'PUT', path: MINE })
    expect((await send({ method: 'PUT', path: MINE, who: B, from: '203.0.113.9' })).status).toBe(503)
    expect(await (await handle(new Request('https://x/federation/names'), env, zone)).json()).toMatchObject({
      room: false,
    })
  })
})

describe('the proof Let’s Encrypt asks for', () => {
  it('is a TXT record under the name, and goes again', async () => {
    expect((await send({ method: 'PUT', path: PROOF, body: { value: VALUE } })).status).toBe(404)
    await send({ method: 'PUT', path: MINE })
    expect((await send({ method: 'PUT', path: PROOF, body: { value: 'short' } })).status).toBe(422)
    const answer = await send({ method: 'PUT', path: PROOF, body: { value: VALUE } })
    expect(await answer.json()).toMatchObject({ proofs: [VALUE] })
    expect(zone.of('TXT')).toEqual([{ type: 'TXT', name: `_acme-challenge.${HOST}`, content: VALUE }])
    await send({ method: 'PUT', path: PROOF, body: { value: VALUE } })
    expect(zone.of('TXT')).toHaveLength(1)
    await send({ method: 'DELETE', path: PROOF, body: { value: VALUE } })
    expect(zone.of('TXT')).toEqual([])
  })

  it('is never more than two at once', async () => {
    await send({ method: 'PUT', path: MINE })
    const values = ['a', 'b', 'c'].map((letter) => letter.repeat(43))
    for (const value of values) await send({ method: 'PUT', path: PROOF, body: { value } })
    expect(zone.of('TXT').map((record) => record.content)).toEqual(values.slice(1))
    await send({ method: 'DELETE', path: PROOF })
    expect(zone.of('TXT')).toEqual([])
  })

  it('is cleared away after an hour if nobody came back for it', async () => {
    await send({ method: 'PUT', path: MINE })
    await send({ method: 'PUT', path: PROOF, body: { value: VALUE } })
    await tidy(env, zone)
    expect(zone.of('TXT')).toHaveLength(1)
    await tidy(env, zone, Math.floor(Date.now() / 1000) + 3601)
    expect(zone.of('TXT')).toEqual([])
    expect(zone.of('A')).toHaveLength(1)
  })
})

describe('the domain’s owner', () => {
  const owner = (path: string, method = 'GET', token = 'the-owner') =>
    handle(new Request(`https://x${path}`, { method, headers: { authorization: `Bearer ${token}` } }), env, zone)

  it('sees the names, and nobody else does', async () => {
    await send({ method: 'PUT', path: MINE })
    expect((await owner('/admin/names', 'GET', 'a-guess')).status).toBe(401)
    const listed = (await (await owner('/admin/names')).json()) as { names: { name: string }[] }
    expect(listed.names.map((each) => each.name)).toEqual([NAME])
  })

  it('takes a name back, for good', async () => {
    await send({ method: 'PUT', path: MINE })
    await send({ method: 'PUT', path: PROOF, body: { value: VALUE } })
    expect((await owner(`/admin/names/${NAME}/take-back`, 'POST')).status).toBe(200)
    expect(zone.records.size).toBe(0)
    expect((await send({ method: 'PUT', path: MINE })).status).toBe(403)
    expect((await send({ method: 'GET', path: MINE })).status).toBe(404)
    expect(zone.records.size).toBe(0)
  })
})

describe('addresses', () => {
  it('knows a home address from no address', () => {
    expect(['192.168.1.4', '10.0.0.2', '8.8.8.8'].every(v4)).toBe(true)
    expect(['256.1.1.1', '01.2.3.4', '169.254.1.1'].some(v4)).toBe(false)
    expect(['2001:db8::1', 'fd00::2', '2001:db8:0:0:0:0:0:1'].every(v6)).toBe(true)
    expect(['2001:db8::1::2', '2001:db8', 'g::1'].some(v6)).toBe(false)
  })
})
