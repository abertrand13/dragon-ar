// Fake AR session: perfect ground tracking, a shaky hand and a noisy compass. Runs in the page (needs ?test).
// Any movement of the dragon here is our own placement code, not the tracking engine.
() => {
  let seed=7; const rnd=()=>{ seed=(seed*16807)%2147483647; return seed/2147483647-.5; };
  const R=Math.PI/180, out={};
  const run=(name,secs,{target=false,yaw=()=>0,walk=0,noise=0,far=99,pitch=30,pitchBy=()=>0,wrong=0,street=false})=>{
    const cam=__t.rig(); let n=0,x=0,z=0,last=null; const d={move:0,min:99,max:0,aim:0,seen:0,n:0,fwd:0,w:0,you:0,q:0}; let ax=null,az=null;
    if (street) __t.street(200); else if (target) __t.setGoal(100);
    for (let i=0;i<secs*60;i++){
      const t=i/60, y=yaw(t); n=n*.985+rnd()*noise*.35;               // slow compass wander
      if (walk&&t>3&&z>-far) z-=walk/60;
      cam.position.set(x+Math.sin(t*2.1)*.012,1.45+Math.sin(t*3.3)*.01,z+Math.sin(t*1.7)*.012);
      cam.rotation.set((-pitch+pitchBy(t)+Math.sin(t*1.9)*1.5)*R,-(y+Math.sin(t*2.7)*1.2)*R,0,'YXZ');
      __t.sense(y+n+wrong,-z); __t.tick(1/60);
      const p=__t.D.root.position;
      if (t>5){
        if (i%10===0&&Math.abs(y)<4){ d.n++; d.seen+=__t.inFrame()?1:0; }
        if (ax==null){ ax=p.x; az=p.z; }
        const q0=Math.hypot(p.x-cam.position.x,p.z-cam.position.z), fx=Math.sin(__t.D.root.rotation.y), fz=Math.cos(__t.D.root.rotation.y);          // which way she faces
        if (walk&&z>-far){ if(t>6){ d.w++; if(-fz>.8) d.fwd++; } }
        else if (t>15){ const X=cam.position.x-p.x, Z=cam.position.z-p.z, L=Math.hypot(X,Z); d.q++; if((fx*X+fz*Z)/L>.8) d.you++; }
        if (walk&&z>-far) d.leadAt=q0; else d.sitAt=q0;
        d.end=Math.abs((Math.atan2(p.x-cam.position.x,-(p.z-cam.position.z))/R-y+540)%360-180);
        d.move=Math.max(d.move,Math.hypot(p.x-ax,p.z-az));
        const q=Math.hypot(p.x-cam.position.x,p.z-cam.position.z); d.min=Math.min(d.min,q); d.max=Math.max(d.max,q);
        d.aim=Math.max(d.aim,Math.abs(Math.atan2(p.x-cam.position.x,-(p.z-cam.position.z))/R));
      }
    }
    out[name]={moved_m:+d.move.toFixed(2),nearest_m:+d.min.toFixed(2),farthest_m:+d.max.toFixed(2),worst_angle:Math.round(d.aim),faces_forward:d.w?Math.round(100*d.fwd/d.w)+'%':'-',faces_you:d.q?Math.round(100*d.you/d.q)+'%':'-',leads_at_m:d.leadAt&&+d.leadAt.toFixed(1),sits_at_m:d.sitAt&&+d.sitAt.toFixed(1),off_center_at_end:Math.round(d.end),fully_on_screen:d.n?Math.round(100*d.seen/d.n)+'%':'-'};
  };
  run('stand still, no target',25,{});
  run('look around, no target',25,{yaw:t=>40*Math.sin(t*.8)});
  run('step up to her, no target',25,{walk:1,far:.7});
  run('stand still, target, noisy compass',25,{target:true,noise:45});
  run('look around, target, noisy compass',25,{target:true,noise:45,yaw:t=>40*Math.sin(t*.8)});
  run('walk to target, noisy compass',20,{target:true,noise:45,walk:1.3});
  run('walk, no target',20,{walk:1.3});
  run('walk then stop, no target',25,{walk:1.3,far:9,pitch:15});
  run('turn away and stay there, no target',20,{yaw:t=>t<6?0:Math.min(90,(t-6)*60)});
  run('phone waved about, no target',20,{yaw:t=>t<5?0:70*Math.sin(t*1.7),pitchBy:t=>t<5?0:28*Math.sin(t*1.1)});
  run('phone waved about, target',20,{target:true,yaw:t=>t<5?0:70*Math.sin(t*1.7),pitchBy:t=>t<5?0:28*Math.sin(t*1.1)});
  run('compass 25 deg wrong, on a known street',25,{street:true,wrong:25,walk:1.3});
  run('phone held high, no target',20,{pitch:12});
  run('phone held high, walking',20,{pitch:15,target:true,walk:1.3});
  run('phone held low, no target',20,{pitch:45});
  out['closest she comes (m)']=+__t.closest().toFixed(2);
  return out;
}
