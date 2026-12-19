{% macro script(this, kwargs) %}
(function(map, payload) {
  const {osm, example, stations}=payload;
  const box=map.getContainer();
  const escape=value=>{
    const node=document.createElement('span');
    node.textContent=value;
    return node.innerHTML;
  };
  const credit='<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>';
  map.attributionControl.setPrefix('<a href="https://leafletjs.com" target="_blank" rel="noopener">Leaflet</a>').addAttribution(credit);
  map.setMinZoom(9);
  map.setMaxZoom(19);
  function control(position,cls,markup) {
    const node=L.DomUtil.create('div','gs-box '+cls);
    node.innerHTML=markup;
    L.DomEvent.disableClickPropagation(node);
    L.DomEvent.disableScrollPropagation(node);
    const ctl=L.control({position});
    ctl.onAdd=()=>node;
    ctl.addTo(map);
    return node;
  }
  function icon(path) {
    return '<svg width="19" height="19" aria-hidden="true" viewBox="0 0 24 24"><path d="'+path+'"/></svg>';
  }
  const search=control('topleft','gs-search','<form role="search">'+icon('M18 10a8 8 0 1 1-16 0a8 8 0 1 1 16 0M16 16l6 6')+
    '<input aria-label="Search corridor" type="search" placeholder="Search villages and roads" autocomplete="off"><button aria-label="Go to result">Go</button></form><div class="gs-results"></div>');
  const inputField=()=>search.querySelector('input');
  const status=control('topleft','gs-note','');
  status.setAttribute('role','status');
  const actions=control('topright','gs-actions','');
  function action(label,path,fn) {
    const b=document.createElement('button');
    b.title=label;
    b.setAttribute('aria-label',label);
    b.innerHTML=icon(path);
    b.onclick=fn;
    actions.append(b);
    return b;
  }
  const local=L.layerGroup().addTo(map);
  const shapes={};
  for(const [id,kind,pts] of osm.land){
    if(kind==='water'){(shapes.water ||= []).push(pts);continue;}
    L.polygon(pts,{interactive:false,stroke:false,fillOpacity:.9,
      fillColor:{built:'#e4dfd6',lake:'#a9d4e4',woods:'#c6dfbc'}[kind]}).addTo(local);
  }
  const segments=new Map(),roads=new Map();
  for(const [id,kind,name,ref,pts] of osm.roads){
    const key=['primary','secondary','trunk','motorway'].includes(kind)?'major':
       ['residential','tertiary','unclassified'].includes(kind)?'minor':'lane';
    (shapes[key] ||= []).push(pts);
    if(osm.ways.includes(id))segments.set(id,pts);
    const label=name||ref;
    if(label && (!roads.has(label)||roads.get(label).length<pts.length))roads.set(label,pts);
  }
  const route=osm.ways.map(id=>segments.get(id));
  function line(pts,color,weight,group=local){
    return L.polyline(pts||[],{color,weight,interactive:false}).addTo(group);
  }
  line(shapes.water,'#9ac8d8',2);
  line(shapes.lane,'#deddd5',1);
  line(shapes.minor,'#d8d4c7',3);
  line(shapes.minor,'#fff',2);
  line(shapes.major,'#c4bba2',6);
  line(shapes.major,'#fff7d9',4);
  const highway=[line(route,'#fff',9,map),line(route,'#0d5137',6,map),line(route,'#5dd29d',2,map)];
  const bounds=L.latLngBounds(route.flat());
  const fit=()=>{
    map.closePopup();
    inputField().value='';
    if(box.clientWidth && box.clientHeight)map.fitBounds(bounds,{paddingTopLeft:[30,76],paddingBottomRight:[40,95],animate:false});
  };
  fit();
  requestAnimationFrame(()=>{map.invalidateSize();fit();});
  const full=action('Fullscreen','M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',async()=>{
    try { if(document.fullscreenElement) await document.exitFullscreen();else await box.requestFullscreen(); }
    catch {status.textContent='Fullscreen unavailable in this browser. Use the frame expand control.';}
  });
  document.addEventListener('fullscreenchange',()=>{
    full.title=document.fullscreenElement?'Exit fullscreen':'Fullscreen';
    full.setAttribute('aria-label',full.title);
    setTimeout(()=>map.invalidateSize(),100);
  });
  action('Fit route','M4 12a8 8 0 1 1 16 0a8 8 0 1 1-16 0M12 1v6m0 10v6M1 12h6m10 0h6',fit);
  action('Zoom in','M4 12h16M12 4v16',()=>map.zoomIn());
  action('Zoom out','M4 12h16',()=>map.zoomOut());

  // Place nodes are settlement labels, never assumed sign or sensor locations.
  const locations=[],index=[];
  const focus=['Tupranpet','Malkapur','Jothinagar','Choutuppal','Gundlabai Gudem'];
  let selected=null;
  const pointIcon=kind=>L.divIcon({className:'gs-pin',html:'<i class="gs-dot '+kind+'"></i>',iconSize:[27,27]});
  function pin(name,alias,point,type,kind,content){
    const marker=L.marker(point,{icon:pointIcon(kind),title:name,alt:name});
    marker.bindPopup('<strong>'+escape(name)+'</strong><br>'+point.map(n=>n.toFixed(5)).join(', ')+'<br>'+content,
      {minWidth:160,maxWidth:235,autoPanPaddingTopLeft:[20,68],autoPanPaddingBottomRight:[48,105]});
    const item={name,point,type,marker,kind};
    marker.on('popupopen',()=>{
      if(selected)selected.getElement()?.firstElementChild.classList.remove('active');
      selected=marker;
      marker.getElement().firstElementChild.classList.add('active');
    });
    locations.push(item);
    index.push({name,alias,type,go:()=>{
      map.setView(point,15,{animate:false});
      marker.addTo(map).openPopup();
    }});
  }
  for(const s of stations){
    pin('Station '+s.station,'ESP32',[s.lat,s.lon],'station','station',
      escape(s.quality+' · '+s.source)+'<hr>Location only · No connection inferred.');
  }
  for(const [id,name,y,x,type,alias,offset,ch] of osm.places){
    const survey=offset<=1000;
    const details='<a target="_blank" rel="noopener" href="https://www.openstreetmap.org/node/'+id+'">mapped · '+escape(type)+' · OSM '+id+'</a><hr>'+
      'Nearest NH 65 section point · km '+(ch/1000).toFixed(2)+'<br>Approx. offset '+offset+' m from place node.<hr>'+
      (survey?escape(example)+'<br><b>Warning deficit · survey required</b>':'Context only · Outside the 1 km screening band. No assessment.');
    pin(name,alias,[y,x],type,survey?'survey':'',details);
  }
  function refresh(){
    const used=[];
    const ordered=locations.slice().sort((a,b)=>priority(b)-priority(a));
    function priority(p){
      if(p.marker===selected)return 10;
      if(p.kind==='station')return 9;
      if(focus.includes(p.name))return 6;
      if(p.kind==='survey')return 4;
      return p.type==='village'?2:1;
    }
    for(const p of ordered){
      const m=p.marker, pos=map.latLngToContainerPoint(p.point);
      const visible=priority(p)>=6 || map.getZoom()>=14 || (map.getZoom()>=12 && priority(p)>=2);
      const dist=map.getZoom()>=15?18:map.getZoom()<11?34:42;
      if(!visible || (priority(p)<9 && used.some(q=>q.distanceTo(pos)<dist))){
        m.remove();continue;
      }
      m.addTo(map);
      used.push(pos);
      const label=priority(p)>=6 || map.getZoom()>=14;
      if(label && !m.getTooltip()){
        const below=['Jothinagar','Gundlabai Gudem'].includes(p.name);
        m.bindTooltip(escape(p.name),{permanent:true,direction:below?'bottom':'top',offset:[0,below?7:-7],className:'gs-tooltip',opacity:1});
      }else if(!label && m.getTooltip())m.unbindTooltip();
    }
  }
  refresh();
  map.on('zoomend resize',refresh);
  for(const [name,points] of roads){
    if(name==='NH65')continue;
    index.push({name,type:'road',go:()=>{
      const point=points[Math.floor(points.length/2)];
      map.setView(point,15,{animate:false});
      L.popup().setLatLng(point).setContent('<strong>'+escape(name)+'</strong><br>mapped · road').openOn(map);
    }});
  }
  index.unshift({name:'NH 65',alias:'Hyderabad Vijayawada highway',type:'corridor',go:fit});
  const input=inputField(),results=search.querySelector('.gs-results');
  const norm=s=>s.toLowerCase().replace(/[\s-]/g,'');
  function suggest(){
    const q=norm(input.value);
    results.replaceChildren();
    const list=index.filter(p=>q ? norm(p.name+' '+(p.alias||'')).includes(q):focus.includes(p.name)||p.type==='corridor');
    for (const p of list.slice(0,7)){
      const b=document.createElement('button');
      b.innerHTML=escape(p.name)+'<small>'+escape(p.type)+'</small>';
      b.onclick=event=>{event.stopPropagation();input.value=p.name;input.blur();results.replaceChildren();setTimeout(p.go,0);};
      results.append(b);
    }
    if(!list.length)results.innerHTML='<p>No local match. Try Malkapur or NH 65.</p>';
  }
  input.oninput=suggest;
  input.onfocus=suggest;
  search.querySelector('form').onsubmit=e=>{e.preventDefault();suggest();results.querySelector('button')?.click();};
  search.onkeydown=e=>{e.stopPropagation();if(e.key==='Escape'){results.replaceChildren();input.blur();}};
  search.onfocusout=e=>{if(!search.contains(e.relatedTarget))results.replaceChildren();};
  map.on('click',()=>results.replaceChildren());

  control('bottomleft','gs-key','<span><i class="line"></i>NH 65</span><span><i class="gs-dot survey"></i>Survey required</span><span><i class="gs-dot"></i>Context</span>'+(stations.length?'<span><i class="gs-dot station"></i>Station</span>':''));
  const layers=control('bottomright','gs-layers','');
  const imagery=L.imageOverlay(new URL('../../app/static/map/nh65.jpg',document.baseURI).href,[[17.18,78.72],[17.36,79.02]],{
    attribution:'Contains modified Copernicus Sentinel data (2025)',alt:'Sentinel-2, 6 February 2025'
  });
  const street=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19});
  let timer,active;
  function setLayer(name){
    clearTimeout(timer);
    active=name;
    for(const button of layers.children)button.setAttribute('aria-pressed',String(name===button.textContent));
    map.removeLayer(street);
    map.removeLayer(imagery);
    local.addTo(map);
    highway.forEach(l=>l.bringToFront());
    status.textContent='';
    if(name==='Offline')return;
    if(name==='Satellite'&&!imagery.getBounds().contains(map.getCenter()))fit();
    status.textContent='Loading '+name.toLowerCase()+'…';
    timer=setTimeout(fallback,15000);
    (name==='Satellite'?imagery:street).addTo(map);
  }
  function fallback(){
    if(active==='Offline')return;
    setLayer('Offline');
    status.textContent='Layer unavailable · local roads restored';
  }
  function ready(name){
    if(active!==name)return;
    clearTimeout(timer);
    map.removeLayer(local);
    status.textContent=name==='Satellite'?'Sentinel-2 · 06 Feb 2025 · 10 m pixels':'';
  }
  imagery.on('load',()=>ready('Satellite')).on('error',()=>{if(active==='Satellite')fallback();});
  street.on('load',()=>ready('Street')).on('tileerror',()=>{if(active==='Street')fallback();});
  for(const name of ['Offline','Street','Satellite']){
    const b=document.createElement('button');
    b.textContent=name;
    b.title=({Offline:'Bundled OpenStreetMap roads',Street:'Online OpenStreetMap tiles',Satellite:'Local Sentinel-2 imagery'})[name];
    b.onclick=()=>setLayer(name);
    layers.append(b);
  }
  setLayer('Offline');
})( {{this._parent.get_name()}}, {{this.payload|tojson}} );
{% endmacro %}
