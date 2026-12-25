import * as T from 'three'

export function build(scene){
 const pi=Math.PI,V=T.Vector3
 let seed=123
 const rnd=()=>((seed=seed*16807%2147483647)/2147483647)
 const N=512, pat=document.createElement('canvas');pat.width=pat.height=N
 let ctx=pat.getContext('2d')
 ctx.fillStyle='#ddd';ctx.fillRect(0,0,N,N)
 for(let i=0;i<48000;i++){
  let x=rnd()*N,y=rnd()*N
  ctx.fillStyle=rnd()<.56?'#311f1210':'#ffffff22'
  ctx.fillRect(x,y,1+rnd()*3,1+rnd()**5*40)
 }
 let dirt=new T.CanvasTexture(pat); dirt.wrapS=dirt.wrapT=T.RepeatWrapping
 function mat(color,metalness=.55,roughness=.48){return new T.MeshStandardMaterial({color,metalness,roughness,map:dirt,roughnessMap:dirt,bumpMap:dirt,bumpScale:.002})}
 const soot=mat(0x25282a,.44,.67),iron=mat(0x404348),black=mat(0x121515),steel=mat(0x96918a,.78,.37),red=mat(0xb62619,.32),brass=mat(0xe5a447,.74,.34),copper=mat(0xb96430,.68,.41),paint=mat(0x193835,.47,.39),glass=mat(0x231d16,.78,.19)
 const batches=new Map(), geos={},cube=new T.BoxGeometry(),ball=new T.SphereGeometry(1,24,16)
 function part(g,m,x,y,z,a=1,b=1,c=1,q=null){
  if(!batches.has(m)) batches.set(m,new Map())
  let batch=batches.get(m)
  if(!batch.has(g))batch.set(g,[])
  let transform=new T.Matrix4().compose(new V(x-4.1,y,z),q||new T.Quaternion(),new V(a,b,c));batch.get(g).push(transform)
 }
 function box(m,x,y,z,w,h,l){part(cube,m,x,y,z,w,h,l)}
 function sphere(m,x,y,z,w,h=w,l=w){part(ball,m,x,y,z,w,h,l)}
 function cyl(m,x,y,z,r,h,axis='y',top=1){
  let n=r>.5?64:r>.15?40:r>.045?20:10,key=n+':'+top
  let g=geos[key]??=new T.CylinderGeometry(top,1,1,n)
  part(g,m,x,y,z,r,h,r,axis==='y'?null:new T.Quaternion().setFromAxisAngle(axis==='x'?new V(0,0,1):new V(1,0,0),pi/2))
 }
 function pipe(m,r,...pts){
  let path=new T.CatmullRomCurve3(pts.map(p=>new V(...p)))
  part(new T.TubeGeometry(path,pts.length*5,r,8),m,0,0,0)
 }
 function label(txt,x,y,z,w,h,side=false){
  let c=document.createElement('canvas'); c.width=512;c.height=128
  let a=c.getContext('2d');a.fillStyle='#181513';a.fillRect(0,0,512,128);a.strokeStyle=a.fillStyle='#f4dcad';a.lineWidth=4;a.strokeRect(5,5,502,118)
  a.font='bold 104px Georgia, serif';a.textAlign='center';a.fillText(txt,256,99,480)
  let map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace
  let m=new T.MeshStandardMaterial({map,roughness:.53})
  part(new T.PlaneGeometry(),m,x,y,z,w,h,1,side?new T.Quaternion().setFromAxisAngle(new V(0,1,0),pi/2):null)
 }
 // main frames, wheels and rods
 box(black,0,.18,-7.1,1.19,.87,12.9)
 box(iron,0,.72,-7,2.77,.11,12.6)
 for(let s of [-1,1]){
  box(black,s*1.38,.65,-7,.064,.15,12.62)
  box(brass,s*1.414,.7,-7,.01,.016,12.62)
  for(let z of [-1.65,-3.05,-5,-7.06,-9.12,-11.6,-14.7,-16.2,-18.38,-19.88]){
   let r=z<-4&&z>-10?.989:.5,y=r-.85
   cyl(black,.71*s,y,z,r,.145,'x')
   cyl(steel,.78*s,y,z,r,.038,'x')
   cyl(black,.809*s,y,z,r-.062,.026,'x')
   for(let i=0;i<9;i++)part(cube,iron,.827*s,y,z,.044,.039,2*r-.1,new T.Quaternion().setFromAxisAngle(new V(1,0,0),i*pi/9))
   cyl(iron,.86*s,y,z,.145,.15,'x')
   cyl(steel,.938*s,y,z,.091,.03,'x')
   if(r>.6){
    cyl(iron,s*1.04,y-.215,z+.2,.117,.49,'x')
    cyl(brass,s*1.301,y-.215,z+.2,.094,.04,'x')
    cyl(steel,s*1.33,y-.215,z+.2,.052,.036,'x')
    let arch=geos.arch??=new T.CylinderGeometry(1.06,1.06,.28,48,true,.56,pi-1.12)
    part(arch,paint,.77*s,y,z,1,1,1,new T.Quaternion().setFromAxisAngle(new V(0,0,1),pi/2))
    let flange=geos.flange??=new T.RingGeometry(.97,1.063,48,1,.56,pi-1.12)
    part(flange,paint,.909*s,y,z,1,1,1,new T.Quaternion().setFromAxisAngle(new V(0,1,0),s*pi/2))
   }
  }
  box(steel,s*1.17,-.076,-6.85,.075,.142,4.2)
  box(iron,s*1.21,-.076,-6.85,.01,.064,3.88)
  cyl(soot,s*1.08,.16,-3.1,.367,1.09,'z')
  cyl(iron,s*1.08,.16,-2.55,.35,.06,'z')
  box(steel,s*1.35,.036,-5.28,.071,.12,3.22)
  for(let i=0;i<40;i++)cyl(iron,s*1.422,.64,-.8-i*.31,.017,.016,'x')
 }
 // boiler and smokebox
 cyl(paint,0,1.93,-6.87,1.041,7.78,'z')
 cyl(soot,0,1.93,-2.25,1.055,1.94,'z')
 for(let z of [-1.31,-3.2,-4.83,-6.46,-8.09,-9.72]){
  cyl(iron,0,1.93,z,1.07,.093,'z')
  cyl(z<-3?brass:steel,0,1.93,z+.024,1.074,.012,'z')
 }
 cyl(iron,0,1.93,-1.254,1.065,.104,'z')
 cyl(soot,0,1.93,-1.191,1.033,.047,'z')
 cyl(black,0,1.93,-1.157,.935,.073,'z')
 cyl(steel,0,1.93,-1.119,.899,.028,'z')
 sphere(soot,0,1.93,-1.122,.895,.897,.17)
 for(let i=0;i<48;i++){
  let t=i*pi/24,x=Math.cos(t),y=Math.sin(t)
  sphere(iron,x*.991,1.93+y*.991,-1.16,.026)
  if(i%6===0){
   part(cube,iron,x*.904,1.93+y*.904,-1.062,.199,.046,.083,new T.Quaternion().setFromAxisAngle(new V(0,0,1),t))
   cyl(steel,x*.943,1.93+y*.943,-1.01,.04,.052,'z')
  }
 }
 for(let s of [-1,1]){
  box(iron,.593,1.93+s*.24,-.992,.62,.074,.077)
  cyl(iron,.897,1.93+s*.24,-1.037,.079,.237)
  cyl(brass,.897,2.053+s*.24,-1.037,.055,.027)
  for(let i=0;i<4;i++)sphere(steel,.323+i*.156,1.93+s*.24,-.946,.021)
 }
 cyl(iron,0,1.93,-.925,.132,.11,'z')
 cyl(brass,0,1.93,-.856,.088,.053,'z')
 cyl(steel,0,1.93,-.813,.051,.074,'z')
 for(let i of [-.51,1])part(cube,steel,.15*Math.cos(i),1.93+.15*Math.sin(i),-.797,.365,.04,.046,new T.Quaternion().setFromAxisAngle(new V(0,0,1),i))
 box(black,0,2.482,-.975,.754,.2,.08);label('4 4 8 2',0,2.482,-.933,.735,.19)
 // stack
 cyl(soot,0,2.996,-2.1,.44,.188,'y',.565)
 cyl(soot,0,3.334,-2.1,.226,.56,'y',1.3)
 cyl(iron,0,3.57,-2.1,.326,.083)
 cyl(copper,0,3.63,-2.1,.315,.098)
 cyl(black,0,3.68,-2.1,.288,.006)
 for(let z of [-4.07,-7.34]){
  let m=z===-4.07?brass:paint
  cyl(m,0,2.964,z,.547,.185,'y',.739)
  cyl(m,0,3.103,z,.398,.204)
  sphere(m,0,3.194,z,.398,.271,.398)
 }
 for(let s of [-1,1]){
  pipe(steel,.027,[s*.2,2.79,-1.049],[s*.693,2.65,-1.119],[s*1.033,2.402,-1.31],[s*1.08,2.359,-1.727],[s*1.08,2.359,-10.6])
  for(let z=-1.78;z>-10.5;z-=1.067){
   cyl(iron,s*1.005,2.359,z,.025,.176,'x')
   sphere(brass,s*1.079,2.359,z,.046)
  }
  pipe(copper,.046,[s*.533,1.404,-1.96],[s*1.141,1.23,-2.11],[s*1.196,1.15,-2.503],[s*1.196,1.15,-10.66])
  pipe(iron,.118,[s*.848,1.616,-2.103],[s*1.12,1.558,-2.133],[s*1.286,1.203,-2.433],[s*1.3,.66,-2.844])
  for(let z=-2.666;z>-10.3;z-=.687)cyl(brass,s*1.196,1.15,z,.065,.064,'z')
  box(black,s*.619,1,-1.682,.16,.587,1.156)
 }
 // beam, sprung buffers, coupler chain and lantern
 box(red,0,.362,-.602,2.968,.468,.224)
 for(let s of [-1,1]){
  for(let i=0;i<8;i++)for(let y of [.18,.536])sphere(i===3?steel:red,s*(.137+i*.18),y,-.479,.031)
  box(iron,s*.93,.374,-.47,.407,.394,.06)
  cyl(black,s*.93,.374,-.356,.174,.235,'z')
  cyl(steel,s*.93,.374,-.187,.117,.168,'z')
  cyl(iron,s*.93,.374,-.087,.27,.087,'z')
  sphere(soot,s*.93,.374,-.047,.262,.262,.047)
  pipe(black,.047,[s*.472,.386,-.545],[s*.558,.257,-.26],[s*.485,-.195,-.269],[s*.334,-.28,-.438],[s*.323,.156,-.68])
 }
 box(iron,0,.367,-.351,.206,.231,.279)
 for(let i=0;i<4;i++)part(new T.TorusGeometry(.077,.023,8,20),steel,0,.292-i*.143,-.206,1,1.358,1,new T.Quaternion().setFromAxisAngle(new V(0,1,0),i*pi/2))
 box(iron,0,.789,-.871,.296,.321,.285)
 cyl(iron,0,1.034,-.845,.177,.346,'z')
 cyl(brass,0,1.034,-.674,.167,.075,'z')
 cyl(new T.MeshBasicMaterial({color:new T.Color(6.4,3.89,1.27)}),0,1.034,-.631,.136,.017,'z')
 cyl(black,0,1.209,-.846,.089,.144)
 cyl(iron,0,1.281,-.846,.119,.034)
 let glow=document.createElement('canvas');glow.width=glow.height=128
 let p=glow.getContext('2d'),grad=p.createRadialGradient(64,64,0,64,64,64)
 ;[1,.48,.16,.068,.02,0].forEach((v,i)=>grad.addColorStop(i/5,'rgba(255,161,64,'+v+')'))
 p.fillStyle=grad;p.fillRect(0,0,128,128)
 let lamp=new T.Sprite(new T.SpriteMaterial({map:new T.CanvasTexture(glow),blending:T.AdditiveBlending,depthWrite:false}))
 lamp.scale.setScalar(1.82);lamp.position.set(-4.1,1.034,-.57);scene.add(lamp)
 // cab, tender and coal
 box(paint,0,1.59,-11.954,2.795,1.739,2.725)
 box(paint,0,2.899,-10.625,2.795,1.08,.134)
 box(soot,0,3.463,-12.014,2.958,.16,3.11)
 sphere(iron,0,3.527,-12.014,1.473,.133,1.522)
 box(paint,0,1.384,-17.234,2.769,2.085,6.841)
 box(black,0,.329,-17.234,2.914,.547,6.858)
 for(let s of [-1,1]){
  for(let i=0;i<4;i++)box(paint,s*1.364,2.877,-10.667-i*.872,.09,.976,.088)
  box(glass,s*1.359,2.88,-11.136,.031,.882,.899)
  box(paint,s*1.356,2.599,-17.234,.091,.465,6.848)
  for(let y of [.858,2.349]){
   box(brass,s*1.396,y,-17.234,.031,.023,6.743)
   box(brass,s*1.405,y,-11.954,.027,.021,2.706)
  }
  for(let i=0;i<5;i++)box(iron,s*1.385,.479-i*.217,-13.589,.421,.059,.56)
 }
 label('4482',1.406,1.683,-11.954,1.209,.326,true)
 label('L N E R',1.39,1.621,-17.234,2.65,.662,true)
 for(let i=0;i<192;i++)part(cube,soot,rnd()*2.174-1.087,2.506+rnd()*.284,-14.214-rnd()*5.865,.28,.245,.285,new T.Quaternion().setFromEuler(new T.Euler(rnd(),rnd(),rnd())))
 for(let [m,group] of batches)for(let [g,transforms] of group){
  let mesh=new T.InstancedMesh(g,m,transforms.length)
  transforms.forEach((t,i)=>mesh.setMatrixAt(i,t))
  mesh.castShadow=mesh.receiveShadow=true;scene.add(mesh)
 }
}
