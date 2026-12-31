// The site's pages, made from the specification as it is written in this repository:
// ../spec/NN-name.md becomes /spec/NN-name/, a sub-page ../spec/NN-name/N-name.md becomes
// /spec/NN-name/N-name/, and ../README.md's sections become the home
// page and "About this specification". Nothing is written twice: the pages in
// src/content/docs/ are made here on every build and never edited.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { root, specPages } from './spec.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const out = path.resolve(here, '../src/content/docs')
const REPO = 'https://github.com/joakimkingstrom/humpback-network'

/** Links as the site has them: a spec page by its address, anything else in the repository. */
function links(text, from) {
  return text.replace(/\]\(([^)\s]+)\)/g, (whole, target) => {
    if (/^(https?:|#|\/)/.test(target)) return whole
    const [file, anchor] = target.split('#')
    const full = path.posix.normalize(path.posix.join(from, file))
    const page = /^spec\/(\d\d-[a-z-]+(?:\/\d+-[a-z-]+)?)\.md$/.exec(full)
    if (page) return `](/spec/${page[1]}/${anchor ? `#${anchor}` : ''})`
    const kind = full.endsWith('/') || !path.posix.extname(full) ? 'tree' : 'blob'
    return `](${REPO}/${kind}/main/${full.replace(/\/$/, '')}${anchor ? `#${anchor}` : ''})`
  })
}

const quoted = (text) => JSON.stringify(text)

function write(file, front, body) {
  const lines = Object.entries(front).map(([key, value]) => `${key}: ${value}`)
  fs.mkdirSync(path.dirname(path.join(out, file)), { recursive: true })
  fs.writeFileSync(path.join(out, file), `---\n${lines.join('\n')}\n---\n\n${body.trim()}\n`)
}

fs.rmSync(out, { recursive: true, force: true })

// The specification's pages.
const pages = specPages().flatMap((top) => [top, ...top.under])
for (const page of pages) {
  const state = /^\*([^*]+)\*$/m.exec(page.text.replace(/\n(?!\n)/g, ' ').replace(/\n /g, '\n'))
  write(
    `spec/${page.file}`,
    {
      title: quoted(`${page.number}. ${page.title}`),
      ...(state ? { description: quoted(`${page.title}: ${state[1].trim().replace(/\.$/, '')}`) } : {}),
    },
    links(page.text.replace(page.heading, ''), path.posix.dirname(`spec/${page.file}`)),
  )
}

// The README: its opening is the home page, the rest "About this specification".
const readme = fs.readFileSync(path.join(root, 'README.md'), 'utf8')
const section = (title) => {
  const found = new RegExp(`^## ${title}[^\\n]*\\n([\\s\\S]*?)(?=^## |\\Z)`, 'm').exec(`${readme}\n## `)
  if (!found) throw new Error(`README.md has no "${title}" section`)
  return found[1].trim()
}
const opening = /^# The Humpback network\n([\s\S]*?)^## /m.exec(readme)
if (!opening) throw new Error('README.md has no opening')

write(
  'index.mdx',
  {
    title: 'The Humpback network',
    description: quoted('How the servers of the Humpback network talk to each other, written down so that any software can take part.'),
    template: 'splash',
    hero: `
  tagline: How the servers of the Humpback network talk to each other, written down so that any software can take part.
  image:
    dark: ../../assets/humpback-network-lockup-dark.svg
    light: ../../assets/humpback-network-lockup-light.svg
    alt: The Humpback network
  actions:
    - text: Read the specification
      link: /spec/01-servers-and-keys/
      icon: right-arrow
    - text: How it works
      link: /how-it-works/
      variant: minimal
    - text: About it
      link: /about/
      variant: minimal`,
  },
  [
    links(opening[1].split('\n\n').slice(1).join('\n\n'), '').replace(
      'This repository holds',
      `[The repository](${REPO}) holds`,
    ),
    '## Status: draft 0.1',
    links(section('Status'), ''),
    '## Principles',
    links(section('Principles'), ''),
  ].join('\n\n'),
)

write(
  'about.md',
  { title: 'About this specification', description: quoted('Examples, conventions, and the licence.') },
  ['Examples', 'Conventions', 'Licence'].map((title) => `## ${title}\n\n${links(section(title), '')}`).join('\n\n'),
)

// How the network works: written in src/extra/, with its pictures (src/components/diagrams/).
write(
  'how-it-works.mdx',
  { title: 'How the network works', description: quoted('Paired servers, humpback.network, how an answer earns trust, and buoys, with a picture of each.') },
  fs.readFileSync(path.resolve(here, '../src/extra/how-it-works.mdx'), 'utf8'),
)

console.log(`${pages.length} pages of the specification, the home page, How it works, and About.`)
