// Package the existing company mark in the sizes used by desktop browsers.
import { readFileSync, writeFileSync } from 'node:fs'
import sharp from 'sharp'

const mark = readFileSync(new URL('company/house-01.png', import.meta.url))
const icon = new URL('company/favicon.ico', import.meta.url)
const sizes = [16, 32, 48, 64]
const images = await Promise.all(sizes.map(size =>
  sharp(mark).resize(size, size).ensureAlpha().png().toBuffer()
))
const header = Buffer.alloc(6 + 16 * sizes.length)
header.writeUInt16LE(1, 2)
header.writeUInt16LE(sizes.length, 4)
let position = header.length
for (const [i, image] of images.entries()) {
  const entry = 6 + i * 16
  header[entry] = header[entry + 1] = sizes[i]
  header.writeUInt16LE(1, entry + 4)
  header.writeUInt16LE(32, entry + 6)
  header.writeUInt32LE(image.length, entry + 8)
  header.writeUInt32LE(position, entry + 12)
  position += image.length
}
const output = Buffer.concat([header, ...images])
if (process.argv.includes('--check')) {
  if (!output.equals(readFileSync(icon))) throw new Error('Rebuild with node deploy/build-favicon.mjs')
} else {
  writeFileSync(icon, output)
}
console.log('Company browser icon:', sizes.join('/'), 'px,', output.length, 'bytes')
