// Arriving: excited close by, runs to the door, waits, and dances only once you've stopped in front of her
() => {
  const R=Math.PI/180, out={};
  // stopAt: meters walked when you stop. end: where the door really is along the street
  const run=(name,{end=60,stopAt=60,err=0,pause=null,path=null,pin=false,secs=80,walkOn=false})=>{
    const cam=__t.rig(); __t.path(path||[[0,0],[30,0],[end,0]],pin); __t.noFly(); window.__log=[];
    let n=0,ph=0,slow=0,excited=null,ran=null,danced=null,stoppedAt=null,moved=0,at=null,vis=0,vt=0,facing=null,near=null;
    for (let i=0;i<secs*60;i++){ const t=i/60; let go=t>3&&(n<stopAt||walkOn&&danced!=null);
      if (pause&&n>=pause[0]&&slow<pause[1]){ slow+=1/60; go=false; }
      if (go){ n+=1.3/60; ph+=.2; } else if (n>=stopAt&&stoppedAt==null) stoppedAt=t;
      cam.position.set(.02*Math.sin(ph/2),1.45+.02*Math.sin(ph),-n); cam.rotation.set(-14*R,0,0,'YXZ'); __t.senseAt(4*Math.sin(t),n+err,0); if (i%60===0) __t.checkArrival();
      __t.onAccel({accelerationIncludingGravity:{x:0,y:9.8+(go?2.6*Math.sin(ph):0),z:0}}); __t.tick(1/60);
      const p=__t.D.root.position, s=__t.state();
      if (__t.doorAt()&&excited==null) excited=+(end-n).toFixed(0);
      if (s==='toDoor'&&ran==null) ran=+(end-n).toFixed(0);
      if (s==='atDoor'&&near==null&&__t.D.ground<.3){ near=1; }
      if (__t.D.dance>0&&danced==null){ danced=t; at={x:p.x,z:p.z}; near=+Math.hypot(p.x,p.z+n).toFixed(1); facing=Math.round(Math.abs(((__t.D.root.rotation.y/R-Math.atan2(-p.x,-n-p.z)/R)%360+540)%360-180)); }
      if (danced!=null&&__t.D.dance>0){ moved=Math.max(moved,Math.hypot(p.x-at.x,p.z-at.z)); if (i%10===0&&!walkOn){ vt++; if (__t.inFrame()) vis++; } }
      if (danced!=null&&t>danced+12) break; }
    out[name]={excited_m:excited,ran_m:ran,stopped_s:stoppedAt,danced_after_stop_s:danced!=null&&stoppedAt!=null?+(danced-stoppedAt).toFixed(1):null,danced:danced!=null,dance_dist_m:near,facing_off_deg:facing,moved_while_dancing_m:+moved.toFixed(2),in_frame:vt?Math.round(100*vis/vt):null,walked:+n.toFixed(0),end:s=__t.state(),states:__log.map(l=>l[1]).join(' ')}; window.__log=null;
  }; let s;
  run('stop right at the door',{});
  run('GPS 8 m ahead of you',{err:8});
  run('GPS 8 m behind you',{err:-8});
  run('walk 8 m past it',{stopAt:68});
  run('stop 7 m short',{stopAt:53});
  run('walk away mid-dance',{walkOn:true});
  run('wait for a light 20 m before',{pause:[40,20]});
  run('pin deep inside a big building',{path:[[0,0],[30,0],[60,0],[60,45]],pin:true});
  run('walk straight past the door',{stopAt:200,secs:100});
  run('the door is one street over',{path:[[0,0],[40,0],[40,60],[20,60],[20,18]],stopAt:20,secs:40});
  return out;
}
