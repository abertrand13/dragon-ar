// Does she know you're walking when tracking is poor?
() => {
  const out={};
  const run=(name,{seen=1,clump=1,steps=true,target=0,stop=99})=>{
    const cam=__t.rig(); if (target) __t.setGoal(target); let w=0,z=0,n=0,lead=0,near=99,end='',phase=0;
    for (let i=0;i<30*60;i++){ const t=i/60, go=t>4&&t<stop; if (go){ w+=1.3/60; phase+=1/60*1.9*2*Math.PI; }
      if (i%clump===0) z=-w*seen;
      cam.position.set(0,1.45,z); cam.rotation.set(-.26,0,0,'YXZ'); __t.sense(0,w);
      if (steps) __t.onAccel({accelerationIncludingGravity:{x:0,y:9.8+(go?2.6*Math.sin(phase):.08*Math.sin(t*9)),z:0}});
      __t.tick(1/60); const s=__t.state();
      if (t>7&&t<Math.min(29,stop-1)){ n++; if (['lead','checkIn','glide'].includes(s)) lead++; near=Math.min(near,Math.hypot(__t.D.root.position.x,__t.D.root.position.z-z)); } end=s; }
    out[name]={leading_pct:Math.round(100*lead/n),closest:+near.toFixed(1),end};
  };
  run('good tracking, no step sensor',{target:200,steps:false});
  run('tracking sees a quarter of your movement',{target:200,seen:.25});
  run('tracking sees a quarter, no target',{seen:.25});
  run('tracking frozen',{target:200,seen:0});
  run('tracking updates 5 times a second',{target:200,clump:12,steps:false});
  run('you stop',{target:200,stop:15});
  return out;
}
