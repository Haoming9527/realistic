import * as T from 'three'
import {Reflector} from '../lib/Reflector.js'
import {build as engine} from './engine.js'
import {build as coach} from './coach.js'
import {build as props} from './props.js'
const scene=new T.Scene(),cam=new T.PerspectiveCamera(64,1,.035,260),r=new T.WebGLRenderer({antialias:true})
document.body.append(r.domElement)
onresize=()=>{cam.aspect=innerWidth/innerHeight;cam.fov=cam.aspect<1?83:64;cam.updateProjectionMatrix();r.setPixelRatio(Math.min(devicePixelRatio,1.5));r.setSize(innerWidth,innerHeight)}
onresize()
r.toneMapping=T.ACESFilmicToneMapping
r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap
const V=T.Vector3,pi=Math.PI
let seed=2047
function rand(){return (seed=Math.imul(seed,16807)>>>0)/4294967296}
function texture(n,paint){let c=document.createElement('canvas');c.width=c.height=n;paint(c.getContext('2d'),n);let t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;return t}
const env=texture(512,(c,n)=>{
let g=c.createLinearGradient(0,0,0,n)
for(let [p,col] of [[0,'#7293af'],[.39,'#fff5de'],[.5,'#ffbc72'],[.51,'#554c46'],[1,'#282528']])g.addColorStop(p,col)
c.fillStyle=g;c.fillRect(0,0,n,n)
for(let i=0;i<60;i++){c.fillStyle='#131d24aa';c.fillRect(i*9,85,2,160);c.fillRect(i*9,210+rand()*35,9,75)}
})
env.colorSpace=T.SRGBColorSpace;env.mapping=T.EquirectangularReflectionMapping;scene.environment=env;scene.environmentIntensity=1.15
scene.fog=new T.FogExp2(0xffcf96,.028)
const sun=new T.DirectionalLight(0xffc17c,4.3)
sun.position.set(3,7,-28);sun.castShadow=true
Object.assign(sun.shadow.camera,{left:-12,right:12,bottom:-8,top:9,far:65})
sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=.015
scene.add(sun,new T.HemisphereLight(0xfff2e2,0xa5826b,1.05))
const sky=new T.Mesh(new T.SphereGeometry(180,48,32),new T.ShaderMaterial({side:T.BackSide,vertexShader:`varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,fragmentShader:`varying vec3 v;void main(){vec3 d=normalize(v);float a=length(d-normalize(vec3(.034,.079,-1.)));vec3 col=mix(vec3(2.,1.09,.49),vec3(.23,.53,.84),smoothstep(.02,.58,d.y));gl_FragColor=vec4(col+vec3(1.,.57,.18)*(.034/(.002+a*a)+14.*(1.-smoothstep(.016,.018,a))),1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`}))
scene.add(sky)
engine(scene);coach(scene);props(scene)
const iron=new T.MeshStandardMaterial({color:0x26363a,metalness:.62,roughness:.39}),stone=new T.MeshStandardMaterial({color:0x53463e}),gold=new T.MeshStandardMaterial({color:0xb08a56,metalness:.68}),bulb=new T.MeshBasicMaterial({color:new T.Color(6,3,1)})
let batches=new Map(),dummy=new T.Object3D(),cube=new T.BoxGeometry(),ball=new T.SphereGeometry(.5,12,10)
function part(m,x,y,z,w,h,d,a=0,g=cube){dummy.position.set(x,y,z);dummy.scale.set(w,h,d);dummy.rotation.set(0,0,a);dummy.updateMatrix();if(!batches.has(m))batches.set(m,[g,[]]);batches.get(m)[1].push(dummy.matrix.clone())}
function bar(x,y,X,Y,z,w,d=w){part(iron,(x+X)/2,(y+Y)/2,z,Math.hypot(X-x,Y-y),w,d,Math.atan2(Y-y,X-x))}
for(let s of [-1,1]){
part(stone,s*11,-.55,-14,10,1,120)
part(iron,s*14,4,-14,.4,9,120)
for(let x of [3.36,4.84])part(iron,s*x,-.925,-14,.09,.15,120)
for(let z=-74;z<46;z+=.64)part(stone,s*4.1,-1.08,z,2.8,.16,.23)
for(let z=-72;z<=42;z+=6){
let x=s*7
part(iron,x,3.5,z,.34,7,.34)
for(let [y,w,h] of [[.5,.62,1],[1,.67,.09],[5.8,.5,.15],[6,.64,.14],[6.25,.82,.31]])part(iron,x,y,z,w,h,w)
bar(x,4.4,x-s*2,6.75,z,.16)
bar(x,4.4,x+s*2,6.75,z,.16)
part(iron,x,6.72,z,.32,.48,6)
part(iron,s*2,5.8,z,.036,2.6,.036)
part(iron,s*2,4.49,z,.44,.12,.44)
part(bulb,s*2,4.31,z,.32,.39,.32,0,ball)
}
}
part(stone,0,-1.25,-14,32,.2,120)
part(stone,0,-.515,-14,4.8,1,120)
const panes=Array.from({length:7},()=>new T.MeshBasicMaterial({color:new T.Color(.42+rand()*.22,.61+rand()*.15,.71+rand()*.18),transparent:true,opacity:.22+rand()*.32,depthWrite:false}))
for(let i=0;i<32;i++){
let a=i*pi/32,b=a+pi/32
let x=12*Math.cos(a),X=12*Math.cos(b),y=6.9+6*Math.sin(a),Y=6.9+6*Math.sin(b)
part(iron,x,y,-15,.074,.115,120)
for(let z=-72;z<=42;z+=6){
bar(x,y,X,Y,z,.18,.23);bar(x,y-.72,X,Y-.72,z,.105,.15)
bar(x,y-.72,X,Y,z,.064);bar(x,y,x,y-.72,z,.05)
for(let k=0;k<3;k++){
bar(x,y,X,Y,z+k*2,.055)
part(panes[Math.floor(rand()*7)],(x+X)/2,(y+Y)/2+.04,z+k*2+1,Math.hypot(X-x,Y-y),.018,2,Math.atan2(Y-y,X-x))
}
}}
for(let z=-72;z<=42;z+=6){
bar(-12,7,12,7,z,.14);bar(-12,7.62,12,7.62,z,.08)
for(let i=-12;i<12;i++)bar(i,7,i+1,7.62,z,.044)
for(let s of [-1,1]){bar(0,12.2,7*s,7,z,.063);bar(0,7,0,12.3,z,.07);bar(7*s,7,7*s,11,z,.14)}
}
for(let z of [-72,42])for(let x=-12;x<=12;x++)part(iron,x,7,z,.08,13,.12)
for(let [m,[g,list]] of batches){let mesh=new T.InstancedMesh(g,m,list.length);list.forEach((a,i)=>mesh.setMatrixAt(i,a));mesh.castShadow=m===iron;scene.add(mesh)}
// Periodic fractal noise for wet slabs and vapor
const grid=Float32Array.from({length:65536},rand)
function noise(x,y,n){
x*=n;y*=n
let a=Math.floor(x),b=Math.floor(y),u=x-a,v=y-b
u=u*u*(3-2*u);v=v*v*(3-2*v)
function at(i,j){return grid[(i%n+256*(j%n))&65535]}
return (at(a,b)*(1-u)+at(a+1,b)*u)*(1-v)+(at(a,b+1)*(1-u)+at(a+1,b+1)*u)*v
}
function fb(x,y){return noise(x,y,4)*.42+noise(x,y,8)*.26+noise(x,y,16)*.15+noise(x,y,32)*.1+noise(x,y,64)*.07}
const pavement=texture(1024,(c,n)=>{
let im=c.createImageData(n,n),data=im.data
for(let i=0;i<n*n;i++){
let x=i%n,y=i>>10,u=x/n,v=y/n,h=fb(u,v),g=rand(),row=Math.floor(y/128),dx=(x+row*64)%128,dy=y%128,j=Math.min(dx,128-dx,dy,128-dy)
data[4*i]=Math.max(0,Math.min(255,128+(h-.5)*740+(g-.5)*48))
data[4*i+1]=128+(g-.5)*98+(noise(u,v,180)-.5)*67
data[4*i+2]=(j<1.7+g?.27:j<3?1.3:1)*(64+g*42+noise(u,v,105)*32+25*noise(u,v,8)+grid[row*10+Math.floor((x+row*64)/128)%8]*34)
data[4*i+3]=255
}c.putImageData(im,0,0)})
pavement.anisotropy=8
const floor=new Reflector(new T.PlaneGeometry(4.8,120),{textureWidth:896,textureHeight:512,multisample:0,clipBias:.0001})
floor.rotation.x=-pi/2;floor.position.z=-14
let mat=floor.material
mat.uniforms.paving={value:pavement}
mat.vertexShader='varying vec2 tile;\n'+mat.vertexShader.replace('vUv =','tile=position.xy/4.8; vUv =')
mat.fragmentShader='uniform sampler2D paving;varying vec2 tile;\n'+mat.fragmentShader.replace('vec4 base = texture2DProj( tDiffuse, vUv );',`
vec3 p=texture2D(paving,tile).rgb;
float wet=smoothstep(.32,.71,p.r);
vec2 uv=vUv.xy/vUv.w;
float e=(1.-wet)*.033+.003;
uv+=e*vec2(p.g-.5,texture2D(paving,tile.yx).g-.5);
vec3 mirror=texture2D(tDiffuse,uv).rgb;
float edge=abs(tile.x)*4.8;
float stripe=1.-smoothstep(.032,.038,abs(edge-2.12));
vec3 body=mix(vec3(.124,.113,.101),vec3(.65,.49,.29),stripe+step(2.28,edge)*.44);
vec3 result=(body*(1.-.63*wet)+mirror*(.17+.58*wet))*p.b*p.b*1.85;
`).replace('blendOverlay( base.rgb, color )','result')
scene.add(floor)
const shadows=new T.Mesh(new T.PlaneGeometry(4.8,120),new T.ShadowMaterial({opacity:.37,depthWrite:false}));shadows.rotation.x=-pi/2;shadows.position.set(0,.001,-14);shadows.receiveShadow=true;shadows.renderOrder=-1;scene.add(shadows)
const smoke=texture(256,(c,n)=>{
let im=c.createImageData(n,n)
for(let i=0;i<n*n;i++){
let u=i%n/n,v=(i>>8)/n,f=fb(u,v),alpha=Math.max(0,1-2*Math.hypot(u-.5,v-.5)+(f-.52)*.63)
im.data.set([255,248,231,Math.min(255,alpha*f*540)],4*i)}
c.putImageData(im,0,0)})
const plumes=Array.from({length:54},(_,i)=>{
let a=new T.Sprite(new T.SpriteMaterial({map:smoke,depthWrite:false,transparent:true,rotation:rand()*6,color:new T.Color(1.85,1.48,1.1)}))
scene.add(a);return a})
const glow=texture(256,c=>{let g=c.createRadialGradient(128,128,0,128,128,128);for(let [k,v] of [[0,1],[.08,.65],[.28,.21],[.6,.07],[1,0]])g.addColorStop(k,'rgba(255,182,87,'+v+')');c.fillStyle=g;c.fillRect(0,0,256,256)})
glow.colorSpace=T.SRGBColorSpace
function halo(x,y,z,size,opacity){let a=new T.Sprite(new T.SpriteMaterial({map:glow,opacity,depthWrite:false,transparent:true,blending:T.AdditiveBlending,fog:false}));a.position.set(x,y,z);a.scale.setScalar(size);scene.add(a);return a}
for(let z=-72;z<=42;z+=6)for(let s of [-1,1])halo(2*s,4.31,z+.16,1.8,.54)
const flare=halo(0,0,0,19,.73)
const keys=new Set(),p=cam.position
let yaw,pitch,drag=null,stick=null,mx=0,mz=0
function reset(){p.set(0,1.55,innerWidth<innerHeight?8:6);yaw=0;pitch=.045}
reset()
onkeydown=e=>{keys.add(e.code);if(e.code==='KeyR'||e.code==='Home')reset()}
onkeyup=e=>keys.delete(e.code)
onblur=()=>{keys.clear();drag=stick=null;mx=mz=0}
onpointerdown=e=>{r.domElement.setPointerCapture(e.pointerId);let a={id:e.pointerId,x:e.clientX,y:e.clientY};if(e.pointerType==='touch'&&a.x<innerWidth*.4)stick=a;else drag=a}
onpointermove=e=>{
if(stick?.id===e.pointerId){mx=T.MathUtils.clamp((e.clientX-stick.x)/65,-1,1);mz=T.MathUtils.clamp((stick.y-e.clientY)/65,-1,1)}
if(drag?.id===e.pointerId){yaw-=(e.clientX-drag.x)*.004;pitch-=(e.clientY-drag.y)*.004;drag.x=e.clientX;drag.y=e.clientY}}
onpointerup=onpointercancel=e=>{if(e.pointerId===drag?.id)drag=null;if(e.pointerId===stick?.id){stick=null;mx=mz=0}}
const clock=new T.Clock()
let time=0
function clear(x,z){return Math.abs(x)<2.19&&z>-69&&z<39&&!(x>.1&&x<1.69&&z>1.89&&z<3.29)}
function draw(){
let dt=Math.min(.08,clock.getDelta()),k=a=>+keys.has(a)
time+=dt
yaw+=(k('ArrowLeft')-k('ArrowRight'))*dt*1.6
pitch=T.MathUtils.clamp(pitch+(k('PageUp')-k('PageDown'))*dt,-1.48,1.48)
let x=k('KeyD')-k('KeyA')+mx,z=k('KeyW')-k('KeyS')+k('ArrowUp')-k('ArrowDown')+mz,d=dt*(k('ShiftLeft')?5:2.4)/Math.max(1,Math.hypot(x,z))
let X=p.x+d*(x*Math.cos(yaw)-z*Math.sin(yaw)),Z=p.z-d*(x*Math.sin(yaw)+z*Math.cos(yaw))
if(clear(X,p.z))p.x=X
if(clear(p.x,Z))p.z=Z
cam.rotation.set(pitch,yaw,0,'YXZ')
sky.position.copy(p)
flare.position.copy(p).add(new V(.68,1.58,-20))
plumes.forEach((a,i)=>{
let t=(i/plumes.length+time*.118)%1
a.position.set(-4.1+t*t*3.7+t*.65*Math.sin(i*2),3.68+t*5.9,-2.1+t*1.9+Math.sin(i*8)*t)
a.scale.setScalar(.48+3.4*t);a.material.opacity=.48*(1-t)**1.4;a.material.rotation=3*i+t*2
})
r.render(scene,cam);r.shadowMap.autoUpdate=false
}
r.setAnimationLoop(draw)
