// The engine corrects itself every second or so. How far does she leap, as seen from the phone?
() => {
  const R=Math.PI/180; let seed=5; const rnd=()=>{ seed=(seed*16807)%2147483647; return seed/2147483647-.5; };
  const cam=__t.rig(); __t.setGoal(300); let ox=0,oz=0,oy=0,oyaw=0,w=0,last=null,worst=0,near=99,far=0;
  for (let i=0;i<30*60;i++){ const t=i/60; if (t>3) w+=1.3/60;
    if (t>6&&i%50===0){ ox+=rnd()*1.6; oz+=rnd()*1.6; oy+=rnd()*.5; oyaw+=rnd()*36; }
    const a=oyaw*R; cam.position.set(ox+Math.sin(a)*w,1.45+oy,oz-Math.cos(a)*w); cam.rotation.set(-15*R,-a,0,'YXZ');
    if (i%50===0&&t>6){ /* the walk itself is unbroken for you: only the engine's numbers moved */ }
    __t.sense(0,w); __t.tick(1/60);
    const p=__t.D.root.getWorldPosition(new cam.position.constructor()); cam.updateMatrixWorld(); const q=p.applyMatrix4(cam.matrixWorld.clone().invert());
    if (last&&t>5) worst=Math.max(worst,q.distanceTo(last)); last=q.clone(); if (t>8){ const d=Math.hypot(q.x,q.y,q.z); near=Math.min(near,d); far=Math.max(far,d); } }
  return { worst_leap_cm:Math.round(worst*100), nearest:+near.toFixed(1), farthest:+far.toFixed(1), corrections:__t.jumps?.() };
}
