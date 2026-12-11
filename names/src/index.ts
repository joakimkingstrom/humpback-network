// Humpback names: a name under humpback.network for a server that asks for one.
//
// A server is its key. It signs a request, as it would to another server, and gets
// `<the first twelve characters of its key id>.humpback.network`, pointed at the address
// it gives. It can change the address, set the one TXT record Let's Encrypt asks for as
// proof (so the server gets its own https certificate, whose key never leaves it), and
// give the name up. That is all the service does: no traffic passes through it, and the
// network works the same without it.

import { v4, v6 } from './addresses'
import { cloudflare, type Dns, DnsFailed } from './dns'
import { BadSignature, type Signer, signer } from './signed'

export interface Env {
  DB: D1Database
  ZONE: string
  ZONE_ID: string
  MAX_NAMES: string
  NEW_A_DAY: string
  DNS_TOKEN: string
  ADMIN_TOKEN: string
}

const NAME_LENGTH = 12
const NONCES_KEPT = 20 * 60
const PROOFS_AT_ONCE = 2
const PROOF_KEPT = 60 * 60
const BODY_AT_MOST = 2048
const PROOF = /^[A-Za-z0-9_-]{43}$/

interface Row {
  key_id: string
  name: string
  key: string
  a: string | null
  aaaa: string | null
  a_record: string | null
  aaaa_record: string | null
  made: number
  changed: number
  made_from: string
  taken_back: number
}

interface Proof {
  record: string
  key_id: string
  value: string
  made: number
}

class Refused extends Error {
  constructor(
    readonly status: number,
    detail: string,
  ) {
    super(detail)
  }
}

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json', 'cache-control': 'no-store' },
  })

const seconds = () => Math.floor(Date.now() / 1000)

function shown(env: Env, row: Row, proofs: Proof[]) {
  return {
    name: row.name,
    host: `${row.name}.${env.ZONE}`,
    a: row.a,
    aaaa: row.aaaa,
    proofs: proofs.map((proof) => proof.value),
  }
}

async function mine(env: Env, keyId: string): Promise<Row | null> {
  return env.DB.prepare('SELECT * FROM names WHERE key_id = ?').bind(keyId).first<Row>()
}

async function proofsOf(env: Env, keyId: string): Promise<Proof[]> {
  const found = await env.DB.prepare('SELECT * FROM challenges WHERE key_id = ? ORDER BY made, record')
    .bind(keyId)
    .all<Proof>()
  return found.results
}

/** A nonce is good once. */
async function once(env: Env, who: Signer, now: number): Promise<void> {
  const kept = await env.DB.prepare('INSERT OR IGNORE INTO nonces (key_id, nonce, at) VALUES (?, ?, ?)')
    .bind(who.keyId, who.nonce, now)
    .run()
  if (!kept.meta.changes) throw new BadSignature('seen before')
}

function wanted(body: Uint8Array, request: Request): { a?: string | null; aaaa?: string | null } {
  let asked: Record<string, unknown> = {}
  if (body.length) {
    try {
      asked = JSON.parse(new TextDecoder().decode(body)) as Record<string, unknown>
    } catch {
      throw new Refused(422, 'The body should be JSON.')
    }
    if (typeof asked !== 'object' || asked === null || Array.isArray(asked)) {
      throw new Refused(422, 'The body should be a JSON object.')
    }
  }
  const out: { a?: string | null; aaaa?: string | null } = {}
  for (const [field, good] of [
    ['a', v4],
    ['aaaa', v6],
  ] as const) {
    if (!(field in asked)) continue
    const value = asked[field]
    if (value === null) out[field] = null
    else if (typeof value === 'string' && good(value.toLowerCase())) out[field] = value.toLowerCase()
    else throw new Refused(422, `"${field}" isn't an address a name can point at.`)
  }
  if (!('a' in out) && !('aaaa' in out)) {
    // Nothing said: the address the request came from.
    const from = (request.headers.get('cf-connecting-ip') ?? '').toLowerCase()
    if (v4(from)) out.a = from
    else if (v6(from)) out.aaaa = from
    else throw new Refused(422, 'Say which address the name should point at.')
  }
  return out
}

/** One of a name's two address records, made to say what's wanted. */
async function point(
  dns: Dns,
  type: 'A' | 'AAAA',
  host: string,
  record: string | null,
  had: string | null,
  want: string | null,
): Promise<string | null> {
  if (want === had && (record !== null) === (want !== null)) return record
  if (want === null) {
    if (record) await dns.remove(record)
    return null
  }
  if (record && (await dns.change(record, want))) return record
  return dns.add(type, host, want)
}

