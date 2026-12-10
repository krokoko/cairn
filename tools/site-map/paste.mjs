// Draws the generated art of the site and pastes it into index.html, between the markers
// <!-- gen:NAME --> and <!-- /gen:NAME -->. The page stays a static file: run this by hand when the
// art changes, then look at the page.
//
//   node tools/site-map/paste.mjs            draw and paste
//   node tools/site-map/paste.mjs --check    change nothing; fail if the page holds something else
//
// Never edit the page between two markers: the next run overwrites it, and --check fails
// (tools/check.py runs it).
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { blocks as cairn } from './cairn.mjs'
import { blocks as terrain } from './terrain.mjs'
import { blocks as profile } from './profile.mjs'

const page = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'index.html')
const before = readFileSync(page, 'utf8')
let html = before
const sizes = []
for (const [name, body] of Object.entries({ ...cairn, ...terrain, ...profile })) {
  const open = `<!-- gen:${name} -->`, close = `<!-- /gen:${name} -->`
  const a = html.indexOf(open), b = html.indexOf(close)
  if (a < 0 || b < 0) { console.error(`index.html has no marker for the block ${name}`); process.exit(1) }
  html = html.slice(0, a + open.length) + '\n' + body + '\n' + html.slice(b)
  sizes.push(`${name} ${(body.length / 1024).toFixed(1)}`)
}
if (process.argv.includes('--check')) {
  if (html !== before) {
    console.error('index.html differs from what the generator draws: run node tools/site-map/paste.mjs, or undo the edit between the gen markers')
    process.exit(1)
  }
  console.log(`index.html holds what the generator draws (${sizes.length} blocks)`)
} else {
  writeFileSync(page, html)
  console.log(`pasted ${sizes.length} blocks (KB): ${sizes.join(', ')}`)
  console.log(`index.html is ${(Buffer.byteLength(html) / 1024).toFixed(1)} KB`)
}
