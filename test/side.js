// A compass that's badly wrong must not pull her round to your side
() => { const R=Math.PI/180,out={};
 for (const [name,wrong,street] of [['compass 60 off',60,1],['compass 90 off no route',90,0],['compass -45',-45,1]]) {
  const cam=__t.rig(); if(street) __t.street(300); else __t.setGoal(300); __t.noFly(); let n=0,ph=0,worst=0,near=99,w2=0;
  for(let i=0;i<50*60;i++){ const t=i/60, go=t>3&&t<40; if(go){n+=1.3/60;ph+=.2;} cam.position.set(0,1.45+.02*Math.sin(ph),-n); cam.rotation.set(-14*R,0,0,'YXZ'); __t.senseAt(wrong+4*Math.sin(t),n,0);
   __t.onAccel({accelerationIncludingGravity:{x:0,y:9.8+(go?2.6*Math.sin(ph):0),z:0}}); __t.tick(1/60); const p=__t.D.root.position,a=Math.abs(Math.atan2(p.x,-p.z-n)/R); if(t>10&&t<40){worst=Math.max(worst,a);near=Math.min(near,-p.z-n);} if(t>44)w2=Math.max(w2,a); }
  out[name]={worst_deg:Math.round(worst),closest_ahead:+near.toFixed(1),after_stop_deg:Math.round(w2)}; } return out; }
