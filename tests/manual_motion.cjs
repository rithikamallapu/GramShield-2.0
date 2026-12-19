// Run with node tests/manual_motion.cjs. Simulate jitter without a browser or network.
const assert=require('node:assert/strict');
const ManualMotion=require('../virtual_panel/motion.js');
const motion=new ManualMotion();
const cfg={accel:1,grade:0,decel:2,warning:200};
const snapshot=t=>({x:-40+20*t+t*t/2,v:20+t,a:1,t,stage:'Running'});
motion.sync(snapshot(0),cfg,0,0,true,true);
motion.input(1);
let previous=-40;
const received=[144,400,432,960,1168,1328];
for(let ms=16;ms<=1600;ms+=16){
  if(received.includes(ms))motion.sync(snapshot(ms/1000),cfg,ms,1,false,true);
  const point=motion.step(ms);
  assert(point.x>previous && point.x-previous<.4,'No stalled, reversed or jumping frames');
  assert(point.v>20,'Responds before first packet');
  previous=point.x;
}
motion.input(0);
assert.equal(motion.step(1616).a,0);
motion.input(-1);
assert(motion.step(1632).a<0);
const paused={...snapshot(1.7),stage:'Paused'};
motion.sync(paused,cfg,1700,0,true,true);
assert.equal(motion.step(3000).x,paused.x);
motion.input(0);
motion.sync(snapshot(0),cfg,3100,1,true,true);
motion.step(3200);
const stopped=motion.step(4200).x;
assert.equal(motion.step(4600).x,stopped);
console.log('Manual motion timing checks passed.');
