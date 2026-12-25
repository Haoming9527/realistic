import * as T from 'three'

// Steel Pullman cars, with a painted skin over individually recessed compartments.
export function build(scene) {
  let seed=922
  const rand=()=> (seed=seed*16807%2147483647)/2147483647
  const batches=new Map(), box=new T.BoxGeometry(), plane=new T.PlaneGeometry(), rod=new T.CylinderGeometry(1,1,1,12), bulb=new T.CylinderGeometry(.085,.145,.16,16)
  const tmp=new T.Object3D()
  function add(g,m,x,y,z,w,h,l,ry=0,rz=0,rx=0) {
    if(!batches.has(m)) batches.set(m,new Map())
    let group=batches.get(m)
    if(!group.has(g))group.set(g,[])
    tmp.position.set(x,y,z);tmp.scale.set(w,h,l);tmp.rotation.set(rx,ry,rz,'YXZ');tmp.updateMatrix()
    group.get(g).push(tmp.matrix.clone())
  }
  const B=(...a)=>add(box,...a), M=(color,metalness=.15,roughness=.45,extra={})=>new T.MeshStandardMaterial({color,roughness,metalness,...extra})
  const black=M(0x151514,.48),red=M(0x561516,.24,.29), rubber=M(0x141311,.04,.91),gold=M(0xd49a4a,.78,.27), cream=M(0xcdb285), roof=M(0x393633,.42,.69)
  const glass=M(0x6f867f,.36,.125,{transparent:true,opacity:.33,depthWrite:false,envMapIntensity:1.4})
  const seats=M(0x472020,0,.84,{emissive:0x230b06}),wood=M(0x462316,.1,.58,{emissive:0x2c1004})
  const shade=M(0xffbb64,.02,.64,{emissive:0xffa53e,emissiveIntensity:2.25}),silk=M(0xcf9859,0,.73,{emissive:0x6e3210})
  function texture(w,h,draw){
    const c=document.createElement('canvas');c.width=w;c.height=h
    draw(c.getContext('2d'))
    const tex=new T.CanvasTexture(c);tex.anisotropy=8;tex.colorSpace=T.SRGBColorSpace
    return tex
  }
  const side=texture(4096,576,c=>{
    c.scale(4096/19.5,576/2.72);c.translate(9.75,0)
    function rect(color,x,y,w,h) { c.fillStyle=color;c.fillRect(x,y,w,h) }
    function line(color,x,y,w,h,t=.005){c.strokeStyle=color;c.lineWidth=t;c.strokeRect(x,y,w,h)}
    const grad=c.createLinearGradient(0,0,0,2.72)
    for(const [p,v] of [[0,'#280c0c'],[.13,'#721f21'],[.68,'#651b1c'],[.94,'#491113'],[1,'#2f1714']])grad.addColorStop(p,v)
    rect(grad,-10,0,20,3)
    rect('#d5b989',-10,.43,20,1.52)
    const gilt='#ebb766'
    for(const y of [.044,.388,1.99,2.615,2.65])rect(gilt,-10,y,20,.01)
    function label(s,x,y,h){
      c.font='bold '+(h*1000)+'px Georgia,serif'
      c.textAlign='center';c.save();c.translate(x,y);c.scale(.001,.001)
      c.fillStyle='#230c09';c.fillText(s,4,5);c.fillStyle=gilt;c.fillText(s,0,0);c.restore()
    }
    label('P  U  L  L  M  A  N',0,.32,.25)
    for(let i=-5;i<=5;i++){
      const x=i*1.64
      rect('#2e0e1044',x-.007,0,.014,2.72)
      rect('#ffffff23',x+.007,0,.005,2.72)
      for(let j=0;j<39;j++){
        rect('#16090069',x-.004,.02+j*.07,.012,.018)
        rect('#ffe1ad79',x-.004,.02+j*.07,.008,.006)
      }
    }
    for(let i=-5;i<5;i++){
      let x=(i+.5)*1.64
      line(gilt,x-.76,2.04,1.52,.52)
      line('#a86a39',x-.745,2.055,1.49,.49)
      if(i===-5||i===4)label('Nº  418',x,2.36,.17)
      if(i===-1||i===0)label('✥',x,2.405,.31)
      line('#69441e',x-.67,.551,1.34,1.31,.024)
      c.clearRect(x-.65,.56,1.3,1.28)
    }
    for(const s of [-1,1]){
      let x=s*8.93
      line('#271310',x-.53,.024,1.06,2.68,.027)
      label('1',x,2.42,.34)
      c.clearRect(x-.32,.56,.64,1.28)
    }
    for(let i=0;i<6800;i++)rect('rgba(51,23,4,'+(rand()*.085)+')',rand()*19.5-9.75,rand()*2.8,.002+rand()*.009,rand()**4*.66)
    for(let i=0;i<16000;i++)rect(rand()<.6?'#27140426':'#ffe1bb20',rand()*19.5-9.75,rand()*2.8,rand()*.012,rand()*.012)
  })
  const paint=M(0xffffff,.24,.34,{map:side,alphaTest:.5,side:T.DoubleSide})
  const glow=new T.MeshBasicMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending,map:texture(128,128,c=>{
    const grad=c.createRadialGradient(64,64,0,64,64,64)
    grad.addColorStop(0,'#ff9a48a0');grad.addColorStop(.3,'#f88a2f38');grad.addColorStop(1,'#fb7f2a00')
    c.fillStyle=grad;c.fillRect(0,0,128,128)
  })})
  const lining=texture(256,256,c=>{
    c.fillStyle='#391809';c.fillRect(0,0,256,256)
    const gradient=c.createRadialGradient(128,137,8,128,137,153)
    gradient.addColorStop(0,'#ffae48');gradient.addColorStop(.37,'#9d4e1f');gradient.addColorStop(1,'#361406')
    c.fillStyle=gradient;c.fillRect(0,0,256,256)
    for(let j=0;j<4;j++){
      c.lineWidth=3;c.strokeStyle='#291209af';c.strokeRect(5+j*64,15,53,218)
      c.lineWidth=1;c.strokeStyle='#ffdb8d77';c.strokeRect(8+j*64,18,47,212)
    }
    for(let j=0;j<1200;j++){
      c.fillStyle=rand()<.5?'#632f1118':'#ffdd8a0e'
      c.fillRect(rand()*256,rand()*256,1,rand()*156)
    }
  })
  const panel=M(0x916954,.08,.66,{map:lining,emissive:0xffc47a,emissiveMap:lining,emissiveIntensity:.57})
  const pleat=new T.CylinderGeometry(1,1,1,7,1,true)
  const curve=new T.Shape()
  curve.moveTo(-1.6,0);curve.quadraticCurveTo(-1.57,.5,0,.5);curve.quadraticCurveTo(1.57,.5,1.6,0);curve.lineTo(-1.6,0)
  const crown=new T.ExtrudeGeometry(curve,{depth:19.62,bevelEnabled:false})
  function car(cx,z0){
    add(crown,roof,cx,2.76,z0-9.81,1,1,1)
    B(black,cx,-.075,z0,3,.27,19.5)
    B(wood,cx,1.37,z0,.2,2.74,19.5)
    B(wood,cx,.47,z0,2.95,.92,19.5)
    B(wood,cx,2.48,z0,2.95,.56,19.5)
    for(let i=-4;i<=4;i++){
      let z=z0+i*2.12
      add(rod,black,cx,3.32,z,.112,.19,.112)
      add(rod,roof,cx,3.43,z,.17,.05,.17)
    }
    for(let s of [-1,1]){
      const x=cx+s*1.55, yaw=s*Math.PI/2
      add(plane,paint,x,1.4,z0,19.5,2.72,1,yaw)
      B(red,cx,1.4,z0+s*9.73,3.09,2.72,.05)
      B(rubber,cx,1.25,z0+s*9.87,1.5,2.72,.26)
      for(let j=0;j<4;j++)B(black,cx,1.28,z0+s*(9.76+j*.065),1.61,2.79,.03)
      B(black,x,2.765,z0,.106,.105,19.62)
      B(black,x,.027,z0,.065,.094,19.5)
      B(red,x,.82,z0,.058,.061,19.49)
      for(let h of [.127,.853,2.338,2.699]) B(gold,x,h,z0,.017,.012,19.49)
      for(let i=-6;i<=5;i++){
        const door=i===-6||i===5,z=z0+(door?Math.sign(i)*8.93:(i+.5)*1.64),w=door?.64:1.3
        add(plane,glass,x-s*.044,1.56,z,w,1.29,1,yaw)
        B(black,x-s*.027,1.56,z-w/2,.105,1.31,.057)
        B(black,x-s*.027,1.56,z+w/2,.105,1.31,.057)
        for(let h of [.925,1.943,2.19]){
          B(black,x-s*.024,h,z,.1,.054,w)
          B(gold,x+s*.027,h+.011,z,.009,.009,w)
        }
        B(black,x-s*.023,2.075,z,.089,.23,.034)
        if(door){
          B(black,x,-.12,z,.235,.074,1.19)
          for(let d of [-1,1]){
            const p=z+.576*d
            add(rod,gold,x+s*.082,1.058,p,.017,.918,.017)
            for(let h of [.614,1.503]) B(gold,x+s*.041,h,p,.09,.042,.044)
            B(wood,cx+s*.735,1.53,z+d*.629,1.48,2.15,.053)
          }
          B(gold,x+s*.036,1.04,z+.426,.07,.178,.07)
          B(gold,x+s*.074,1.076,z+.38,.028,.028,.17)
        }else{
          if(s*cx>0 || Math.abs(z)>52) continue
          add(plane,panel,cx+s*.105,1.56,z,1.64,1.52,1,yaw)
          if(rand()<.29){
            const h=.12+rand()*.49
            B(silk,x-s*.086,2.2-h*.5,z,w,h,.025,Math.PI/2)
            B(wood,x-s*.086,2.2-h,z,.026,.025,w)
          }
          B(seats,cx+s*.737,1.125,z-.802,1.264,.556,.157)
          B(cream,cx+s*.737,1.382,z-.802,.835,.078,.169)
          B(wood,cx+s*.927,.966,z,.844,.054,.693)
          if(rand()>.18){
            add(rod,gold,x-s*.34,1.155,z,.018,.329,.018)
            add(rod,gold,x-s*.34,1.008,z,.102,.034,.102)
            add(bulb,shade,x-s*.34,1.382,z,1,1,1)
            add(plane,glow,x-s*.18,1.382,z,1,1,1,yaw)
          }
          for(let d of [-1,1]){
            const width=.093+rand()**3*.31
            for(let j=0;j<5;j++){
              const u=(j+.5)/5
              add(pleat,silk,x-s*(.132+.025*(j%2)),1.563,z+d*(.648-width*u),.041,1.283,width*.14,0,0,-d*u*.061)
            }
          }
        }
      }
      for(let j of [-1,1]){
        const p=z0+j*6.85
        B(black,cx+s*1.066,-.384,p,.342,.268,3.44)
        for(let d of [-1,1])add(rod,black,cx+s*.724,-.425,p+d*1.104,.425,.17,.425,0,Math.PI/2)
      }
    }
  }
  for(let i=0;i<6;i++) car(4.1,31.3-i*20)
  for(let i=0;i<3;i++) car(-4.1,-32-i*20)
  for(const [mat,groups] of batches)for(const [geom,list] of groups){
    const mesh=new T.InstancedMesh(geom,mat,list.length)
    list.forEach((a,i)=>mesh.setMatrixAt(i,a))
    mesh.castShadow=!mat.transparent && (geom===box||geom===crown||geom===plane)
    mesh.receiveShadow=!mat.transparent
    scene.add(mesh)
  }
}
