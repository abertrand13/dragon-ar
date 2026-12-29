// Walking a straight sidewalk with good tracking, but a wandering compass, jumpy GPS and a phone that isn't aimed straight
() => {
  const R=Math.PI/180, out={};
  const run=(name,{aim=()=>0,wrong=()=>0,gps=0,street=true,turnAt=0})=>{
    let sd=3; const rnd=()=>{ sd=(sd*16807)%2147483647; return sd/2147483647-.5; };
    const cam=__t.rig(); if (street) __t.street(400); else __t.setGoal(400); let w=0,g=0,worst=0,sum=0,n=0,ph=0;
    for (let i=0;i<50*60;i++){ const t=i/60; if (t>3){ w+=1.3/60; ph+=.2; } if (i%60===0) g=rnd()*gps;
      cam.position.set(.03*Math.sin(ph/2),1.45+.02*Math.sin(ph),-w); cam.rotation.set(-16*R,-aim(t)*R,0,'YXZ'); __t.sense(aim(t)+wrong(t),w+g); __t.tick(1/60);
      if (t>9){ const p=__t.D.root.position, a=Math.atan2(p.x-cam.position.x,-(p.z-cam.position.z))/R; worst=Math.max(worst,Math.abs(a)); sum+=a; n++; } }
    out[name]={worst_deg_off_line:+worst.toFixed(1),average:+(sum/n).toFixed(1)};
  };
  run('easy',{}); run('phone aimed 20 to the side',{aim:()=>20}); run('phone swinging',{aim:t=>25*Math.sin(t*.7)});
  run('compass wanders 25',{wrong:t=>25*Math.sin(t*.25)}); run('all of it',{aim:t=>15*Math.sin(t*.7),wrong:t=>10+15*Math.sin(t*.25),gps:16}); run('all of it, no street',{street:false,aim:t=>15*Math.sin(t*.7),wrong:t=>10+15*Math.sin(t*.25),gps:16});
  return out;
}
