// The specification's pages as they are written in ../spec: NN-name.md, and a page's own
// sub-pages in NN-name/N-name.md beside it. Used by pages.mjs to make the site's pages and
// by astro.config.mjs for the sidebar, so the order is only ever the pages' own numbers.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

export const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')

const HEADING = /^# (\d+(?:\.\d+)?)\. (.+)$/m

function page(file) {
  const text = fs.readFileSync(path.join(root, 'spec', file), 'utf8')
  const heading = HEADING.exec(text)
  if (!heading) throw new Error(`${file} has no "# N. Title" heading`)
  return { file, slug: `spec/${file.replace(/\.md$/, '')}`, number: heading[1], title: heading[2], text, heading: heading[0] }
}

/** Each page in order, with its sub-pages (`under`). */
export function specPages() {
  const dir = path.join(root, 'spec')
  return fs
    .readdirSync(dir)
    .filter((name) => /^\d\d-[a-z-]+\.md$/.test(name))
    .sort()
    .map((name) => {
      const sub = path.join(dir, name.replace(/\.md$/, ''))
      const under = fs.existsSync(sub)
        ? fs
            .readdirSync(sub)
            .filter((child) => /^\d+-[a-z-]+\.md$/.test(child))
            .sort((a, b) => parseInt(a) - parseInt(b))
            .map((child) => page(`${name.replace(/\.md$/, '')}/${child}`))
        : []
      return { ...page(name), under }
    })
}

/** The sidebar's entries for the specification: a page with sub-pages is a group. */
export function specSidebar() {
  return specPages().map((top) =>
    top.under.length
      ? {
          label: `${top.number}. ${top.title}`,
          items: [
            { label: 'Overview', slug: top.slug },
            ...top.under.map((child) => ({ label: `${child.number}. ${child.title}`, slug: child.slug })),
          ],
        }
      : { label: `${top.number}. ${top.title}`, slug: top.slug },
  )
}
