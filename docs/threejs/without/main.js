import * as T from 'three'
import {Reflector} from '../lib/Reflector.js'
const scene=new T.Scene(),cam=new T.PerspectiveCamera(60,1,.035,190),renderer=new T.WebGLRenderer({antialias:true})
document.body.append(renderer.domElement)
const pi=Math.PI,H=pi/2,R=Math.random,iron=0x263135,dark=0x10151a,gold=0xd69949,red=0x87291e
scene.background=new T.Color(0xffda9e)
scene.fog=new T.FogExp2(0xffc58b,.028)
scene.add(new T.HemisphereLight(0xfff3ec,0x99837d,1.55))
function light(x,y,z,color,intensity){let l=new T.DirectionalLight(color,intensity);l.position.set(x,y,z);scene.add(l)}
light(4,5,-9,0xffbd6c,3.8);light(-2,4,5,0xcddfff,.95)
const mats=new Map(),cube=new T.BoxGeometry(),tube=new T.CylinderGeometry(1,1,1,40),plane=new T.PlaneGeometry()
function mat(c){if(c.isMaterial)return c
if(!mats.has(c))mats.set(c,new T.MeshPhongMaterial({color:c,specular:c===gold?0xffcd78:0x393535,shininess:26}))
return mats.get(c)}
function add(o,x,y,z,p=scene){p.add(o);o.position.set(x,y,z);return o}
function group(...a){return add(new T.Group(),...a)}
function mesh(g,c,...a){return add(new T.Mesh(g,mat(c)),...a)}
function box(c,x,y,z,w,h,d,p){let o=mesh(cube,c,x,y,z,p);o.scale.set(w,h,d);return o}
function cyl(c,x,y,z,r,l,rot=0,p){let o=mesh(tube,c,x,y,z,p);o.scale.set(r,l,r);o.rotation.x=rot;return o}
function bar(c,x,y,X,Y,z,w=.08,d=w,p){let o=box(c,(x+X)/2,(y+Y)/2,z,Math.hypot(X-x,Y-y),w,d,p);o.rotation.z=Math.atan2(Y-y,X-x);return o}
function tex(w,h,draw){let a=document.createElement('canvas');a.width=w;a.height=h;draw(a.getContext('2d'),w,h);let t=new T.CanvasTexture(a);t.colorSpace=T.SRGBColorSpace;return t}
function flat(map){return new T.MeshBasicMaterial({map,transparent:true,side:T.DoubleSide})}
function panel(c,x,y,z,w,h,p){let o=mesh(plane,c,x,y,z,p);o.scale.set(w,h,1);return o}
function label(t,b='#16282a',f='#ffe4ab'){return flat(tex(768,220,c=>{c.fillStyle=b;c.fillRect(0,0,768,220);c.strokeStyle=c.fillStyle=f;c.lineWidth=6;c.strokeRect(10,10,748,200);c.font='bold 136px Georgia';c.textAlign='center';c.fillText(t,384,157,700)}))}
function gradient(stops){return tex(256,256,c=>{let g=c.createRadialGradient(128,128,0,128,128,128);stops.forEach(([a,b])=>g.addColorStop(a,b));c.fillStyle=g;c.fillRect(0,0,256,256)})}
const halo=gradient([[0,'#fffcca'],[.08,'#ffd880ba'],[.36,'#ff982935'],[1,'#ff821000']]),lit=new T.MeshBasicMaterial({color:0xfff6c9})
function glow(x,y,z,s,p){let o=add(new T.Sprite(new T.SpriteMaterial({map:halo,blending:T.AdditiveBlending,depthWrite:false,fog:false})),x,y,z,p);o.scale.setScalar(s)}
glow(6,5,-54,42)
mesh(new T.SphereGeometry(1.52,40,24),new T.MeshBasicMaterial({color:0xfffeed,fog:false}),6,5,-55)
// Rain-slick flagstones
let floor=new Reflector(new T.PlaneGeometry(6.6,108),{textureWidth:768,textureHeight:512,multisample:0})
floor.rotation.x=-H;add(floor,0,0,-8)
let fm=floor.material
fm.vertexShader='varying vec2 paving;\n'+fm.vertexShader.replace('vUv =','paving=position.xy; vUv =')
fm.fragmentShader=`varying vec2 paving;
float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711,.005837))));}
float noise(vec2 p){vec2 i=floor(p),u=smoothstep(vec2(0.),vec2(1.),fract(p));return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+1.),u.x),u.y);}
`+fm.fragmentShader.replace(/vec4 base = texture2DProj[^]*?1\.0 \);/,`
vec2 q=paving/vec2(1.1,.76);q.x+=mod(floor(q.y),2.)*.5;
vec2 seam=abs(fract(q)-.5);
float joint=smoothstep(.487,.5,max(seam.x,seam.y));
float grit=noise(paving*170.);
float wet=smoothstep(.32,.83,noise(paving*1.7)*.7+noise(paving*7.)*.2+grit*.1);
vec2 uv=vUv.xy/vUv.w+(vec2(grit,noise(paving*80.))-.5)*vec2(.012,.055)*(1.-wet*.88);
vec3 refl=texture2D(tDiffuse,uv).rgb;
vec3 stone=vec3(.082,.074,.068)*(.48+grit*.6+hash(floor(q))*.42);
gl_FragColor=vec4((stone+refl*(.13+.44*wet))*(1.-.72*joint),1.);
`)
box(iron,0,-.48,-8,6.59,.95,108)
box(0x302923,0,-1.01,-8,48,.12,120)
for(let s of [-1,1]){
box(0xd6af72,s*3.04,.004,-8,.092,.008,108)
for(let x of [4.13,5.57])box(iron,s*x,-.8,-8,.12,.19,108)
for(let z=-61;z<46;z+=.72)box(0x42332a,s*4.85,-.92,z,2.7,.13,.21)
}
// Vault and wrought iron trusses
const glass=new T.MeshBasicMaterial({color:0xadc3c6,side:T.DoubleSide,transparent:true,opacity:.77,depthWrite:false})
function arc(i,r=11){return [r*Math.cos(pi*i/24),6+r*.8*Math.sin(pi*i/24)]}
for(let i=0;i<24;i++){
let [x,y]=arc(i),[X,Y]=arc(i+1)
bar(glass,x,y,X,Y,-8,.025,108)
box(iron,x,y,-8,.09,.14,108)
}
for(let z=-60;z<=44;z+=2){
let big=z%8===0
for(let i=0;i<24;i++){
let a=arc(i),b=arc(i+1)
bar(iron,...a,...b,z,big?.19:.045,big?.25:.05)
if(big){bar(iron,...arc(i,10),...arc(i+1,10),z,.16,.2);bar(iron,...a,...arc(i+1,10),z,.084);bar(iron,...a,...arc(i,10),z,.068)}
}
if(big)for(let s of [-1,1]){
let x=s*10.5
box(iron,x,3,z,.6,7,.6)
bar(iron,x,3,s*7.4,11.3,z,.27)
}
}
for(let s of [-1,1]){
box(0x694537,s*11.1,2,-8,.3,8,108)
for(let z=-60;z<46;z+=3)panel(lit,s*10.92,3.6,z,2.6,3.4).rotation.y=H
}
for(let z of [-60,44]){
for(let i=-10;i<=10;i++)box(iron,i,7,z,.095,14,.1)
for(let y=4;y<15;y+=1.8)box(iron,0,y,z,22,.1,.12)
for(let i=0;i<=24;i++)bar(iron,0,6,...arc(i),z,.12)
}
for(let z=-56;z<44;z+=8){
box(iron,0,6.55,z,21,.22,.25)
box(iron,0,7.32,z,21,.13,.16)
for(let i=-10;i<10;i++)bar(iron,i,6.55+(i&1)*.77,i+1,7.32-(i&1)*.77,z,.08)
for(let s of [-1,1]){
let x=2.68*s
cyl(iron,x,3.3,z,.129,6.6)
for(let [y,r,h] of [[.45,.235,.9],[.1,.3,.2],[.98,.21,.12],[5.92,.2,.2],[6.28,.28,.42],[1.1,.155,.05],[5.72,.16,.06]])cyl(y===1.1||y===5.72?gold:iron,x,y,z,r,h)
for(let a of [-1,1])bar(iron,x,4.92,x+a*1.6,6.5,z,.13)
let lx=x-s*.78
box(iron,lx,5.5,z,.044,1.94,.044)
mesh(new T.ConeGeometry(.34,.23,32),iron,lx,4.55,z)
mesh(new T.SphereGeometry(.166),lit,lx,4.35,z)
glow(lx,4.34,z+.12,2.3)
}
if(z%16===-8||z%16===8){
box(iron,0,5.41,z,3,.91,.13)
panel(label('CENTRAL'),0,5.41,z+.07,2.96,.87)
for(let s of [-1,1])box(iron,s,6.2,z,.05,.8,.05)
}
}
// Station regulator
const dial=flat(tex(1024,1024,c=>{
c.translate(512,512);c.fillStyle='#ffe8b2';c.beginPath();c.arc(0,0,511,0,2*pi);c.fill()
c.fillStyle='#211910';c.font='bold 104px Georgia';c.textAlign='center';c.textBaseline='middle'
for(let i=0;i<60;i++){c.fillRect(i%5?-3:-7,-489,i%5?6:14,i%5?22:47);c.rotate(pi/30)}
for(let i=1;i<=12;i++)c.fillText(i,366*Math.sin(i*pi/6),-366*Math.cos(i*pi/6))
c.font='bold 32px Georgia';c.fillText('G. W. R.',0,-162)
for(let [a,l,w] of [[6.3*pi/6,261,32],[18*pi/30,414,21]]){c.save();c.rotate(a);c.beginPath();c.moveTo(-w,58);c.lineTo(-w,-l*.71);c.lineTo(0,-l);c.lineTo(w,-l*.71);c.lineTo(w,58);c.fill();c.restore()}
c.beginPath();c.arc(0,0,39,0,2*pi);c.fill()
}))
cyl(gold,0,5.98,0,.12,1.2)
for(let [z,r,c] of [[0,1.04,gold],[.09,.99,0x724118],[.12,.95,gold],[.15,.9,dark]])cyl(c,0,5,z,r,.28,H)
for(let s of [-1,1]){
mesh(new T.TorusGeometry(.955,.057,12,80),gold,0,5,s*.295)
panel(dial,0,5,s*.305,1.78,1.78).rotation.y=s===1?0:pi
cyl(gold,0,5,s*.326,.041,.04,H)
}
// Great Western locomotive
let e=group(-4.83,0,2.12),green=0x173a33
box(dark,0,.17,-6,3.04,.25,12.4,e)
cyl(green,0,1.63,-5.35,1.22,8.3,H,e)
for(let z=-1.65;z>-9;z-=1.4)cyl(gold,0,1.63,z,1.235,.06,H,e)
cyl(iron,0,1.63,-.77,1.24,1.76,H,e)
for(let [r,z,c] of [[1.22,.12,dark],[1.1,.18,iron],[.98,.22,dark],[.26,.28,iron],[.116,.34,gold]])cyl(c,0,1.63,z,r,.14,H,e)
for(let i=0;i<36;i++){
let a=i*pi/18
cyl(0x757069,1.155*Math.cos(a),1.63+1.155*Math.sin(a),.209,.033,.05,H,e)
if(i%6===0)bar(iron,0,1.63,.81*Math.cos(a),1.63+.81*Math.sin(a),.302,.05,.055,e)
}
box(red,0,.12,.28,3.12,.39,.29,e)
panel(label('  4073  ','#161716'),0,2.24,.36,.83,.24,e)
for(let s of [-1,1]){
cyl(dark,s*1.01,.1,.57,.17,.49,H,e);cyl(iron,s*1.01,.1,.86,.29,.1,H,e)
for(let y of [.032,.207])for(let i=0;i<6;i++)cyl(gold,s*(.15+.123*i),y,.434,.024,.03,H,e)
bar(iron,s*1.4,.31,s*1.4,1.87,0,.056,.06,e)
box(gold,s*1.24,1.91,-5,.055,.065,9.85,e)
for(let z=-1;z>-11;z-=1.84){
let w=group(s*1.41,-.02,z,e);w.rotation.y=H
cyl(iron,0,0,0,.85,.17,H,w);cyl(red,0,0,s*.1,.754,.04,H,w)
for(let i=0;i<8;i++)bar(dark,0,0,.72*Math.cos(i*pi/4),.72*Math.sin(i*pi/4),s*.14,.078,.05,w)
}
box(0x998776,s*1.59,-.12,-5.6,.07,.135,9.6,e)
}
for(let [y,r,h,c] of [[2.86,.48,.17,iron],[3.29,.32,.85,dark],[3.7,.41,.19,0xb4642a],[3.83,.46,.1,iron]])cyl(c,0,y,-.86,r,h,0,e)
for(let z of [-3.8,-6.5]){cyl(gold,0,2.92,z,.4,.38,0,e);mesh(new T.SphereGeometry(.4),gold,0,3.09,z,e)}
box(green,0,1.65,-10.41,3,3.12,2.75,e);box(dark,0,3.33,-10.41,3.25,.19,3,e)
for(let s of [-1,1])cyl(gold,s*.91,2.61,-9,.36,.08,H,e)
cyl(gold,0,2.96,.26,.242,.4,H,e);cyl(lit,0,2.96,.48,.189,.06,H,e);glow(0,2.96,.58,3.1,e)
// Passenger coaches
const wine=0x691e20,cream=0xd5ae78,windowMat=0x253538,crest=label('G W R','#651b19')
function coach(x,z){
let p=group(x,0,z)
box(wine,0,1.42,0,3.02,3.18,15.86,p)
box(dark,0,-.4,0,2.72,.5,15.7,p)
box(cream,0,2.04,0,3.06,1.63,15.88,p)
cyl(iron,0,2.99,0,1.63,15.98,H,p).scale.z=.53
for(let y of [.07,.99,1.18,2.78,2.92])box(gold,0,y,0,3.1,.038,15.85,p)
for(let s of [-1,1]){
for(let i=-5;i<=5;i++){
let a=i*1.41
box(0x593120,s*1.54,2,a,.055,1.3,1.18,p)
box(windowMat,s*1.58,2,a,.05,1.19,1.07,p)
box(R()<.26?lit:0x586364,s*1.615,2.42,a,.025,.24,1.01,p)
box(gold,s*1.62,2.26,a,.035,.04,1.07,p)
for(let j of [-1,1])box(0x966644,s*1.61,1.835,a+j*.447,.038,.85,.13,p)
box(0x48181a,s*1.523,.53,a,.03,.72,1.27,p)
box(wine,s*1.55,.53,a,.035,.64,1.19,p)
}
panel(crest,s*1.58,.53,0,1.12,.35,p).rotation.y=s*H
for(let a of [-6.5,-4.9,4.9,6.5])cyl(iron,s*1.32,-.42,a,.52,.23,0,p).rotation.z=H
}
}
for(let z=-52;z<=44;z+=16){coach(4.98,z);if(z<=-20||z>=28)coach(-4.98,z)}
// Leather luggage
const shade=flat(gradient([[0,'#080300fc'],[.52,'#0a0403ad'],[1,'#00000000']]))
shade.depthWrite=false
function luggage(x,z,w,h,d,a,color){
let p=group(x,0,z);p.rotation.y=a
panel(shade,0,.014,0,w*1.95,d*2.65,p).rotation.x=-H
let leather=new T.MeshPhongMaterial({map:tex(512,256,c=>{
c.fillStyle=color;c.fillRect(0,0,512,256)
for(let i=0;i<31000;i++){let x=R()*512,y=R()*256;c.fillStyle=R()<.5?'#21090024':'#ffc47d24';c.fillRect(x,y,R()*4,R()*2)}
for(let i=0;i<340;i++){c.fillStyle='#ffda963b';c.fillRect(R()*512,R()**4*256,1+R()*16,1)}
})})
let trim=0x402015
box(leather,0,h/2,0,w,h,d,p)
for(let s of [-1,1]){
for(let y of [.027,h-.027]){
box(trim,0,y,s*d/2,w,.04,.027,p)
box(trim,s*w/2,y,0,.035,.043,d,p)
box(0x65361c,s*(w/2-.051),y,0,.117,.091,d+.04,p)
cyl(gold,s*(w/2-.055),y,d/2+.024,.013,.016,H,p)
}
box(trim,s*w/2,h/2,0,.018,h,.033,p)
box(trim,s*w*.306,h/2,0,.08,h+.035,d+.045,p)
box(gold,s*w*.306,h*.69,d/2+.032,.11,.129,.025,p)
box(trim,s*w*.306,h*.69,d/2+.049,.067,.078,.015,p)
box(gold,s*.127,h+.024,0,.081,.056,.09,p)
box(trim,s*.127,h+.074,0,.039,.105,.056,p)
box(gold,s*.144,h*.91,d/2+.019,.07,.084,.031,p)
}
box(trim,0,h+.123,0,.288,.045,.059,p)
box(gold,0,h*.86,d/2+.016,.108,.114,.03,p)
panel(label('PARIS','#e5c883','#52261c'),-.153,h*.43,d/2+.01,.244,.102,p).rotation.z=.24
}
luggage(-.41,5.04,1.24,.79,.46,-.21,'#954622')
luggage(.61,5.37,.89,.61,.39,.32,'#bc7234')
// Batch repeated static ironwork, rolling stock and sleepers
scene.updateMatrixWorld(true)
let batches=new Map()
scene.traverse(o=>{
if(!o.isMesh||o===floor||o.material.transparent||o.geometry===plane)return
let k=o.geometry.uuid+o.material.uuid
if(!batches.has(k))batches.set(k,[])
batches.get(k).push(o)
})
for(let list of batches.values()){
if(list.length<4)continue
let batch=new T.InstancedMesh(list[0].geometry,list[0].material,list.length)
list.forEach((o,i)=>{batch.setMatrixAt(i,o.matrixWorld);o.removeFromParent()})
scene.add(batch)
}
const vapor=gradient([[0,'#fffdf9ed'],[.42,'#fff5e1a1'],[.8,'#ffe9d130'],[1,'#fff7e300']])
let clouds=Array.from({length:95},(_,i)=>{
let p=new T.Sprite(new T.SpriteMaterial({map:vapor,transparent:true,depthWrite:false,color:i%4?0xfff9eb:0xc4bfbc}))
scene.add(p);return p
})
let keys={},drag,joy,yaw=0,pitch=.087,step=0
cam.position.set(0,1.55,9.85)
let hint=document.querySelector('aside')
if(navigator.maxTouchPoints)hint.innerText='LEFT · WALK     RIGHT · LOOK'
onkeydown=e=>{keys[e.code]=1;hint.style.opacity=0}
onkeyup=e=>keys[e.code]=0
onblur=()=>{keys={};drag=joy=null}
onpointerdown=e=>{
hint.style.opacity=0
let point={id:e.pointerId,x:e.clientX,y:e.clientY,u:0,v:0}
if(e.pointerType==='touch'&&e.clientX<innerWidth/2)joy=point
else drag=point
}
onpointermove=e=>{
if(drag?.id===e.pointerId){
yaw-=(e.clientX-drag.x)*.004;pitch-=(e.clientY-drag.y)*.004
drag.x=e.clientX;drag.y=e.clientY
}
if(joy?.id===e.pointerId){joy.u=(e.clientX-joy.x)/50;joy.v=(e.clientY-joy.y)/50}
}
onpointerup=onpointercancel=e=>{if(drag?.id===e.pointerId)drag=null;if(joy?.id===e.pointerId)joy=null}
onresize=()=>{
cam.aspect=innerWidth/innerHeight;cam.fov=Math.max(60,Math.min(100,2*Math.atan(.91/cam.aspect)*180/pi))
cam.updateProjectionMatrix();renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));renderer.setSize(innerWidth,innerHeight)
}
onresize()
const clamp=T.MathUtils.clamp
function free(x,z){
if(Math.abs(x)>2.98||z>42||z< -58)return false
if(Math.abs(x)>2.23&&Math.abs(z-Math.round(z/8)*8)<.48)return false
return !(Math.abs(x)<1.32&&z>4.39&&z<5.99)
}
let last=0
function frame(ms){
let t=ms*.001,dt=Math.min(.065,t-last);last=t
clouds.forEach((o,i)=>{
let a=(i/95+t*.106)%1,b=a**.6
o.position.set(-4.83+a*5+Math.sin(i*99+t*.4)*b,3.82+b*6.3+.42*Math.sin(i*2)*b,1.26-a*3+b*Math.cos(i*4))
o.scale.setScalar(.48+b*3.3);o.material.opacity=.41*(1-a)**1.4
})
let k=n=>keys[n]||0
yaw+=(k('ArrowLeft')-k('ArrowRight'))*dt*1.65
pitch=clamp(pitch+(k('ArrowUp')-k('ArrowDown'))*dt,-1.42,1.45)
cam.rotation.set(pitch,yaw,0,'YXZ')
let v=new T.Vector3(k('KeyD')-k('KeyA')+(joy?.u||0),0,k('KeyS')-k('KeyW')+(joy?.v||0)).clampLength(0,1).multiplyScalar(dt*(k('ShiftLeft')?4:2.45)).applyAxisAngle(new T.Vector3(0,1,0),yaw)
let p=cam.position
if(free(p.x+v.x,p.z))p.x+=v.x
if(free(p.x,p.z+v.z))p.z+=v.z
step+=v.length()*4
p.y=1.55+Math.sin(step)*.021
renderer.render(scene,cam)
}
renderer.setAnimationLoop(frame)
