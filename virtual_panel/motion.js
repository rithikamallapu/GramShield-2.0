'use strict';
// Visual prediction only. Only core.drive reports speeds and station crossings.
class ManualMotion {
  constructor() {
    this.frame = null;
    this.remote = null;
    this.local = 0;
    this.release = false;
  }
  input(pedal) {
    // A local release stops acceleration immediately, even with a reply in flight.
    this.release = this.local !== 0 && pedal === 0;
    this.local = pedal;
  }
  sync(d, cfg, now, pedal, reset, ack) {
    this.cfg = cfg;
    this.remote = d;
    this.received = now;
    this.pedal = pedal;
    if (ack) this.release = false;
    if (reset || !this.frame || d.stage !== 'Running') {
      this.frame = {x:d.x, v:d.v, t:d.t, a:0};
      this.last = now;
      this.release = false;
    }
    return this.frame;
  }
  step(now) {
    const f=this.frame, d=this.remote;
    if (!f || d.stage!=='Running') return f;
    const age=Math.max(0,(now-this.received)/1000);
    // Do not drive on indefinitely during a lost connection or background tab.
    const dt=Math.max(0,Math.min(.1,(now-this.last)/1000));
    this.last=now;
    if (age>1 || !dt) return f;
    const c=this.cfg, cap=200/3.6;
    const pedal=this.local || (this.release || age>.85 ? 0 : this.pedal);
    const accel=pedal>0 ? c.accel : pedal<0 ? -(c.decel+.0981*c.grade) : 0;
    const speed=v=>Math.min(cap,Math.max(0,v));
    const v=speed(f.v+accel*dt);
    const x=f.x+(f.v+v)*dt/2;
    // Reconcile small clock and position differences over multiple frames.
    // Delayed packets must not snap the car backwards or restart a tween.
    const bound=speed(d.v+accel*age);
    const predicted=d.x+(d.v+bound)*age/2;
    const blend=1-Math.exp(-dt/.16);
    const correction=Math.max(-.3*(x-f.x),Math.min((predicted-x)*blend,dt*(v*.35+1)));
    f.x=Math.min(c.warning+150,x+correction);
    f.v=speed(v+(bound-v)*blend);
    f.t+=dt+(d.t+age-f.t-dt)*blend;
    f.a=accel;
    return f;
  }
}
if (typeof module!=='undefined') module.exports=ManualMotion;
