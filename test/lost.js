// Tries to lose her the way a real phone might. She must always find her way back to you.
() => {
  const R=Math.PI/180, out={};
  const run=(name,{walk=0,glitch=null,scale=1,start=null,target=0,street=0,jump=0,rise=0})=>{
    const cam=__t.rig(); if(street) __t.street(street); else if(target) __t.setGoal(target); let small=0,big=0,close=99,z=0, seen=0,n=0,err='',maxd=0;
    for(let i=0;i<30*60;i++){ const t=i/60; if(walk&&t>3) z-=walk*scale/60;
      cam.position.set(jump&&i>=600?jump:0,1.45+rise*Math.max(0,t-3),z); cam.rotation.set(-15*R,0,0,'YXZ');
      cam.updateProjectionMatrix();
      if(glitch&&i>=600&&i<603) glitch(cam);
      __t.sense(0,-z/scale); try{ __t.tick(1/60);}catch(e){ err=err||String(e).slice(0,120); }
      const p=__t.D.root.position, d=Math.hypot(p.x-cam.position.x,p.z-cam.position.z); if(t>15){ n++; close=Math.min(close,d); const look=1/Math.hypot(d,cam.position.y-__t.D.root.getWorldPosition(new p.constructor()).y); small=small?Math.min(small,look):look; big=Math.max(big,look); if(__t.D.root.visible&&d<8&&isFinite(d)) seen++; if(isFinite(d)) maxd=Math.max(maxd,d); } }
    const p=__t.D.root.position; out[name]={near_pct:Math.round(100*seen/n),farthest:+maxd.toFixed(1),closest:+close.toFixed(1),size_change_pct:Math.round(100*(big/small-1)),at:[p.x,p.y,p.z].map(v=>+v.toFixed(1)),state:__t.state(),err};
  };
  run('normal walk',{walk:1.3,target:200});
  run('street walk',{walk:1.3,street:200});
  run('one bad position from tracking',{walk:1.3,target:200,glitch:c=>c.position.set(NaN,NaN,NaN)});
  run('one bad rotation from tracking',{walk:1.3,target:200,glitch:c=>c.quaternion.set(NaN,NaN,NaN,NaN)});
  run('one bad lens reading',{walk:1.3,target:200,glitch:c=>{c.projectionMatrix.elements[0]=NaN;}});
  run('AR scale 2x too big',{walk:1.3,target:200,scale:2});
  run('AR scale 4x too big',{walk:1.3,target:200,scale:4});
  run('AR scale 4x, no target',{walk:1.3,scale:4});
  run('you walk fast',{walk:2.2,target:300});
  run('you jog',{walk:3.5,target:300});
  run('height drifts up 3 m while walking',{walk:1.3,target:200,rise:.11});
  run('height drifts down 1 m while walking',{walk:1.3,target:200,rise:-.037});
  run('tracking jumps 40 m',{jump:40});
  return out;
}