async function put(env: Env, dns: Dns, who: Signer, body: Uint8Array, request: Request, now: number) {
  const asked = wanted(body, request)
  let row = await mine(env, who.keyId)
  if (row?.taken_back) throw new Refused(403, 'This name has been taken back.')

  if (!row) {
    const name = who.keyId.slice(0, NAME_LENGTH)
    const from = request.headers.get('cf-connecting-ip') ?? 'unknown'
    const counts = await env.DB.batch<{ n: number }>([
      env.DB.prepare('SELECT COUNT(*) AS n FROM names WHERE taken_back = 0'),
      env.DB.prepare('SELECT COUNT(*) AS n FROM names WHERE made_from = ? AND made > ?').bind(from, now - 86400),
      env.DB.prepare('SELECT COUNT(*) AS n FROM names WHERE name = ?').bind(name),
    ])
    const [held, today, same] = counts.map((count) => count.results[0]?.n ?? 0) as [number, number, number]
    if (same) throw new Refused(409, 'Another server has that name already.')
    if (held >= Number(env.MAX_NAMES)) throw new Refused(503, 'Every name there is room for has been given out.')
    if (today >= Number(env.NEW_A_DAY)) throw new Refused(429, 'Too many new names from this address today.')
    row = {
      key_id: who.keyId,
      name,
      key: who.key,
      a: null,
      aaaa: null,
      a_record: null,
      aaaa_record: null,
      made: now,
      changed: now,
      made_from: from,
      taken_back: 0,
    }
    // The row first: a record in DNS always has a row that knows of it.
    await env.DB.prepare(
      'INSERT INTO names (key_id, name, key, made, changed, made_from) VALUES (?, ?, ?, ?, ?, ?)',
    )
      .bind(row.key_id, row.name, row.key, now, now, from)
      .run()
  }

  const a = 'a' in asked ? (asked.a ?? null) : row.a
  const aaaa = 'aaaa' in asked ? (asked.aaaa ?? null) : row.aaaa
  if (a === null && aaaa === null) throw new Refused(422, 'A name has to point somewhere. To give it up, DELETE it.')

  const host = `${row.name}.${env.ZONE}`
  const aRecord = await point(dns, 'A', host, row.a_record, row.a, a)
  await env.DB.prepare('UPDATE names SET a = ?, a_record = ?, changed = ? WHERE key_id = ?')
    .bind(a, aRecord, now, row.key_id)
    .run()
  const aaaaRecord = await point(dns, 'AAAA', host, row.aaaa_record, row.aaaa, aaaa)
  await env.DB.prepare('UPDATE names SET aaaa = ?, aaaa_record = ?, changed = ? WHERE key_id = ?')
    .bind(aaaa, aaaaRecord, now, row.key_id)
    .run()

  const after = { ...row, a, aaaa, a_record: aRecord, aaaa_record: aaaaRecord }
  return json(shown(env, after, await proofsOf(env, row.key_id)))
}

async function forget(env: Env, dns: Dns, proofs: Proof[]): Promise<void> {
  for (const proof of proofs) {
    await dns.remove(proof.record)
    await env.DB.prepare('DELETE FROM challenges WHERE record = ?').bind(proof.record).run()
  }
}

/** Everything a name has in DNS, gone. */
async function clear(env: Env, dns: Dns, row: Row): Promise<void> {
  await forget(env, dns, await proofsOf(env, row.key_id))
  if (row.a_record) await dns.remove(row.a_record)
  if (row.aaaa_record) await dns.remove(row.aaaa_record)
}

async function prove(env: Env, dns: Dns, row: Row, body: Uint8Array, now: number) {
  let value: unknown
  try {
    value = (JSON.parse(new TextDecoder().decode(body)) as { value?: unknown }).value
  } catch {
    value = undefined
  }
  if (typeof value !== 'string' || !PROOF.test(value)) {
    throw new Refused(422, '"value" should be the 43 characters Let\'s Encrypt asks for.')
  }
  const proofs = await proofsOf(env, row.key_id)
  if (!proofs.some((proof) => proof.value === value)) {
    // A certificate's order needs one, a renewal that overlaps a second. Never more.
    await forget(env, dns, proofs.slice(0, Math.max(0, proofs.length - PROOFS_AT_ONCE + 1)))
    const record = await dns.add('TXT', `_acme-challenge.${row.name}.${env.ZONE}`, value)
    await env.DB.prepare('INSERT INTO challenges (record, key_id, value, made) VALUES (?, ?, ?, ?)')
      .bind(record, row.key_id, value, now)
      .run()
  }
  return json(shown(env, row, await proofsOf(env, row.key_id)))
}

async function unprove(env: Env, dns: Dns, row: Row, body: Uint8Array) {
  let value: unknown
  if (body.length) {
    try {
      value = (JSON.parse(new TextDecoder().decode(body)) as { value?: unknown }).value
    } catch {
      throw new Refused(422, 'The body should be JSON.')
    }
  }
  const proofs = await proofsOf(env, row.key_id)
  await forget(env, dns, typeof value === 'string' ? proofs.filter((proof) => proof.value === value) : proofs)
  return json(shown(env, row, await proofsOf(env, row.key_id)))
}

