// The arrival dances: each one plays, stays on screen, stays off the ground line, and ends the right way
() => {
  const out={ kinds:{} }, feet=()=>__t.D.shape().feet;
  const begin=()=>{ const cam=__t.rig(); cam.position.set(0,1.45,0); cam.rotation.set(-22*Math.PI/180,0,0,'YXZ'); window.__log=[]; return cam; };
  const go=n=>{ for (let i=0;i<n*60;i++) { __t.sense(0,0); __t.tick(1/60); } };
  for (const k of ['boogie','ribbon','worm','corkscrew']){
    begin(); go(4); __t.party(k); const r={ in:0, n:0, low:9, armUp:-9, armGap:0, up:0, side:[9,-9], hump:0, secs:0 };
    while (__t.D.dance>0&&r.secs<20){ r.secs+=1/60; __t.sense(0,0); __t.tick(1/60); const sh=__t.D.shape(), y=sh.line.map(p=>p[1]), x=sh.line.map(p=>p[0]);
      if (Math.round(r.secs*60)%12===0){ r.n++; if (__t.inFrame()) r.in++; }
      if (r.secs>1.2){ r.low=Math.min(r.low,...y); if (r.secs<__t.D.danceLen-2){ r.up=Math.max(r.up,Math.min(...y)); r.hump=Math.max(r.hump,Math.max(...y.slice(15,57))); r.side=[Math.min(r.side[0],x[0]),Math.max(r.side[1],x[0])]; }
        const a=sh.feet.filter(f=>f.front).map(f=>f.at[1]); if (__t.D.pose==='stand'){ r.armUp=Math.max(r.armUp,...a.map(v=>v-y[14])); r.armGap=Math.max(r.armGap,Math.abs(a[0]-a[1])); } } }
    r.last=__t.D.pose; go(4); r.after=__t.state(); r.bad=[...__t.D.shape().line.flat()].some(v=>!isFinite(v)); r.side=r.side[1]-r.side[0]; out.kinds[k]=r;
  }
  // Each arrival starts a different one each time
  out.order=[]; for (let i=0;i<4;i++){ begin(); go(3); __t.setGoal(5); __t.arrive(); go(.1); out.order.push(__t.D.kind+(__t.D.dance>0?'':' (not dancing)')); if (i===3){ go(20); out.end=__t.state(); } }
  window.__log=null; return out;
}
