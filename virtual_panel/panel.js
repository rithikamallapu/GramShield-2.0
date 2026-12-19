'use strict';
// Python owns the virtual clock at manual crossings and the complete automatic plan.
const $=id=>document.getElementById(id);
const send=(type,fields)=>parent.postMessage({isStreamlitMessage:true,type:'streamlit:'+type,...fields},'*');
let height=0;
function resize(){
  if(document.fullscreenElement)return;
  const h=Math.ceil(document.body.getBoundingClientRect().height)+5;
  if(h>10 && h!==height){height=h;send('setFrameHeight',{height:h});}
}
new ResizeObserver(resize).observe(document.body);
const stations=['Highway approach','Village entrance','Inside village'];
const kmh=n=>n==null?'—':Number(n.toFixed(1)).toString();
const time=t=>new Date(t*1000).toISOString().slice(11,19);
let params, session={}, stage='Ready', carIndex=0, elapsed=0, pending=false, request=0,last=0;
let received=0, held=0, manual=false, phone=false, activeKey='', localRequest=0;
let motion=new ManualMotion();
const count=()=>session.records?.length||0;
const car=()=>session.cars?.[carIndex];
function emit(value){
  send('setComponentValue',{dataType:'json',value:{...value,revision:params.revision,request:++request}});
}
let outgoing=null, pulse=0;
function control(command){
  if(command){held=0;motion.input(0);}
  if(phone&&command)outgoing={command,commandId:Date.now()};
  pulse=performance.now();
  emit({pedal:held,command:command||null,...outgoing});
}
function pedal(n){
  if(!(phone||manual)||held===n)return;
  held=n;
  if(manual){
    motion.input(n);
    localRequest=request+1;
  }
  control();
}
function bindPedal(id,n){
  const btn=$(id);
  btn.onpointerdown=e=>{
    if(e.button!==0)return;
    e.preventDefault();btn.focus({preventScroll:true});btn.setPointerCapture(e.pointerId);pedal(n);
  };
  btn.onpointerup=btn.onlostpointercapture=btn.onpointercancel=()=>{if(held===n)pedal(0)};
  btn.oncontextmenu=e=>e.preventDefault();
}
for(const prefix of ['phoneBrake','brake'])bindPedal(prefix,-1);
for(const prefix of ['phoneAccel','accelerate'])bindPedal(prefix,1);
window.addEventListener('blur',()=>pedal(0));
document.addEventListener('visibilitychange',()=>{if(document.hidden)pedal(0)});
window.addEventListener('keydown',e=>{
  if(!manual)return;
  if(['ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();pedal(e.key==='ArrowUp'?1:-1)}
});
window.addEventListener('keyup',e=>{if(manual&&['ArrowUp','ArrowDown'].includes(e.key))pedal(0)});
for(const cmd of ['start','pause','reset']){
  const button=$('phone'+cmd[0].toUpperCase()+cmd.slice(1));
  // Send touch commands without waiting for a browser's synthetic mouse click.
  button.onpointerdown=e=>{
    if(e.pointerType==='touch'&&!button.disabled){e.preventDefault();control(cmd);}
  };
  button.onclick=e=>{if(e.pointerType!=='touch' && !button.disabled)control(cmd);};
}
function status(id,text){
  if(id==='connection')status('fullscreenConnection',text);
  $(id).textContent=text;
  $(id).classList.toggle('online',text==='Connected'||text==='Controller connected');
}
function crossingNotice(id,notice){
  const node=$(id);
  const key=JSON.stringify(notice||null);
  if(node.dataset.last===key)return;
  node.dataset.last=key;
  node.hidden=!notice;
  node.replaceChildren();
  if(!notice)return;
  node.className='crossingNotice '+(notice.warning?'warning':'clear');
  node.setAttribute('role',notice.warning?'alert':'status');
  const title=document.createElement('strong'),label=document.createElement('small'),body=document.createElement('div');
  title.textContent=(notice.warning?'Warning · ':'')+notice.title;
  label.textContent=notice.label;
  body.textContent=notice.message;
  node.append(title,label,body);
}
function mobile(data){
  crossingNotice('phoneNotice',data.notice);
  if(outgoing&&data.ack===outgoing.commandId)outgoing=null;
  const online=data.connection==='Connected';
  status('linkState',data.connection);
  $('phoneVehicle').textContent=data.vehicle?data.vehicle+' · '+data.driver:data.connection==='Waiting for laptop'?'Keep Mobile Remote Control open on the laptop. If the laptop was refreshed, scan its new code.':'Open Mobile Remote Control on the laptop';
  $('phoneSpeed').textContent=kmh(data.speed);
  $('phoneStatus').textContent=data.stage?data.stage+' · Target '+data.target+' km/h':'';
  for(const btn of $('phone').querySelectorAll('button'))btn.disabled=!online;
  $('phoneStart').disabled=!online||data.stage==='Running';
  $('phoneStart').textContent=data.stage==='Paused'?'Resume':'Start';
  $('phonePause').disabled=!online||data.stage!=='Running';
  if(!online)held=0;
  if(outgoing&&Date.now()-outgoing.commandId>3000)outgoing=null;
}
setInterval(()=>{
  if(!phone&&!manual)return;
  if(performance.now()-received>4000){
    held=0;motion.input(0);
    if(phone)mobile({connection:'Waiting for laptop'});
    else status('connection','Connection lost');
  }
  const elapsed=performance.now()-pulse;
  if(!document.hidden && (pulse<=received||elapsed>1200) && elapsed>=(phone?300:(stage==="Running"?160:300)))control();
},30);
function transition(next){
  stage=next;
  const running=next==='Running',paused=next==='Paused';
  $('start').disabled=running||paused||next==='Starting';
  $('start').textContent=next==='Complete'?'Run again':'Start Simulation';
  $('pause').disabled=!running&&!paused;
  $('pause').textContent=paused?'Resume':'Pause';
  $('phase').textContent=stage+' · '+(carIndex+1)+' / '+params.config.count+' · '+(manual?'Manual':car()?.driver||params.driver);
  last=performance.now();
}
function clear(){
  session={};elapsed=0;pending=false;carIndex=0;held=0;motion=new ManualMotion();localRequest=0;
  $('error').hidden=true;
  transition('Ready');show();
}
$('start').onclick=()=>{
  if(manual)return control('start');
  clear();transition('Starting');emit({action:'start'});
};
$('reset').onclick=()=>{
  if(manual)return control('reset');
  clear();emit({action:'reset'});
};
$('pause').onclick=()=>{
  if(manual)return control(stage==='Running'?'pause':'start');
  transition(stage==='Running'?'Paused':'Running');
};
$('copy').onclick=async()=>{
  try{await navigator.clipboard.writeText($('pair').href);$('copy').textContent='Copied';}
  catch{window.prompt('Copy your private controller link',$('pair').href);}
};
const privatePreview=url=>/(?:^|\.|--)preview\.chatgpt\.site$/i.test(url.hostname);
const loopback=url=>/^(localhost|127(?:[.]\d+){3}|0[.]0[.]0[.]0|\[::1\])$/.test(url.hostname);
function pairing(open,controller=false){
  $('pairing').hidden=!open;
  $('showQR').textContent=open?'Close pairing':loopback(location)?'Wi-Fi setup':'Show QR code';
  $('showQR').setAttribute('aria-expanded',String(open));
  if(!open){$('qr').replaceChildren();return}
  const url=new URL($('pair').href);
  const local=loopback(url);
  const cloud=privatePreview(url);
  $('qr').hidden=local;
  $('pairStep').hidden=!cloud;
  $('pairAlternative').hidden=!cloud;
  if(cloud){
    $('pairTitle').textContent=controller?'2 · Connect the controller':'1 · Open GramShield on your phone';
    $('pairHint').textContent=controller
      ?'Scan this second code in the same signed-in browser. Keep this laptop tab open. If the camera opens another browser, use Copy link and send the private link to your phone.'
      :'Scan in Safari or Chrome and sign in with the same ChatGPT account as this laptop. Once GramShield opens on your phone, select the button below on the laptop.';
    $('pairStep').textContent=controller?'Back to sign-in code':'Show controller QR';
    $('pairStep').onclick=()=>pairing(true,!controller);
    $('pairAlternative').textContent='404 or a different account? Use Download Wi-Fi ZIP above. Extract it on your laptop and run Start_WiFi.cmd (Windows) or python3.12 start_wifi.py (Mac/Linux). Scan the new local QR on the same Wi-Fi. No ChatGPT login required.';
    if(!controller)url.search='';
  }else{
    $('pairTitle').textContent=local?'Open the Wi-Fi version':'Connect your phone';
    $('pairHint').textContent=local?'This address works only on this laptop. Run start_wifi.py in the extracted folder and open the address it prints.'
      :'Use the same trusted Wi-Fi or hotspot on both devices. Scan in your browser or use Copy link. Keep this laptop tab open.';
  }
  if(!local){
    const qr=qrcode(0,'M');
    qr.addData(url.href);qr.make();
    $('qr').innerHTML=qr.createSvgTag(5,20,'Private phone controller link');
  }
}
$('showQR').onclick=()=>pairing($('pairing').hidden);
function initialize(){
  pairing(false);
  $('sensors').innerHTML=stations.map((s,i)=>'<div class="gate" id="gate'+i+'" style="left:'+100*[150,750,1110][i]/1230+'%"><b>0'+(i+1)+' · '+s+'</b><span></span></div>').join('');
  $('fullscreenConnection').hidden=$('remote').hidden=$('pedals').hidden=!manual;
  $('play').hidden=manual;
  if(manual){
    // Never send the private room key to an unrelated embedding page.
    const ref=new URL(document.referrer||location.origin);
    const url=ref.origin===location.origin?ref:new URL(location.origin);
    if(privatePreview(url))url.pathname='/';
    const local=loopback(url);
    $('pair').hidden=$('copy').hidden=local;
    $('showQR').textContent=local?'Wi-Fi setup':'Show QR code';
    $('linkScope').textContent=privatePreview(url)?'Private preview · Same account required. For guest phones use the Wi-Fi ZIP.'
      :local?'This laptop address is unreachable from a phone.':'Keep the controller link private.';
    url.search='';url.hash='';url.searchParams.set('remote',params.room);
    $('pair').href=url.href;$('copy').textContent='Copy link';
  }
  clear();
  if(params.changed){
    $('error').hidden=false;
    $('error').textContent='Run cleared after settings changed. Start a new simulation to use these inputs.';
  }
}
window.addEventListener('message',e=>{
  if(e.source!==parent||e.data.type!=='streamlit:render')return;
  received=performance.now();
  $('bootStatus').hidden=true;
  params=e.data.args;
  phone=!!params.phone;
  $('phone').hidden=!phone;$('dashboard').hidden=phone;
  if(phone){mobile(params.phone);return}
  const init=activeKey!==params.revision;
  manual=!!params.room;
  if(init){activeKey=params.revision;initialize();}
  if(params.error){
    $('error').hidden=false;$('error').textContent=params.error;transition('Ready');return;
  }
  const updated=params.state;
  if(!updated.token)return;
  if(manual){
    status('connection',params.connected?'Controller connected':'Waiting for controller');
    const d=updated.live;
    const changed=init||updated.token!==session.token||count()!==updated.records.length||stage!==d.stage||carIndex!==d.index;
    if(params.connected&&!$('pairing').hidden)pairing(false);
    const reset=init||updated.token!==session.token||carIndex!==d.index||stage!==d.stage;
    if(reset)held=0;
    if(reset)motion.input(0);
    motion.sync(d,params.config,received,params.pedal,reset,params.ack>=localRequest);
    session=updated;carIndex=d.index;
    if(changed){
      if(d.stage!=='Ready')$('error').hidden=true;
      transition(d.stage);show();
    }
    if(reset||d.stage!=='Running')paintManual(received);
    return;
  }
  if(updated.token!==session.token){
    if(!init&&stage!=='Starting')return;
    session=updated;
    carIndex=Math.max(0,Math.ceil(count()/3)-1);
    elapsed=count()?car().times[(count()-1)%3]:0;
    const done=count()===3*session.cars.length;
    if(done)elapsed=car().end;
    transition(init?(done?'Complete':'Paused'):'Running');
  }else{
    if(updated.records.length<=count())return;
    session=updated;pending=false;
  }
  show();
});

function drawChart(records,target){
  const xs=[70,230,393];
  const top=Math.ceil(Math.max(20,target,...records.map(r=>r.speed))/20)*20;
  const y=s=>116-92*s/top;
  const label=(x,v,txt,color='#456156',anchor='middle')=>'<text x="'+x+'" y="'+v+'" text-anchor="'+anchor+'" fill="'+color+'" font-size="11">'+txt+'</text>';
  let svg='';
  for(let k=0;k<=4;k++){
    const n=k*top/4;
    svg+='<path d="M33 '+y(n)+'H443" stroke="#dce6df"/>'+label(26,y(n)+4,n,'#55685e','end');
  }
  svg+='<path d="M33 '+y(target)+'H443" stroke="#b36c16" stroke-dasharray="5 4" stroke-width="1.5"/>'+label(439,y(target)-4,'Target '+target,'#884615','end');
  ['Approach','Entrance','Inside'].forEach((txt,i)=>svg+=label(xs[i],137,txt));
  const audit=session.result?.audit[carIndex];
  for(const [i,r] of records.entries()){
    const color=(i===2&&audit?.rebound)||(i===1&&audit?.entry===false)?'#b93d27':'#126d4c';
    if(i)svg+='<path d="M'+xs[i-1]+' '+y(records[i-1].speed)+' L'+xs[i]+' '+y(r.speed)+'" stroke="'+color+'" stroke-width="3"/>';
    svg+='<circle cx="'+xs[i]+'" cy="'+y(r.speed)+'" r="5" fill="'+color+'" stroke="white" stroke-width="2"/>'+label(xs[i],y(r.speed)-10,kmh(r.speed),color);
  }
  $('chart').innerHTML=svg;
}
function show(){
  crossingNotice('crossingNotice',session.review?.notice);
  const cfg=params.config,r=session.result,a=r?.audit[carIndex],c=car();
  const records=session.records?.slice(carIndex*3,carIndex*3+3)||[];
  const target=cfg.target, value=i=>kmh(records[i]?.speed);
  landscape.set(cfg.weather,target,cfg.vehicle);
  if(!c){paintAt(-40,cfg.speed/3.6,0,0);}
  else if(!manual)paint();
  $('vehicleName').textContent=params.label+'  /  '+(c?.id||'V001');
  $('conditions').textContent=params.weather+'   ·   Sight '+cfg.sight+' m   ·   '+cfg.grade+'% grade   ·   '+cfg.warning+' m to entry   ·   120 m inside';
  $('goal').textContent=target;
  $('needed').textContent=kmh(c?.needed??params.preview?.needed);
  $('reduction').textContent=kmh(a?.reduction);
  let note=manual?'Hold a pedal or use ↑ and ↓ with the road panel focused. Release to coast.':'Change the vehicle, speed or conditions in Scenario inputs. Start to record station readings.';
  let board=cfg.speed+' km/h approach',warn=false;
  if(c&&stage!=='Ready'){
    board='Approaching station 1';
    note='Waiting for the first crossing.';
    if(records.length){
      board=c.recognised?'Warning visible · '+target+' km/h':'Warning not recognised';
      warn=!c.recognised||c.needed>cfg.warning;
      if(c.recognised&&c.needed>cfg.warning)board='Shortfall · '+kmh(c.needed-cfg.warning)+' m';
      note='Approach '+value(0)+' km/h. Sight-based speed bound '+kmh(c.sight_bound)+' km/h. '+(!c.recognised?'Insufficient reading time. ':'')+'Awaiting entry.';
    }
    if(a?.entry!=null){
      board=a.entry?'Entry compliant':'Above target at entry';
      warn=!a.entry;
      note='Entry '+value(1)+' km/h '+(a.entry?'meets':'exceeds')+' the '+target+' km/h target. Awaiting station 3.';
    }
    if(records.length===3){
      board=a.sustained?'Sustained compliance':a.persistent?'Persistent excessive speed':a.rebound?'Speed rebound · +'+kmh(records[2].speed-records[1].speed)+' km/h':'Excessive entry speed';
      warn=!a.sustained;
      note='Entry '+value(1)+' km/h, then '+value(2)+' km/h inside. '+(a.rebound?'Speed rebound detected. ':a.sustained?'Both readings meet the target. ':'Entry above target. ')+(a.persistent?'Above target at all three stations.':'');
    }
  }
  $('notice').textContent=note;$('notice').classList.toggle('warn',warn);
  $('guidance').textContent=board;$('guidance').parentElement.classList.toggle('warn',warn);
  stations.forEach((s,i)=>{
    const elem=$('gate'+i),reading=records[i];
    elem.classList.toggle('active',!!reading);
    elem.classList.toggle('warn',Boolean(i>0&&reading&&reading.speed>target));
    elem.querySelector('span').innerHTML=reading?value(i)+' <i>km/h</i>':'<i>Awaiting pass</i>';
    $('beam'+i).setAttribute('opacity',reading?'.62':'.14');
  });
  $('runName').textContent=c?.id||params.label;
  $('events').textContent=count()+' / '+3*cfg.count+' readings';
  $('compliant').textContent=r?.entries?r.compliant+' / '+r.entries:'—';
  $('sustained').textContent=r?.complete?r.sustained+' / '+r.complete:'—';
  $('rebounds').textContent=r?.complete?r.rebounds+' / '+r.complete:'—';
  drawChart(records,target);
  $('log').innerHTML=(session.records||[]).map((row,i)=>'<tr><td>'+row.run_id+'</td><td>'+row.timestamp.slice(11,23)+'</td><td>'+stations[row.station_id-1]+'</td><td>'+kmh(row.speed)+'</td><td>'+session.history[i]+'</td></tr>').reverse().join('');
  for(const el of $('downloads').children)el.disabled=!count();
  const link=session.review?.rows[carIndex];
  $('driveLink').hidden=!link;
  if(link){
    $('predicted').textContent='Model entry '+kmh(link.model_entry_kmh)+' km/h'+(link.entrance_kmh==null?' · Waiting for entry':' · Driven entry '+kmh(link.entrance_kmh)+' km/h');
    $('recommend').textContent=link.review;
  }
  summary();
}
function summary(){
  const result=session.result,s=result?.summary;
  $('summary').hidden=!s;
  if(!s)return;
  const fraction=n=>s.total?kmh(100*n/s.total)+'% ('+n+'/'+s.total+')':'—';
  const item=(title,value)=>'<div><small>'+title+'</small><b>'+value+'</b></div>';
  const recommendations=session.review?.rows.map(row=>'<p><strong>'+row.run_id+'</strong> · Model entry '+kmh(row.model_entry_kmh)+' km/h · '+row.review+'</p>').join('')||'';
  $('reportBody').innerHTML='<p>'+s.monitored+' monitored of '+params.config.count+' planned · '+s.total+' complete · '+s.incomplete+' incomplete. Only complete journeys are included below.</p>'+
    '<div class="summaryGrid">'+item('Entry compliant',fraction(s.compliant))+item('Sustained compliance',fraction(result.sustained))+item('Excessive entry',fraction(s.excessive))+item('Speed rebound',result.rebounds+' / '+s.total)+'</div>'+
    '<p><strong>Mean speed (km/h)</strong>　'+stations.map((name,i)=>name+' '+kmh(s.means[i])).join(' · ')+'</p>'+
    '<p><strong>Safety concerns</strong>　'+(s.concerns.join(' · ')||(s.total?'No exceedance in the completed journeys.':'Awaiting a complete journey.'))+'</p>'+
    '<p><strong>For engineering review</strong>　'+(s.measures.join(' ')||'Insufficient readings.')+'</p>'+
    '<details><summary>Linked results by vehicle</summary>'+recommendations+'</details>';
}
function paintAt(pos,v,a,t){
  const w=params.config.warning;
  const x=pos<0?55+(pos+40)*95/40:pos<w?150+600*pos/w:pos<w+120?750+3*(pos-w):1110+75*(pos-w-120)/30;
  landscape.position(x,a<0);
  const stamp=time(t),speed=kmh(v*3.6);
  if($('clock').textContent!==stamp)$('clock').textContent=stamp;
  if($('current').textContent!==speed)$('current').textContent=speed;
}
function paintManual(now){
  const f=motion.step(now);
  if(f)paintAt(f.x,f.v,f.a,f.t);
}
function paint(){
  const c=car(), seg=c.segments.find(s=>elapsed<s.t+s.duration)||c.segments.at(-1);
  const dt=Math.min(seg.duration,Math.max(0,elapsed-seg.t));
  paintAt(seg.x+seg.v*dt+.5*seg.a*dt*dt,seg.v+seg.a*dt,seg.a,elapsed);
}
function animate(now){
  requestAnimationFrame(animate);
  if(manual){if(stage==="Running"&&!document.hidden)paintManual(now);return;}
  if(stage!=='Running')return;
  const dt=Math.min(.08,Math.max(0,(now-last)/1000))*Number($('rate').value);
  last=now;
  if(document.hidden)return;
  const c=car(),n=count()-3*carIndex;
  const next=c.times[n];
  // Never pass a second gate before Python has acknowledged the first.
  if(pending && elapsed+dt >= (c.times[n+1]??c.end))return;
  elapsed=Math.min(c.end,elapsed+dt);
  if(next!==undefined && elapsed>=next && !pending){
    pending=true;
    emit({action:'cross',token:session.token,index:count()});
  }
  paint();
  if(elapsed>=c.end && !pending && n===3){
    if(carIndex+1===session.cars.length)transition('Complete');
    else { carIndex++;transition('Running');show(); }
  }
}
function download(filename,data,type){
  const uri=URL.createObjectURL(new Blob([data],{type}));
  const a=document.createElement('a');a.href=uri;a.download='GramShield_virtual_'+filename;a.click();
  setTimeout(()=>URL.revokeObjectURL(uri),10000);
}
function csv(rows){
  const keys=Object.keys(rows[0]);
  return [keys.join(','),...rows.map(row=>keys.map(key=>'"'+String(row[key]??'').replaceAll('"','""')+'"').join(','))].join('\r\n')+'\r\n';
}
$('csv').onclick=()=>download('readings.csv',csv(session.records),'text/csv');
$('json').onclick=()=>download('readings.jsonl',session.records.map(row=>JSON.stringify(row)).join('\n')+'\n','application/x-ndjson');
$('audit').onclick=()=>download('audit.csv',csv(session.result.audit.map((a,i)=>{
  const c=session.cars[i],read=session.records.slice(i*3,i*3+3);
  return {...a,source:'synthetic',quality:'assumed',scale:'full',weather:session.config.weather,
    seed:session.config.seed,driver:c.driver,reaction_s:c.reaction,braking_mps2:c.braking,
    required_m:c.needed,recognised:c.recognised,assumed_grade_pct:params.config.grade,vehicle:params.label,acceleration_mps2:params.config.accel,station_m:[0,params.config.warning,params.config.warning+120].join(' / '),target_kmh:session.config.target,approach_kmh:read[0]?.speed,
    entrance_kmh:read[1]?.speed,inside_kmh:read[2]?.speed,complete:read.length===3,limitations:'Virtual vehicle model only. No physical measurements or site assessment.'};
})),'text/csv');
$('expand').onclick=async()=>{
  try{
    if(document.fullscreenElement)await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  }catch{
    $('error').hidden=false;
    $('error').textContent='This browser does not allow fullscreen. Use browser zoom to fit the display.';
  }
};
document.addEventListener('fullscreenchange',()=>{
  const label=document.fullscreenElement?'Exit fullscreen':'Fullscreen';
  $('expand').setAttribute('aria-label',label);
  $('expand').title=label;
  $('expand').querySelector('span').textContent=label;
  resize();
});
window.panelReady=()=>send('componentReady',{apiVersion:1});
window.panelReady();
window.addEventListener('pageshow',()=>{height=0;resize()});
document.addEventListener('visibilitychange',()=>{if(!document.hidden){height=0;resize()}});
requestAnimationFrame(animate);
$('report').onclick=()=>{
  const c=params.config;
  const html='<!doctype html><html lang="en"><meta charset="utf-8"><title>GramShield · Simulation session</title>'+
    '<style>body{font:14px/1.5 Arial;color:#183c31;max-width:960px;margin:4% auto}h1{border-bottom:2px solid #1b754d;padding-bottom:8px}.summaryGrid{display:flex;gap:22px}.summaryGrid b{display:block;font-size:17px}table{font-size:12px;border-collapse:collapse;width:100%;text-align:left}td,th{padding:5px;border-bottom:1px solid #ccc}tr{break-inside:avoid}</style>'+
    '<h1>GramShield · Simulation session</h1><p>Simulated vehicle data · synthetic · assumed parameters · '+stage+'</p>'+
    '<p>'+params.label+' · '+(manual?'Mobile Remote Control':params.driver)+' · '+params.weather+' · '+c.speed+' km/h initial · '+c.target+' km/h target · '+c.warning+' m to entrance · 120 m inside</p>'+
    '<p>Reaction '+c.reaction+' s · Braking '+c.decel+' m/s² · Net acceleration '+c.accel+' m/s² · Grade '+c.grade+'% · Sight '+c.sight+' m · Sign legibility '+c.leg+' m · Clear range '+c.clear+' m · Reading time '+c.read+' s · Stopping deceleration '+c.stop+' m/s²'+(manual?' · Driver controlled':(' · Seed '+c.seed+(c.count>1?' · Batch inputs vary by up to 5 km/h and 0.25 s':'')))+'</p>'+
    $('reportBody').innerHTML.replace('<details>','<details open>')+'<h2>Virtual crossings</h2>'+document.querySelector('table').outerHTML+
    '<p>Illustrative road and ideal sensors. Synthetic clock starts 1 January 2026 UTC. No physical measurements or site assessment. Confirm assumptions through field surveys before considering treatments.</p></html>';
  download('session.html',html,'text/html');
};
