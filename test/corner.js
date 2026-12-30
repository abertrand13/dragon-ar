// 40 m up a street, then a turn. GPS is wrong about where you are by up to 12 m, and the compass is out by 15 degrees.
() => {
  const R=Math.PI/180, out={};
  const run=(name,{err=0,turn=90,wait=0,miss=false,wrong=15})=>{
    const cam=__t.rig(), T=turn*R, side=Math.sign(turn); __t.path([[0,0],[20,0],[40,0],[40+30*Math.cos(T),30*Math.sin(T)],[40+80*Math.cos(T),80*Math.sin(T)]]); __t.noFly(); window.__log=[];
    let n=0,e=0,w=0,yaw=0,ph=0,cut=0,atCorner=null,turnedAt=null,hold=wait,seen=0,tot=0,lead=null,secs=null,wt=0,wv=0;
    for (let i=0;i<75*60;i++){ const t=i/60; let go=t>3;
      if (go&&w>=40&&!miss&&hold>0){ hold-=1/60; go=false; }
      if (go){ w+=1.3/60; ph+=.2; if (w<40||miss) n+=1.3/60; else { if (turnedAt==null) turnedAt=t; yaw+=Math.max(-90/60,Math.min(90/60,turn-yaw)); n+=Math.cos(yaw*R)*1.3/60; e+=Math.sin(yaw*R)*1.3/60; } }
      cam.position.set(e+.02*Math.sin(ph/2),1.45+.02*Math.sin(ph),-n); cam.rotation.set(-14*R,-yaw*R,0,'YXZ');
      const g=turnedAt==null?[n+err,0]:[n+err*Math.max(0,1-(t-turnedAt)/20),e]; __t.senseAt(yaw+wrong+4*Math.sin(t),...g); 
      __t.onAccel({accelerationIncludingGravity:{x:0,y:9.8+(go?2.6*Math.sin(ph):0),z:0}}); __t.tick(1/60);
      if (w>=40&&hold>0&&wait&&hold<wait-4){ wt++; if (i%5===0&&__t.inFrame()) wv+=5; }
      const p=__t.D.root.position, up=-p.z-n, s=__t.state();
      if (turnedAt==null&&t>8&&w<40) cut=Math.max(cut,Math.abs(p.x));                         // did she leave the old street before you got to the corner?
      if (w>=39.5&&atCorner==null){ const f=180-__t.D.root.rotation.y/R; atCorner={state:s,ahead:+(-p.z-n).toFixed(1),facing_new:Math.round(Math.abs(((f-turn)%360+540)%360-180))}; }
      if (turnedAt!=null&&t>turnedAt+1){ const a=(p.x-e)*Math.sin(T)+(-p.z-n)*Math.cos(T), b=Math.abs((p.x-e)*Math.cos(T)-(-p.z-n)*Math.sin(T)); if (secs==null&&a>3.8&&b<1.6) secs=+(t-turnedAt).toFixed(1); if (t>turnedAt+8){ tot++; if (a>3.8&&a<7.5&&b<1.6) seen++; } }
      if (miss&&n>75) break; }
    out[name]={cut_corner_m:+cut.toFixed(1),at_corner:atCorner,visible_while_waiting_pct:wt?Math.round(100*wv/wt):null,back_in_front_s:secs,leads_new_street_pct:tot?Math.round(100*seen/tot):null,states:__log.map(l=>l[1]).join(' ')}; window.__log=null;
  };
  run('right turn',{}); run('left turn',{turn:-90}); run('GPS 12 m ahead of you',{err:12}); run('GPS 12 m behind you',{err:-12});
  run('waiting for the light',{wait:12}); run('gentle 55 degree turn',{turn:55}); run('you miss the turn',{miss:true});
  return out;
}
