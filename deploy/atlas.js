import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
import lighting from './atlas-light.json'

const byId=id=>document.getElementById(id)
const canvas=document.querySelector('canvas')
const still=byId('still')
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
const motion=byId('motion')
const layer=()=>Array.from(document.querySelectorAll('.step')).findIndex(e=>e.getAttribute('aria-expanded')==='true')
const smooth=T.MathUtils.smoothstep

// The CC0 mesh has no skeleton. Weight the neck and two tail segments in mesh space.
function rig(source){
  const geom=source.geometry, pos=geom.attributes.position
  const base=new T.Bone(), head=new T.Bone(), tail=new T.Bone(), tip=new T.Bone()
  base.add(head,tail)
  tail.add(tip)
  head.position.set(.33,.22,.16)
  tail.position.set(.06,-.19,-.55)
  tip.position.set(-.49,-.09,-.14)
  const indices=[],weights=[]
  for(let i=0;i<pos.count;i++){
    const x=pos.getX(i), y=pos.getY(i), z=pos.getZ(i)
    const h=smooth(z,.12,.49)*smooth(y,-.12,.22)
    const t=(1-smooth(x,-.30,.05))*(1-smooth(z,-.46,-.28))
    const end=1-smooth(x,-.72,-.32)
    indices.push(0,1,2,3)
    weights.push(1-h-t,h,t*(1-end),t*end)
  }
  geom.setAttribute('skinIndex',new T.Uint16BufferAttribute(indices,4))
  geom.setAttribute('skinWeight',new T.Float32BufferAttribute(weights,4))
  const mesh=new T.SkinnedMesh(geom,source.material)
  mesh.add(base)
  mesh.bind(new T.Skeleton([base,head,tail,tip]))
  return {mesh,head,tail,tip}
}

