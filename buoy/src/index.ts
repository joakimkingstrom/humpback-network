// Humpback buoy: servers with no address of their own reach each other through it
// (spec page 12). Each connects out with a WebSocket, signed with its network key; the buoy
// passes sealed messages between them and can't read them.
//
// One Durable Object holds every connection, with the hibernation API: while nothing is
// said it costs nothing, and passing a message on is a step inside it. Cloudflare bills
// incoming WebSocket messages at one request for every twenty, and outgoing ones not at all.

import { DurableObject } from 'cloudflare:workers'
import { Hub, Refused, type Peer, type Sockets, type Store, TO } from './hub'
import { BadSignature, signer } from './signed'

export interface Env {
  BUOY: DurableObjectNamespace<Buoy>
  MESSAGES_A_DAY: string
  MB_A_DAY: string
  CONNECTS_A_DAY: string
  MOST_CONNECTED: string
  BUILD: string
}

const json = (body: unknown, status = 200, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json', 'cache-control': 'no-store', ...headers },
  })

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const path = new URL(request.url).pathname
    if (path === '/' && request.method === 'GET') {
      return json({
        service: 'humpback buoy',
        about: 'Servers with no address of their own reach each other through it, sealed so it can’t read them.',
        connect: '/connect',
        stats: '/stats',
      })
    }
    if ((path === '/connect' || path === '/stats') && request.method === 'GET') {
      return env.BUOY.get(env.BUOY.idFromName('buoy')).fetch(request)
    }
    return json({ detail: 'Nothing here.' }, 404)
  },
} satisfies ExportedHandler<Env>

export class Buoy extends DurableObject<Env> {
  private readonly hub: Hub

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env)
    const storage = ctx.storage
    const store: Store = {
      get: (key) => storage.get(key),
      put: (key, value) => storage.put(key, value),
      delete: async (keys) => {
        await storage.delete(keys)
      },
      list: (prefix) => storage.list({ prefix }),
    }
    const sockets: Sockets = {
      find: (keyId) => {
        // (one it has replaced may still be closing)
        const socket = ctx.getWebSockets(keyId).find((open) => open.readyState === WebSocket.OPEN)
        return socket ? { socket, peer: socket.deserializeAttachment() as Peer } : undefined
      },
      count: () => ctx.getWebSockets().length,
      peers: () =>
        ctx
          .getWebSockets()
          .filter((open) => open.readyState === WebSocket.OPEN)
          .map((open) => open.deserializeAttachment() as Peer),
    }
    const later = (at: number) => {
      void storage.getAlarm().then((set) => (set === null || set > at ? storage.setAlarm(at) : undefined))
    }
    this.hub = new Hub(
      {
        messagesADay: Number(env.MESSAGES_A_DAY),
        bytesADay: Number(env.MB_A_DAY) * 1024 * 1024,
        connectsADay: Number(env.CONNECTS_A_DAY),
        mostConnected: Number(env.MOST_CONNECTED),
        build: env.BUILD,
      },
      store,
      sockets,
      later,
    )
  }

  async fetch(request: Request): Promise<Response> {
    const now = Date.now()
    if (new URL(request.url).pathname === '/stats') return json(await this.hub.stats(now))
    if (request.headers.get('upgrade')?.toLowerCase() !== 'websocket') {
      return json({ detail: 'Connect with a WebSocket.' }, 426)
    }
    let peer: Peer
    try {
      const who = await signer(request, new Uint8Array(), Math.floor(now / 1000), TO)
      peer = await this.hub.admit(
        who,
        request.headers.get('humpback-box-key') ?? '',
        request.headers.get('humpback-box-signature') ?? '',
        now,
        request.headers.get('cf-connecting-ip'),
        request.headers.get('humpback-open') === '1',
      )
    } catch (error) {
      // Whatever is wrong with a signature, the answer is the same.
      if (error instanceof BadSignature) return json({ detail: 'Not signed as it should be.' }, 401)
      if (error instanceof Refused) {
        return json({ detail: error.message }, error.status, error.status === 503 ? { 'retry-after': '600' } : {})
      }
      throw error
    }
    for (const old of this.ctx.getWebSockets(peer.keyId)) old.close(4000, 'Connected elsewhere.')
    const [client, server] = Object.values(new WebSocketPair()) as [WebSocket, WebSocket]
    this.ctx.acceptWebSocket(server, [peer.keyId])
    server.serializeAttachment(peer)
    server.send(await this.hub.hello(peer.keyId, now))
    return new Response(null, { status: 101, webSocket: client })
  }

  async webSocketMessage(socket: WebSocket, message: string | ArrayBuffer): Promise<void> {
    await this.hub.message(socket.deserializeAttachment() as Peer, message, socket, Date.now())
  }

  async webSocketClose(socket: WebSocket, code: number): Promise<void> {
    try {
      socket.close(code === 1005 ? 1000 : code, 'Bye.')
    } catch {
      // (already closed)
    }
  }

  async alarm(): Promise<void> {
    await this.hub.flush(Date.now())
  }
}
