// Like a snake: her head makes the path and every bit of body follows it, so the curve stays put on the ground.
() => {
  const R=Math.PI/180, cam=__t.rig(); __t.calm(true); let z=0; const V=cam.position.constructor, q=new V(), log=[];
  for (let i=0;i<16*60;i++){
    const t=i/60; if (t>2) z-=1.3/60;
    cam.position.set(0,1.45,z); cam.rotation.set(-30*R,0,0,'YXZ'); __t.sense(0,-z); __t.tick(1/60);
    if (t>8){ __t.D.root.updateMatrixWorld(true); const L=__t.D.shape().line, at=s=>{ q.fromArray(L[Math.round(s*(L.length-1))]); __t.D.body.localToWorld(q); return [q.x,q.z]; };
      const h=__t.D.head.getWorldDirection(new V()); log.push([at(0),at(.4),at(.7),Math.atan2(h.x,-h.z)/R]); }
  }
  // Where the front of her body passed each point on the ground, compared with where the back passed it later
  const path=(k,zz)=>{ for(let i=1;i<log.length;i++){ const a=log[i-1][k],b=log[i][k]; if((a[1]-zz)*(b[1]-zz)<=0&&a[1]!==b[1]) return a[0]+(b[0]-a[0])*(zz-a[1])/(b[1]-a[1]); } return null; };
  let n=0, err=0, amp=0; for (const f of log){ const x=path(1,f[2][1]); if(x!=null){ n++; err+=(x-f[2][0])**2; amp+=f[2][0]**2; } }
  __t.calm(false);
  const span=a=>Math.max(...a)-Math.min(...a);
  return { off_path_pct:Math.round(100*Math.sqrt(err/amp)), head_sway_cm:+(100*span(log.map(f=>f[0][0]))).toFixed(1), head_turn_deg:Math.round(span(log.map(f=>f[3]))), body_sway_cm:+(100*span(log.map(f=>f[2][0]))).toFixed(1), samples:n };
}
