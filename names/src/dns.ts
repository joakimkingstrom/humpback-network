// The zone's DNS records, through Cloudflare's API. Every record is "DNS only": a name
// points straight at its server and nothing passes through Cloudflare.

export class DnsFailed extends Error {}

export interface Dns {
  add(type: 'A' | 'AAAA' | 'TXT', name: string, content: string): Promise<string>
  change(record: string, content: string): Promise<boolean> // false: the record is gone
  remove(record: string): Promise<void>
}

interface Answer {
  success: boolean
  result?: { id?: string }
  errors?: { code: number; message: string }[]
}

export function cloudflare(zoneId: string, token: string, fetcher: typeof fetch = fetch): Dns {
  const base = `https://api.cloudflare.com/client/v4/zones/${zoneId}/dns_records`
  const call = async (method: string, url: string, body?: object) => {
    const response = await fetcher(url, {
      method,
      headers: { authorization: `Bearer ${token}`, 'content-type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    })
    const answer = (await response.json().catch(() => ({ success: false }))) as Answer
    return { status: response.status, answer }
  }
  const failed = (what: string, status: number, answer: Answer) =>
    new DnsFailed(`${what}: ${status} ${(answer.errors ?? []).map((e) => e.message).join('; ')}`)

  return {
    async add(type, name, content) {
      const { status, answer } = await call('POST', base, {
        type,
        name,
        content: type === 'TXT' ? `"${content}"` : content,
        ttl: 60,
        proxied: false,
        comment: 'humpback names',
      })
      if (!answer.success || !answer.result?.id) throw failed('adding a record', status, answer)
      return answer.result.id
    },
    async change(record, content) {
      const { status, answer } = await call('PATCH', `${base}/${record}`, { content })
      if (status === 404) return false
      if (!answer.success) throw failed('changing a record', status, answer)
      return true
    },
    async remove(record) {
      const { status, answer } = await call('DELETE', `${base}/${record}`)
      if (!answer.success && status !== 404) throw failed('removing a record', status, answer)
    },
  }
}
