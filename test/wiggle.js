// Dusk: noisy, stuttering tracking and a wrong compass. Is she calm and in the middle?
() => {
  const R=Math.PI/180, out={};
  const run=(name,{wrong=0,noise=1,seen=1,street=false,clump=1,hover=false})=>{
    let sd=11; const rnd=()=>{ sd=(sd*16807)%2147483647; return sd/2147483647-.5; };
    const cam=__t.rig(hover?'hover':'slam'); if (street) __t.street(300); else if (street===false) __t.setGoal(300); let w=0,nx=0,nz=0,cx=0,cz=0,n=0,inn=0,side=0,last=null,lf=null,lat=0,turn=0,ph=0,gait=0; const V=cam.position.constructor;
    for (let i=0;i<45*60;i++){ const t=i/60; if (t>3){ w+=1.3/60; ph+=1/60*12; }
      nx=nx*.97+rnd()*.03*noise; nz=nz*.97+rnd()*.03*noise; if (i%clump===0){ cx=nx+.02*Math.sin(ph/2); cz=-w*seen+nz; }
      hover?cam.position.set(0,1.5,0):cam.position.set(cx,1.45+.02*Math.sin(ph),cz); cam.rotation.set(-(18+2*Math.sin(ph))*R,-(3*Math.sin(t*2.3))*R,0,'YXZ');
      __t.onAccel({accelerationIncludingGravity:{x:0,y:9.8+(t>3?2.6*Math.sin(ph):0),z:0}});
      __t.sense(wrong+3*Math.sin(t*2.3)+4*Math.sin(t*1.1),w); if (i%60===0) __t.fix?.(); __t.tick(1/60);
      if (t>30){ const p=__t.D.root.position, a=Math.atan2(p.x-cam.position.x,-(p.z-cam.position.z))/R; gait+=__t.D.ground; const f=180-__t.D.root.rotation.y/R; n++; if (i%10===0&&__t.inFrame()) inn++; side+=a; if (last!=null){ lat+=Math.abs(a-last); turn+=Math.abs((f-lf+540)%360-180); } last=a; lf=f; } }
    out[name]={in_frame:Math.round(1000*inn/n)+'%',off_center_deg:+(side/n).toFixed(1),sway_deg_per_s:+(lat/n*60).toFixed(1),her_feet_m_per_s:+(gait/n).toFixed(1),body_turn_deg_per_s:+(turn/n*60).toFixed(1)};
  };
  run('clean',{noise:0,street:true}); run('noisy',{noise:2.5,street:true}); run('noisy, stuttering',{noise:2.5,clump:8,street:true});
  run('noisy, compass 30 right',{noise:2.5,clump:8,seen:.5,wrong:-30,street:true}); run('noisy, compass 30 left',{noise:2.5,clump:8,seen:.5,wrong:30,street:true});
  run('no pavement lock',{hover:true,street:true}); run('no pavement lock, compass 20 wrong',{hover:true,wrong:20,street:true});
  return out;
}