async function init(){
  const gl=canvas.getContext('webgl2',{alpha:true,antialias:true})
  if(!gl) return
  const renderer=new T.WebGLRenderer({canvas,context:gl,alpha:true,antialias:true})
  const scene=new T.Scene(), world=new T.Group()
  const camera=new T.OrthographicCamera(-2,2,2,-2,.1,40)
  camera.position.set(0,3.3,8)
  camera.lookAt(0,.015,0)
  scene.add(world,new T.LightProbe(new T.SphericalHarmonics3().fromArray(lighting),.78))
  const key=new T.DirectionalLight(0xffead5,1.55)
  key.position.set(-3,5,4)
  const rim=new T.DirectionalLight(0xffbb82,1.75)
  rim.position.set(1,2,-3)
  scene.add(key,rim)
  const {scene:model}=await new GLTFLoader().loadAsync('ailurus-v1.glb')
  const animal=rig(model.children[0])
  const box=new RoundedBoxGeometry(2.75,.135,2.12,3,.065)
  const edge=new RoundedBoxGeometry(2.77,.046,2.14,2,.022)
  const traceGeom=new T.BufferGeometry()
  const lines=[]
  for(const sign of [-1,1]){
    for(let i=0;i<7;i++){
      const z=-.78+i*.26
      lines.push(1.26*sign,.072,z,.98*sign,.072,z,.98*sign,.072,z,.8*sign,.072,z*.7,
        .8*sign,.072,z*.7,.35*sign,.072,z*.7)
    }
  }
  traceGeom.setAttribute('position',new T.Float32BufferAttribute(lines,3))
  const plates=[]
  for(let i=0;i<3;i++){
    const plate=new T.Group()
    const face=new T.Mesh(box,new T.MeshStandardMaterial({color:0x295149,roughness:.79}))
    const band=new T.Mesh(edge,new T.MeshBasicMaterial())
    const traces=new T.LineSegments(traceGeom,new T.LineBasicMaterial())
    const dots=new T.InstancedMesh(new T.CylinderGeometry(.035,.035,.012,12),band.material,14)
    for(let n=0;n<14;n++) dots.setMatrixAt(n,new T.Matrix4().makeTranslation(n<7?-1.26:1.26,.075,-.78+n%7*.26))
    const pins=new T.InstancedMesh(new T.BoxGeometry(.048,.036,.014),band.material,16)
    for(let n=0;n<16;n++) pins.setMatrixAt(n,new T.Matrix4().makeTranslation(-1.08+n*.085,.025,1.063))
    const chip=new T.Mesh(new RoundedBoxGeometry(.6,.045,.64,2,.02),new T.MeshStandardMaterial({color:0x15292a}))
    chip.position.y=.087
    plate.add(face,band,traces,dots,pins)
    if(i!==0) plate.add(chip)
    plates.push({plate,face,band,traces})
    world.add(plate)
  }
  const top=plates[0].plate
  animal.mesh.position.set(-.08,.855,.18)
  animal.mesh.rotation.y=1.13
  top.add(animal.mesh)
  const shade=new T.Mesh(new T.PlaneGeometry(2.4,2),new T.ShaderMaterial({
    transparent:true,depthWrite:false,
    vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'varying vec2 v;void main(){gl_FragColor=vec4(.01,.02,.01,.8*(1.-smoothstep(.04,.50,length(v-.5))));}'
  }))
  shade.rotation.x=-Math.PI/2
  shade.position.y=.078
  top.add(shade)
  const pulse=new T.Mesh(new T.SphereGeometry(.048,12,10),new T.MeshBasicMaterial({color:0xfff5c8}))
  const link=new T.Line(new T.BufferGeometry().setFromPoints([new T.Vector3(0,0,0),new T.Vector3(0,-1,0)]),
    new T.LineBasicMaterial({color:0xffb456}))
  link.position.set(-1.2,0,.88)
  world.add(link,pulse)
  let active=layer(), angle=-.58, start=0, raf=0, last=0, visible=true, disposed=false
  function pose(t){
    world.rotation.y=angle
    const tilt=Math.sin(Math.PI*t)
    animal.head.rotation.x=.12*tilt
    animal.head.rotation.y=.14*tilt
    animal.tail.rotation.z=-.12*tilt
    animal.tip.rotation.z=-.15*tilt
    plates.forEach(({plate,face,band,traces},i)=>{
      const on=i===active
      plate.position.y=.04-i*.55+(on ? .055*tilt:0)
      face.material.color.set(on?0xb34412:0x183f39)
      band.material.color.set(on?0xffac49:0x659586)
      traces.material.color.set(on?0xffd385:0x659586)
    })
    link.position.y=plates[0].plate.position.y
    link.scale.y=link.position.y-plates[2].plate.position.y
    pulse.position.copy(link.position)
    pulse.position.y=T.MathUtils.lerp(link.position.y+.1,plates[active].plate.position.y+.09,Math.min(t*1.65,1))
    pulse.scale.setScalar(1+.65*tilt)
    renderer.render(scene,camera)
  }
  function tick(now){
    raf=0
    if(disposed||!visible||document.hidden)return
    const t=motion.checked?Math.min(1,Math.max(0,(now-start)/1600)):1
    if(now-last>32||t===1){pose(t);last=now}
    if(t<1) raf=requestAnimationFrame(tick)
  }
  function draw(animate=false){
    if(disposed)return
    start=animate?performance.now():-5000
    if(!raf)raf=requestAnimationFrame(tick)
  }
  function resize(){
    const {clientWidth:w,clientHeight:h}=byId('space')
    if(!w||!h)return
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.75))
    renderer.setSize(w,h,false)
    camera.left=-2.13;camera.right=2.13
    camera.top=2.13*h/w;camera.bottom=-camera.top
    camera.updateProjectionMatrix()
    draw()
  }
  function fallback(){
    disposed=true
    cancelAnimationFrame(raf)
    canvas.hidden=true
    still.src='atlas-'+(layer()+1)+'.webp'
    still.alt='小熊猫站在三层电路板上，'+['上','中','下'][layer()]+'层亮起'
    still.hidden=false
    byId('views').hidden=true
    byId('message').textContent='静态图解'
    renderer.dispose()
  }
  canvas.addEventListener('webglcontextlost',fallback,{once:true})
  motion.checked=!reduced.matches
  reduced.addEventListener('change',()=>{motion.checked=!reduced.matches;draw()})
  motion.onchange=()=>draw(true)
  let drag=null
  canvas.onpointerdown=e=>{
    if(!e.isPrimary)return
    drag={x:e.clientX,angle}
    canvas.setPointerCapture(e.pointerId)
  }
  canvas.onpointermove=e=>{
    if(!drag||!e.isPrimary)return
    angle=drag.angle+(e.clientX-drag.x)*.012
    draw()
  }
  canvas.onlostpointercapture=()=>{drag=null}
  byId('left').onclick=()=>{angle-=Math.PI/6;draw()}
  byId('right').onclick=()=>{angle+=Math.PI/6;draw()}
  byId('home').onclick=()=>{angle=-.58;draw()}
  window.addEventListener('atlas-layer',e=>{active=e.detail;draw(true)})
  document.addEventListener('visibilitychange',()=>draw())
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;if(visible)draw()}).observe(canvas)
  new ResizeObserver(resize).observe(byId('space'))
  resize()
  pose(1)
  if(gl.isContextLost())return fallback()
  still.hidden=true
  canvas.hidden=false
  byId('views').hidden=false
  byId('message').textContent='拖动旋转 · 选择检查层'
}
init().catch(()=>{byId('message').textContent='静态图解'})