async function signed(env: Env, dns: Dns, request: Request, path: string): Promise<Response> {
  const now = seconds()
  const body = new Uint8Array(await request.arrayBuffer())
  if (body.length > BODY_AT_MOST) throw new Refused(413, 'Too much.')
  const who = await signer(request, body, now)
  await once(env, who, now)

  if (path === '/federation/names/mine') {
    if (request.method === 'PUT') return put(env, dns, who, body, request, now)
    const row = await mine(env, who.keyId)
    if (!row || row.taken_back) throw new Refused(404, 'This server has no name.')
    if (request.method === 'GET') return json(shown(env, row, await proofsOf(env, row.key_id)))
    if (request.method === 'DELETE') {
      await clear(env, dns, row)
      await env.DB.prepare('DELETE FROM names WHERE key_id = ?').bind(row.key_id).run()
      return new Response(null, { status: 204 })
    }
  }
  if (path === '/federation/names/mine/proof') {
    const row = await mine(env, who.keyId)
    if (!row || row.taken_back) throw new Refused(404, 'This server has no name.')
    if (request.method === 'PUT') return prove(env, dns, row, body, now)
    if (request.method === 'DELETE') return unprove(env, dns, row, body)
  }
  throw new Refused(405, 'Not something this does.')
}

async function same(a: string, b: string): Promise<boolean> {
  const [x, y] = await Promise.all(
    [a, b].map((text) => crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))),
  )
  const left = new Uint8Array(x as ArrayBuffer)
  const right = new Uint8Array(y as ArrayBuffer)
  let differs = 0
  for (let i = 0; i < left.length; i++) differs |= (left[i] as number) ^ (right[i] as number)
  return differs === 0
}

/** The domain's owner: which names there are, and taking one back. */
async function admin(env: Env, dns: Dns, request: Request, path: string): Promise<Response> {
  const given = (request.headers.get('authorization') ?? '').replace(/^Bearer /, '')
  if (!env.ADMIN_TOKEN || !(await same(given, env.ADMIN_TOKEN))) throw new Refused(401, 'Not for you.')

  if (path === '/admin/names' && request.method === 'GET') {
    const rows = await env.DB.prepare(
      'SELECT name, key_id, a, aaaa, made, changed, made_from, taken_back FROM names ORDER BY made',
    ).all()
    return json({ names: rows.results })
  }
  const taking = /^\/admin\/names\/([0-9a-f]{12})\/take-back$/.exec(path)
  if (taking && request.method === 'POST') {
    const row = await env.DB.prepare('SELECT * FROM names WHERE name = ?').bind(taking[1]).first<Row>()
    if (!row) throw new Refused(404, 'No such name.')
    await clear(env, dns, row)
    // The row stays, so the same key can't simply ask again.
    await env.DB.prepare(
      'UPDATE names SET taken_back = 1, a = NULL, aaaa = NULL, a_record = NULL, aaaa_record = NULL, changed = ? WHERE key_id = ?',
    )
      .bind(seconds(), row.key_id)
      .run()
    return json({ taken_back: row.name })
  }
  throw new Refused(404, 'Nothing here.')
}

export async function handle(request: Request, env: Env, dns: Dns): Promise<Response> {
  const path = new URL(request.url).pathname
  try {
    if (path === '/' && request.method === 'GET') {
      return json({
        service: 'humpback names',
        zone: env.ZONE,
        about: 'A name under this domain for a Humpback server that asks for one, signed with its key.',
      })
    }
    if (path === '/federation/names' && request.method === 'GET') {
      const held = await env.DB.prepare('SELECT COUNT(*) AS n FROM names WHERE taken_back = 0').first<{
        n: number
      }>()
      return json({ zone: env.ZONE, room: (held?.n ?? 0) < Number(env.MAX_NAMES) })
    }
    if (path.startsWith('/admin/')) return await admin(env, dns, request, path)
    if (path.startsWith('/federation/names/')) return await signed(env, dns, request, path)
    return json({ detail: 'Nothing here.' }, 404)
  } catch (error) {
    // Whatever is wrong with a signature, the answer is the same.
    if (error instanceof BadSignature) return json({ detail: 'Not signed as it should be.' }, 401)
    if (error instanceof Refused) return json({ detail: error.message }, error.status)
    if (error instanceof DnsFailed) {
      console.error(error.message)
      return json({ detail: "The name couldn't be changed just now. Try again in a while." }, 502)
    }
    throw error
  }
}

/** Once a day: proofs nobody came back for, and nonces too old to matter. */
export async function tidy(env: Env, dns: Dns, now = seconds()): Promise<void> {
  const stale = await env.DB.prepare('SELECT * FROM challenges WHERE made < ?')
    .bind(now - PROOF_KEPT)
    .all<Proof>()
  await forget(env, dns, stale.results)
  await env.DB.prepare('DELETE FROM nonces WHERE at < ?')
    .bind(now - NONCES_KEPT)
    .run()
}

export default {
  fetch: (request: Request, env: Env) => handle(request, env, cloudflare(env.ZONE_ID, env.DNS_TOKEN)),
  scheduled: (_event: ScheduledController, env: Env, ctx: ExecutionContext) =>
    ctx.waitUntil(tidy(env, cloudflare(env.ZONE_ID, env.DNS_TOKEN))),
} satisfies ExportedHandler<Env>
