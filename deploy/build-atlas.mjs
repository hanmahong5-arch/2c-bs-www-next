// Run with node deploy/build-atlas.mjs. Bake the studio's diffuse lighting into 9 RGB coefficients.
import {readFileSync, writeFileSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {HDRLoader} from 'three/addons/loaders/HDRLoader.js'
import {FloatType, SphericalHarmonics3, Vector3} from 'three'
const file = readFileSync(new URL('studio-small-08.hdr', import.meta.url))
const hdr = new HDRLoader().setDataType(FloatType).parse(file.buffer.slice(file.byteOffset,file.byteOffset+file.length))
const sh = new SphericalHarmonics3(), basis = [], direction = new Vector3()
let sum = 0
for(let y=0; y<hdr.height; y++){
  const v=(y+.5)*Math.PI/hdr.height, weight=Math.sin(v)
  for(let x=0; x<hdr.width; x++){
    const u=2*Math.PI*((x+.5)/hdr.width-.5)
    direction.set(Math.cos(u)*weight,Math.cos(v),Math.sin(u)*weight)
    SphericalHarmonics3.getBasisAt(direction,basis)
    const rgb = new Vector3().fromArray(hdr.data,4*(y*hdr.width+x))
    sh.coefficients.forEach((c,i)=>c.addScaledVector(rgb,basis[i]*weight))
    sum+=weight
  }
}
sh.scale(4*Math.PI/sum)
writeFileSync(new URL('atlas-light.json',import.meta.url),JSON.stringify(sh.toArray().map(n=>Number(n.toFixed(6)))))
execFileSync('bun',['build','deploy/atlas.js','--minify','--target=browser','--outfile=deploy/company/atlas-v1.js'],{stdio:'inherit'})
