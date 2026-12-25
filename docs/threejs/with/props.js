import * as T from 'three'
import { RoundedBoxGeometry } from '../lib/RoundedBoxGeometry.js'
import { mergeGeometries } from '../lib/BufferGeometryUtils.js'

export function build(scene) {
  const pi=Math.PI, v=(...a)=>new T.Vector3(...a)
  let seed=271
  const rnd=()=> (seed=seed*16807%2147483647)/2147483647
  function paint(size,draw){
    const c=document.createElement('canvas')
    c.width=c.height=size
    const g=c.getContext('2d')
    draw(g,size)
    const t=new T.CanvasTexture(c)
    t.colorSpace=T.SRGBColorSpace
    t.anisotropy=4
    return t
  }
  function wear(g,n){
    for(let k=4;k<=n;k*=2){
      let c=document.createElement('canvas')
      c.width=c.height=k
      let ctx=c.getContext('2d'),im=ctx.createImageData(k,k)
      for(let i=0;i<k*k*4;i+=4){
        let shade=rnd()*255
        im.data[i]=im.data[i+1]=im.data[i+2]=shade
        im.data[i+3]=255
      }
      ctx.putImageData(im,0,0)
      g.globalCompositeOperation='overlay'
      g.globalAlpha=k===n?.32:.115
      g.drawImage(c,0,0,n,n)
    }
    g.globalCompositeOperation='source-over'
    g.globalAlpha=1
  }
  const patina=paint(512,(g,n)=>{
    g.fillStyle='#bbb5a9';g.fillRect(0,0,n,n);wear(g,n)
  })
  const mat=(color,metalness=.05,roughness=.47,map=null)=>new T.MeshStandardMaterial({color,metalness,roughness,map})
  const brass=mat(0xffc067,.83,.26,patina), bronze=mat(0xae7541,.74,.43,patina),black=mat(0x191814,.37,.44), dark=mat(0x3b1b10,.02,.48,patina)
  function add(p,geo,m,x=0,y=0,z=0){
    let o=new T.Mesh(geo,m)
    p.add(o);o.position.set(x,y,z)
    o.castShadow=o.receiveShadow=!m.transparent
    return o
  }
  const box=(p,m,x,y,z,w,h,d,r=.003)=>add(p,new RoundedBoxGeometry(w,h,d,2,r),m,x,y,z)
  const cyl=(p,m,y,r,h)=>add(p,new T.CylinderGeometry(r,r,h,32),m,0,y,0)
  const clock=new T.Group()
  clock.position.set(1.32,3.36,0)
  cyl(clock,black,4.56,.032,8.16)
  for(let [y,r,h,m] of [[.65,.109,.1,bronze],[.7,.129,.022,brass],[.774,.067,.13,bronze],[.83,.082,.028,brass],[.872,.049,.075,bronze],[1.12,.044,.035,brass]])cyl(clock,m,y,r,h)
  const casing=add(clock,new T.CylinderGeometry(.627,.627,.25,96),bronze)
  casing.rotation.x=pi/2
  const dial=paint(1024,(g,n)=>{
    g.translate(512,512)
    let grad=g.createRadialGradient(-32,32,120,0,0,512)
    grad.addColorStop(0,'#fff6d8');grad.addColorStop(.85,'#edd6a6');grad.addColorStop(1,'#82603d')
    g.fillStyle=grad;g.fillRect(-512,-512,n,n)
    g.fillStyle=g.strokeStyle='#211b15'
    for(let i=0;i<60;i++){
      g.save();g.rotate(pi*i/30)
      if(i%5===0)g.fillRect(-10,-475,20,55)
      else g.fillRect(-4,-475,8,30)
      g.restore()
    }
    g.textAlign='center';g.textBaseline='middle'
    g.font='bold 125px Georgia,serif'
    for(let i=1;i<=12;i++)g.fillText(i,349*Math.sin(i*pi/6),-349*Math.cos(i*pi/6)+7)
    for(let r of [482,414,409]){
      g.beginPath();g.arc(0,0,r,0,2*pi);g.lineWidth=3;g.stroke()
    }
    g.font='bold 31px Georgia,serif';g.fillText('G. W. R.',0,-192)
    g.font='17px Georgia,serif';g.fillText('L O N D O N',0,-162)
    g.resetTransform();wear(g,n)
  })
  const ivory=mat(0xffffff,0,.61,dial)
  ivory.emissiveMap=dial;ivory.emissive.set(0xffcf8c);ivory.emissiveIntensity=.68
  for(let side of [-1,1]){
    const face=new T.Group()
    clock.add(face);face.rotation.y=side<0?pi:0
    add(face,new T.CircleGeometry(.56,96),ivory,0,0,.129)
    for(let [radius,tube,z,m] of [[.56,.015,.14,black],[.58,.015,.145,brass],[.606,.029,.126,brass],[.625,.009,.085,brass],[.625,.006,.068,brass]]){
      add(face,new T.TorusGeometry(radius,tube,12,96),m,0,0,z)
    }
    for(let [a,h,w,z] of [[6.3*pi/6,.312,.031,.143],[18*pi/30,.465,.021,.157]]){
      let shape=new T.Shape()
      shape.moveTo(0,h)
      for(let [x,y] of [[-w,h*.69],[-.59*w,h*.42],[-w,-.065],[0,-.09],[w,-.065],[.59*w,h*.42],[w,h*.69]])shape.lineTo(x,y)
      shape.closePath()
      add(face,new T.ExtrudeGeometry(shape,{depth:.008,bevelEnabled:false}),black,0,0,z).rotation.z=-a
    }
    add(face,new T.SphereGeometry(.035,20,12),black,0,0,.163)
    add(face,new T.SphereGeometry(.016,16,10),brass,0,0,.187)
  }
  scene.add(clock)
  const shadow=paint(256,(g,n)=>{
    g.fillStyle='black'
    g.filter='blur(11px)'
    g.fillRect(37,55,182,146)
  })
  const shade=new T.MeshBasicMaterial({map:shadow,transparent:true,opacity:.86,depthWrite:false})
  function luggage(x,z,w,h,d,yaw,color,large){
    const p=new T.Group()
    p.position.set(x,0,z);p.rotation.y=yaw
    scene.add(p)
    add(p,new T.PlaneGeometry(w*1.53,d*2.13),shade,0,.004,0).rotation.x=-pi/2
    const leather=paint(512,(g,n)=>{
      g.fillStyle=color;g.fillRect(0,0,n,n)
      wear(g,n)
      for(let i=0;i<2600;i++){
        const x=rnd()*n,y=rnd()*n
        if(Math.min(x,y,n-x,n-y)>rnd()*37 && rnd()>.09)continue
        g.strokeStyle=rnd()>.2?'rgba(255,199,135,.28)':'rgba(15,8,5,.22)'
        g.lineWidth=rnd()*2
        g.beginPath();g.moveTo(x,y);g.lineTo(x+rnd()**4*46-3,y+rnd()*10-4);g.stroke()
      }
    })
    const body=mat(0xffffff,.02,.56,leather)
    body.bumpMap=leather;body.bumpScale=.0015
    const binding=mat(large?0x692b15:0x512013,.02,.43,patina)
    box(p,body,0,h/2,0,w,h,d,.037)
    box(p,dark,0,h/2,.027,w+.004,h+.004,.032,.012)
    box(p,binding,0,h/2,.035,w+.008,h+.008,.015,.007)
    for(let s of [-1,1]){
      let a=s*w*.32
      box(p,dark,a,h/2,0,.056,h+.017,d+.017,.014)
      box(p,binding,a,h/2,0,.049,h+.019,d+.019,.013)
      for(let t of [-1,1]){
        box(p,binding,s*(w/2-.045),h/2+t*(h/2-.04),0,.098,.09,d+.01,.025)
        for(let side of [-1,1]){
          let X=s*(w/2-.039),Y=h/2+t*(h/2-.032)
          box(p,bronze,X,Y,side*(d/2-.011),.079,.066,.045,.02)
          for(let k of [-1,1])add(p,new T.SphereGeometry(.005,8,6),brass,X+k*.014,Y,side*(d/2+.011))
        }
      }
      const Z=d/2+.016
      box(p,brass,a,h*.71,Z,.067,.073,.013)
      box(p,binding,a,h*.77,Z+.007,.043,.129,.009)
      box(p,brass,a,h*.74,Z+.013,.034,.057,.012)
      box(p,black,a,h*.735,Z+.02,.008,.013,.002)
      box(p,brass,s*.109,h+.012,-.019,.065,.021,.046,.009)
      box(p,brass,s*.109,h+.027,-.019,.021,.026,.022)
    }
    let path=new T.CatmullRomCurve3([v(-.11,h+.03,-.019),v(-.083,h+.076,-.019),v(0,h+.082,-.019),v(.083,h+.076,-.019),v(.11,h+.03,-.019)])
    add(p,new T.TubeGeometry(path,24,.016,10),dark)
    const paper=paint(256,(g,n)=>{
      g.fillStyle=large?'#914125':'#204855';g.fillRect(0,0,n,n)
      g.strokeStyle=g.fillStyle='#ffe2aa';g.lineWidth=10;g.strokeRect(11,11,234,234)
      g.textAlign='center'
      g.font='bold 36px serif';g.fillText(large?'EXPRESS':'HOTEL',128,67)
      g.font='bold 61px serif';g.fillText(large?'493':'PARIS',128,153)
      g.font='bold 28px serif';g.fillText(large?'VICTORIA':'LUTETIA',128,211)
      wear(g,n)
    })
    add(p,new T.PlaneGeometry(.128,.099),mat(0xffeed1,0,.72,paper),large?.107:-.073,h*.61,d/2+.0015).rotation.z=large?.31:-.21
  }
  luggage(.99,2.38,.9,.57,.31,-.24,'#804325',true)
  luggage(.68,2.93,.69,.42,.26,.15,'#bb6b34',false)
  // Keep each static prop independently cullable.
  for(let group of [clock,...scene.children.slice(-2)]){
    group.updateMatrixWorld(true)
    const inverse=group.matrixWorld.clone().invert(), batches=new Map()
    group.traverse(o=>{
      if(!o.isMesh)return
      let geo=o.geometry.index?o.geometry.toNonIndexed():o.geometry
      geo.applyMatrix4(new T.Matrix4().multiplyMatrices(inverse,o.matrixWorld))
      if(!batches.has(o.material))batches.set(o.material,[])
      batches.get(o.material).push(geo)
    })
    group.clear()
    for(let [m,geos] of batches)add(group,mergeGeometries(geos),m)
  }
}
