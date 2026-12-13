// Checking that a request was signed by the server it says it is from: the network's one
// way of signing (spec page 2), with two differences. `Humpback-To` is the service's word,
// such as `echo` (the service has no key of its own), and the signer's public key comes along in
// `Humpback-Key`, since the service has never met the server before. The key needn't be
// covered by the signature: it has to hash to the key id that is.

const WINDOW = 300 // seconds either side of now
const PARAMS =
  /^hb=(\(([^)]*)\);created=(\d{1,12});nonce="([A-Za-z0-9_-]{16,64})";keyid="([0-9a-f]{32})";alg="ed25519";tag="humpback")$/
const SIGNATURE = /^hb=:([A-Za-z0-9+/]{86}==):$/

export class BadSignature extends Error {}

export interface Signer {
  keyId: string
  key: string // the public key, base64
  nonce: string
}

function unb64(text: string): Uint8Array {
  try {
    return Uint8Array.from(atob(text), (c) => c.charCodeAt(0))
  } catch {
    throw new BadSignature('not base64')
  }
}

function b64(bytes: ArrayBuffer): string {
  return btoa(String.fromCharCode(...new Uint8Array(bytes)))
}

function hex(bytes: ArrayBuffer): string {
  return [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, '0')).join('')
}

export async function keyId(key: Uint8Array): Promise<string> {
  return hex(await crypto.subtle.digest('SHA-256', key)).slice(0, 32)
}

/** Who signed this request. Throws `BadSignature` unless everything about it is right. */
export async function signer(request: Request, body: Uint8Array, now: number, to: string): Promise<Signer> {
  const header = (name: string) => (request.headers.get(name) ?? '').trim()
  const input = PARAMS.exec(header('signature-input'))
  const signature = SIGNATURE.exec(header('signature'))
  if (!input || !signature) throw new BadSignature('not signed as it should be')
  const [, params, covered, created, nonce, keyid] = input as unknown as string[]

  const wanted = ['@method', '@path', '@query', ...(body.length ? ['content-digest'] : []), 'humpback-to']
  if (covered !== wanted.map((name) => `"${name}"`).join(' ')) {
    throw new BadSignature('covers the wrong things')
  }
  if (header('humpback-to') !== to) throw new BadSignature('meant for somebody else')
  if (Math.abs(now - Number(created)) > WINDOW) throw new BadSignature('too old or too new')
  if (body.length) {
    const digest = `sha-256=:${b64(await crypto.subtle.digest('SHA-256', body))}:`
    if (header('content-digest') !== digest) throw new BadSignature("the body isn't the one signed")
  }

  const key = unb64(header('humpback-key'))
  if (key.length !== 32 || (await keyId(key)) !== keyid) throw new BadSignature('not that key')

  const url = new URL(request.url)
  const values: Record<string, string> = {
    '@method': request.method.toUpperCase(),
    '@path': url.pathname,
    '@query': `?${url.search.replace(/^\?/, '')}`,
    'content-digest': header('content-digest'),
    'humpback-to': header('humpback-to'),
  }
  const base = [
    ...wanted.map((name) => `"${name}": ${values[name]}`),
    `"@signature-params": ${params}`,
  ].join('\n')

  let good = false
  try {
    const imported = await crypto.subtle.importKey('raw', key, { name: 'Ed25519' }, false, ['verify'])
    good = await crypto.subtle.verify(
      'Ed25519',
      imported,
      unb64(signature[1] as string),
      new TextEncoder().encode(base),
    )
  } catch {
    good = false
  }
  if (!good) throw new BadSignature("the signature doesn't match")
  return { keyId: keyid as string, key: header('humpback-key'), nonce: nonce as string }
}
