// Key positions are independent of their camera headings. Segment durations are seconds.
export function heading(pose) {
  const [x,y,z]=pose.target.map((n,i)=>n-pose.position[i]);
  return {yaw:Math.atan2(x,z), pitch:Math.atan2(y,Math.hypot(x,z)), distance:Math.max(.001,Math.hypot(x,y,z))};
}
export function aimPose(position,yaw,pitch,distance) {
  const horizontal=Math.cos(pitch)*distance;
  return {position,target:[position[0]+Math.sin(yaw)*horizontal,position[1]+Math.sin(pitch)*distance,position[2]+Math.cos(yaw)*horizontal]};
}
export function normalizePoints(points,oldSeconds=6) {
  const equal=oldSeconds/Math.max(1,points.length-1);
  return points.map(p=>({...p,hold:Number.isFinite(p.hold)&&p.hold>=0?p.hold:0,
    travel:Number.isFinite(p.travel)&&p.travel>0?p.travel:equal}));
}
export function arrival(points,index) {
  let seconds=0;
  for(let i=0;i<index;i++)seconds+=points[i].hold+points[i].travel;
  return seconds;
}
export function duration(points) {
  return points.length?arrival(points,points.length-1)+points.at(-1).hold:0;
}
// Hermite tangents use real segment times, including zero velocity at a hold.
// A sign change flattens that component, preventing a bend from overshooting.
function slope(a,b) {return a*b>0?2*a*b/(a+b):0;}
export function segmentPose(points,index,f) {
  const a=points[index],b=points[index+1];
  if(!b||f<=0)return a;
  if(f>=1)return b;
  const prev=points[index-1]||a,next=points[index+2]||b;
  function curve(p,x,y,n) {
    const delta=y-x,velocity=delta/a.travel;
    const start=a.hold?0:slope((x-p)/prev.travel,velocity)*a.travel;
    const end=b.hold?0:slope(velocity,(n-y)/b.travel)*a.travel;
    return x+f*(start+f*(3*delta-2*start-end+f*(start+end-2*delta)));
  }
  const position=a.position.map((x,i)=>curve(prev.position[i],x,b.position[i],next.position[i]));
  const [p,q,r,s]=[prev,a,b,next].map(heading);
  const unwrap=(angle,ref)=>ref+Math.atan2(Math.sin(angle-ref),Math.cos(angle-ref));
  p.yaw=unwrap(p.yaw,q.yaw);r.yaw=unwrap(r.yaw,q.yaw);s.yaw=unwrap(s.yaw,r.yaw);
  const sample=k=>curve(p[k],q[k],r[k],s[k]);
  return aimPose(position,sample('yaw'),sample('pitch'),sample('distance'));
}
export function timedPose(points,seconds) {
  for(let i=0;i<points.length;i++){
    const p=points[i];
    if(seconds<=p.hold||i===points.length-1)return p;
    seconds-=p.hold;
    if(seconds<p.travel)return segmentPose(points,i,seconds/p.travel);
    seconds-=p.travel;
  }
}
export function routePose(points,t) {
  if(!points.length)return null;
  const at=Math.max(0,Math.min(1,t))*(points.length-1),i=Math.floor(at);
  return segmentPose(points,i,at-i);
}
