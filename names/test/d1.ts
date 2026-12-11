// A stand-in for D1 over Node's own SQLite, with the real tables: just enough of D1's
// surface for the Worker (prepare, bind, first, all, run, batch).
import { readFileSync } from 'node:fs'
import { DatabaseSync } from 'node:sqlite'

export function database(): D1Database {
  const db = new DatabaseSync(':memory:')
  db.exec(readFileSync(new URL('../migrations/0001_names.sql', import.meta.url).pathname, 'utf8'))
  const statement = (sql: string, values: unknown[] = []) => ({
    bind: (...bound: unknown[]) => statement(sql, bound),
    first: async () => db.prepare(sql).get(...(values as never[])) ?? null,
    all: async () => ({ results: db.prepare(sql).all(...(values as never[])) }),
    run: async () => ({ meta: { changes: Number(db.prepare(sql).run(...(values as never[])).changes) } }),
  })
  return {
    prepare: (sql: string) => statement(sql),
    batch: async (statements: { all: () => Promise<unknown> }[]) =>
      Promise.all(statements.map((each) => each.all())),
  } as unknown as D1Database
}
