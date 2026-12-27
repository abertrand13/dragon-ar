// Boredom, glances and the wrong-way routine, on a fake walk with perfect tracking
() => {
  const R=Math.PI/180, out={};
  const run=(name,secs,{target=false,walk=0,yaw=0})=>{
    const cam=__t.rig(); if (target) __t.setGoal(target); window.__log=[]; let x=0,z=0,n=0,ok=0,tall=0,see=0,fwd=0,lead=0,eyes=1;
    const V=cam.position.constructor;
    for (let i=0;i<secs*60;i++){
      if (i>180&&walk){ x+=Math.sin(yaw*R)*walk/60; z-=Math.cos(yaw*R)*walk/60; }
      cam.position.set(x,1.45,z); cam.rotation.set(-30*R,-yaw*R,0,'YXZ'); __t.sense(yaw,-z); __t.tick(1/60);
      const st=__t.state(), t=__t.time()-(__log.at(-1)?.[0]??0);
      if (st==='wave'&&t>.8&&t<1.6){ n++; tall=Math.max(tall,__t.D.head.getWorldPosition(new V()).y); const h=__t.D.head.getWorldDirection(new V()), p=__t.D.root.position; if ((h.x*(x-p.x)+h.z*(z-p.z))/Math.hypot(x-p.x,z-p.z)>.8) see++; if (__t.inFrame()) ok++; }
      if (st==='checkIn'){ lead++; if (-Math.cos(__t.D.root.rotation.y+yaw*R)>.8) fwd++; }
      if (st==='sleep'&&t>2) eyes=__t.D.eyesOpen();
    }
    out[name]={ log:__log, count:s=>0, waves:__log.filter(l=>l[1]==='wave').length, checkIns:__log.filter(l=>l[1]==='checkIn').length, tall:+tall.toFixed(2), eyesOnYou:n?Math.round(100*see/n):0, onScreen:n?Math.round(100*ok/n):0, forward:lead?Math.round(100*fwd/lead):0, eyes };
    delete out[name].count; window.__log=null;
  };
  run('idle',30,{});
  run('right way',40,{target:200,walk:1.3});
  run('wrong way',45,{target:100,walk:1.3,yaw:180});
  run('sideways',40,{target:100,walk:1.3,yaw:80});
  return out;
}
