// Leading a steady walk while the phone is held in different ways: is she in the picture, on the path, and calm?
() => {
  const R=Math.PI/180, out={};
  const run=(name,{tilt=()=>15,side=()=>0})=>{
    const cam=__t.rig(); __t.setGoal(300); let w=0,n=0,inn=0,near=99,far=0,off=0,sx=0,sy=0,jerk=0,lx=null,lz=null; const V=cam.position.constructor;
    for (let i=0;i<34*60;i++){ const t=i/60; if (t>3) w+=1.3/60;
      cam.position.set(0,1.45+.02*Math.sin(t*12),-w); cam.rotation.set(-(tilt(t)+1.5*Math.sin(t*12))*R,-side(t)*R,0,'YXZ'); __t.sense(side(t),w); __t.tick(1/60);
      const p=__t.D.root.position, rx=p.x, rz=p.z+w; if (t>12){ if (lx!=null) jerk=Math.max(jerk,Math.hypot(rx-lx,rz-lz)*60); if (i%6===0){ n++; if (__t.inFrame()) inn++; const q=new V(p.x,.27,p.z).project(cam); sx+=Math.abs(q.x); sy+=q.y; } near=Math.min(near,-rz); far=Math.max(far,-rz); off=Math.max(off,Math.abs(Math.atan2(rx,-rz)/R)); } lx=rx; lz=rz; }
    out[name]={in_frame:Math.round(100*inn/n),distance:near.toFixed(1)+'-'+far.toFixed(1),off_path_deg:Math.round(off),height_on_screen:+(sy/n).toFixed(2),relative_speed:+jerk.toFixed(1)};
  };
  run('raised',{tilt:()=>2}); run('level',{tilt:()=>12}); run('normal',{tilt:()=>20}); run('drooping',{tilt:()=>35}); run('really drooping',{tilt:()=>48});
  run('slowly drooping',{tilt:t=>10+Math.max(0,Math.min(30,(t-10)*2))});
  run('aimed 15 left',{side:()=>-15}); run('quick glances',{side:t=>t%6<.7?40:0}); run('shaky hand',{tilt:t=>18+8*Math.sin(t*5),side:t=>9*Math.sin(t*4)});
  return out;
}
