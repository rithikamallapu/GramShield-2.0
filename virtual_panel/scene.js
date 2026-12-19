// Original plan view. Each leg maps physical metres to fixed schematic gate positions.
// Vehicle, buildings and transverse dimensions are enlarged for readability.
const landscape = (()=>{
  const repeat=(n,draw)=>Array.from({length:n},(_,i)=>draw(i)).join('');
  const tree=(x,y,r=1)=>'<use href="#tree" transform="translate('+x+' '+y+') scale('+r+')"/>';
  const tiles=(x,y,n)=>repeat(n,i=>'<use href="#home" x="'+(x+i*98)+'" y="'+y+'"/>');
  const grove=(x,y,n,step)=>repeat(n,i=>tree(x+step*i,y+8*Math.sin(5*i),.8+.17*Math.cos(3*i)));
  const scan=[150,750,1110].map((x,i)=>`<g transform="translate(${x} 0)">
    <path d="M-6 94V188M6 94V188" stroke="#a0fae0" stroke-width="1.8" stroke-dasharray="4 3"/>
    <rect id="beam${i}" x="-7" y="96" width="14" height="91" fill="#62e8c4" opacity=".16"/>
    <use href="#gate" y="91"/><use href="#gate" y="192"/>
    <circle cy="215" r="13" fill="#104733" stroke="white" stroke-width="2"/>
    <text y="219" text-anchor="middle" fill="white" font-size="11" font-weight="bold">0${i+1}</text></g>`).join('');
  document.getElementById('scene').innerHTML=`
  <svg viewBox="0 -56 1230 374" preserveAspectRatio="none" role="img" aria-label="Illustrative highway through fields and a village with three pairs of virtual infrared sensors">
    <defs>
      <pattern id="field" width="13" height="20" patternUnits="userSpaceOnUse" patternTransform="rotate(27)">
        <rect width="13" height="20" fill="#a6c985"/><path d="M2 0v20" stroke="#90b970" stroke-width="4"/>
      </pattern>
      <pattern id="rice" width="11" height="20" patternUnits="userSpaceOnUse" patternTransform="rotate(-27)">
        <rect width="11" height="20" fill="#cfda87"/><path d="M1 0v20" stroke="#c2cf73" stroke-width="4"/>
      </pattern>
      <pattern id="rain" width="54" height="52" patternUnits="userSpaceOnUse"><path d="M0 14l7-14M23 40l5-10M46 18l6-12" stroke="#f4ffff" stroke-width="2" opacity=".62"/></pattern>
      <g id="tree">
        <ellipse cx="4" cy="6" rx="15" ry="14" fill="#274628" opacity=".24"/>
        <path d="M-15 3Q-20-8-9-10Q-4-20 6-14Q16-14 15-4Q22 7 11 11Q6 19-3 15Q-14 18-15 3" fill="#316844"/>
        <circle cx="-3" cy="-3" r="12" fill="#508852"/><circle cx="-6" cy="-6" r="7" fill="#74a960"/><circle cx="5" cy="-6" r="5" fill="#6b9c53"/>
      </g>
      <g id="home">
        <rect x="-5" y="-6" width="82" height="64" fill="#e9dcc2" stroke="#c1b498" stroke-width="2"/>
        <rect x="8" y="7" width="64" height="45" fill="#564833" opacity=".2"/>
        <path d="M0 0H66V43H0Z" fill="#b55334" stroke="#fff5dc" stroke-width="4"/>
        <path d="M0 0h66L50 21H16Z" fill="#ec9663"/><path d="M0 0l16 21L0 43Z" fill="#db734e"/><path d="M66 0L50 21l16 22Z" fill="#923d2a"/>
        <path d="M0 0L16 21H50L66 0M16 21L0 43M50 21L66 43" stroke="#f4b285" fill="none" stroke-width="2"/>
      </g>
      <g id="gate"><rect x="-14" y="-6" width="28" height="12" rx="3" fill="#f7fff5" stroke="#314039" stroke-width="1.6"/><circle cx="-6" r="3.5" fill="#068656"/><circle cx="6" r="3.5" fill="#068656"/></g>
    </defs>
    <rect width="1230" y="-56" height="374" fill="#b7cc8d"/>
    <path d="M0-56H710V318H0Z" fill="url(#field)"/>
    <path d="M368 318L455 245H680V318Z" fill="url(#rice)"/>
    <path d="M684-56H1230V318H684Z" fill="#c9d5ab"/>
    <path d="M560 -10L596 -64M438 273L394 325" stroke="#82c0c4" stroke-width="35"/>
    <path d="M703-10H1230M701 290H1230M940-56V318" stroke="#ede1c1" stroke-width="18" fill="none"/>
    ${tiles(738,-76,5)}${grove(784,307,21,22)}
    ${grove(3,-22,14,22)}${grove(602,-16,6,23)}
    ${grove(100,295,10,25)}${grove(466,274,8,24)}
    <path d="M300 -61L348-6 358 0M290 318L312 262M0 240L275 313" stroke="#e7dfaa" stroke-width="6" fill="none"/>
    <path d="M0 0H345L275 120H0ZM0 190H400V262H0" fill="url(#field)"/>
    <path d="M355 0H710V100H280ZM300 262L365 175H640V262Z" fill="url(#rice)"/>
    <path d="M0 26L280 83 330 0M312 262L359 194M0 241L212 200" stroke="#f1e5b4" stroke-width="6" fill="none"/>
    <path d="M562-10Q478 39 495 105T435 280" stroke="#94ad71" stroke-width="54" fill="none"/>
    <path d="M562-10Q478 39 495 105T435 280" stroke="#6aa8b4" stroke-width="35" fill="none"/>
    <path d="M562-10Q478 39 495 105T435 280" stroke="#94caca" stroke-width="24" fill="none"/>
    <path d="M700 0H1230V262H701Z" fill="#c9d5ab"/>
    <path d="M707 80H1230M711 200H1230M940 0V262" stroke="#ede1c1" stroke-width="18" fill="none"/>
    ${tiles(760,6,2)}${tiles(970,6,3)}${tiles(775,216,2)}${tiles(980,215,3)}
    ${grove(8,68,6,23)}${grove(195,62,9,26)}${grove(536,56,8,25)}
    ${grove(14,221,5,24)}${grove(199,209,10,23)}${grove(517,217,9,22)}
    ${grove(717,20,3,7)}${grove(787,69,2,26)}${grove(1010,70,3,26)}${grove(1137,60,4,22)}
    ${tree(900,225)}${tree(1072,239)}${tree(1168,228)}${tree(1206,214)}
    <path d="M0 141H1230" stroke="#d4c4a0" stroke-width="102"/>
    <path d="M0 141H1230" stroke="#555e61" stroke-width="88"/>
    <path d="M0 141H1230" stroke="#3d474e" stroke-width="78"/>
    <path d="M0 103H1230M0 179H1230" stroke="#ecebdc" stroke-width="2"/>
    <path d="M0 141H711M795 141H1230" stroke="#f3f3de" stroke-width="2.5" stroke-dasharray="25 16"/>
    <path d="M454 94h82M447 188h76" stroke="#657575" stroke-width="7"/>
    <path d="M454 94h82M447 188h76" stroke="#fcfff9" stroke-width="2"/>
    <path d="M311 122h38m-10-7 10 7-10 7M596 160h-38m10-7-10 7 10 7" stroke="#eeeedd" stroke-width="3" fill="none"/>
    <path d="M772 106V177" stroke="#ecead9" stroke-dasharray="6 4" stroke-width="26"/>
    <path d="M698 105v33m-7-33v33m-7-33v33" stroke="#ecd573" stroke-width="3"/>
    <g transform="translate(654 237)"><rect x="0" y="-12" width="72" height="24" rx="2" fill="#205540" stroke="white" stroke-width="2"/><text x="36" y="4" text-anchor="middle" font-weight="700" fill="white" font-size="11">VILLAGE</text></g>
    <circle cx="718" cy="80" r="17" fill="white" stroke="#bf3627" stroke-width="4"/><text id="speedSign" x="718" y="85" text-anchor="middle" font-size="14" font-weight="800" fill="#253a36">30</text>
    <g transform="translate(205,75)"><path d="M0,2V20" stroke="#3a4540" stroke-width="4"/><path d="M0 -18L-17 11H17Z" fill="white" stroke="#c23122" stroke-width="3" stroke-linejoin="round"/><path d="M0-8V2M0 4V7" stroke="#263c35" stroke-width="3"/></g>
    <path d="M235 168H661" stroke="#f5edc9" opacity=".28" stroke-width="1.5" stroke-dasharray="3 7"/>
    <path d="M935 54V94M944 190V248" stroke="#d3c69f" stroke-width="22"/>
    ${repeat(4,i=>`<g transform="translate(${[809,913,1034,1141][i]} 255)"><rect x="-4" y="-4" width="25" height="17" fill="#2e4960" stroke="#cfdfeb"/><path d="M4-4v17M13-4v17M-4 4h25" stroke="#7699a5"/></g>`)}
    ${grove(696,293,4,18)}${tree(66,252,1.45)}${tree(234,24,1.6)}${tree(647,16,1.4)}
    <g id="weatherFX"></g>
    ${scan}
    <g id="vehicle" transform="translate(32 122)">
      <path id="lights" d="M20-9L115-18V18L20 9Z" fill="#fff2a9" opacity="0"/>
      <g id="body-car">      <rect x="-24" y="-9" width="57" height="26" rx="9" fill="#12242e" opacity=".45"/>
      <path d="M-20-13h9v26h-9zM13-13h9v26h-9Z" fill="#16202a"/>
      <path d="M-24-11Q-28-9-28-3V5Q-28 11-23 11H19Q29 10 29 4V-4Q29-11 19-11Z" fill="#f8fbff" stroke="#abb8ba"/>
      <path d="M-19-9H11L18-7V7L11 9H-19Z" fill="#132d3b"/>
      <path d="M-14-8H8L10 0 8 8H-14L-12 0Z" fill="#cfdee3"/>
      <rect x="-11" y="-7" width="17" height="14" rx="2" fill="white"/>
      <path d="M11-7l4 2V5L11 7Z" fill="#396580"/><path d="M20-10L22-5M20 10L22 5" stroke="#fff5bb" stroke-width="3"/>
</g>
      <g id="body-bus">
        <rect x="-44" y="-13" width="96" height="31" rx="5" fill="#152531" opacity=".53"/>
        <rect x="-47" y="-15" width="94" height="30" rx="5" fill="#f7b62c" stroke="#ffe8ae" stroke-width="1.5"/>
        <path d="M-42-12H34M-42 12H34" stroke="#163848" stroke-width="4" stroke-dasharray="8 2"/>
        <rect x="-40" y="-9" width="73" height="18" rx="3" fill="#ffe09a"/>
        <path d="M36-13Q45-13 44-6V6Q45 13 36 13Z" fill="#193844"/>
        ${repeat(3,i=>`<rect x="${-32+i*23}" y="-5" width="13" height="10" rx="2" fill="#d29323" stroke="#fff0b9"/>`)}
      </g>
      <g id="body-truck_loaded">
        <path d="M-43 -11H46V19H-43Z" opacity=".45" fill="#101e29"/>
        <path d="M-38-16h23v32h-23zM25-16h11v32H25z" fill="#15202a"/>
        <path d="M-46-14H15V14H-46Z" fill="#b8582a" stroke="#ffdfbe" stroke-width="2"/>
        <path d="M-42 0H13" stroke="#e38044" stroke-width="24" stroke-dasharray="4 2"/>
        <rect x="18" y="-14" width="26" height="28" rx="4" fill="#12989f" stroke="white" stroke-width="2"/>
        <path d="M34 -12H40V12H34ZM18-8H24V8H18Z" fill="#153645"/>
      </g>
      <g id="body-tractor">
        <path d="M-31 -18h23v36h-23zM15-15h14v30H15z" fill="#121b21"/>
        <path d="M-30 -13h21M-30 13h21M16-11h13M16 11h13" stroke="#50575a" stroke-width="7" stroke-dasharray="2 3"/>
        <path d="M-27-10H-2V-7H30V7H-2V10H-27Z" fill="#da3427" stroke="#fedec5"/>
        <path d="M-5-9V9M24-6V6" stroke="#182a31" stroke-width="5"/>
        <rect x="-26" y="-10" width="17" height="20" rx="2" fill="#ffdf9a"/>
        <circle cx="8" cy="-6" r="3" fill="#101a22"/>
      </g>
      <g id="body-two_wheeler">
        <path d="M-21 0H21M10-10V10" stroke="#111920" stroke-width="6"/>
        <rect x="-15" y="-5" width="30" height="10" rx="4" fill="#df492a" stroke="white"/>
        <path d="M9 -9L-4-6V6L9 9" stroke="#ff9a23" stroke-width="5" fill="none"/>
        <circle cx="1" r="6" fill="#fff" stroke="#182931" stroke-width="1.6"/><path d="M4-4V4" stroke="#143647" stroke-width="3"/>
      </g>
      <path id="brakes" d="M-26-9v6m0 6v6" stroke="#cf492e" stroke-width="3"/>
    </g>
  </svg>`;
  const fx=document.getElementById('weatherFX');
  const vehicle=document.getElementById('vehicle');
  return {
    set(weather,target,kind){
      const sizes={car:27,truck_loaded:46,bus:47,two_wheeler:18,tractor:31};
      for(const name in sizes)document.getElementById('body-'+name).style.display=name===kind?'':'none';
      document.getElementById('brakes').setAttribute('transform','translate('+(26-sizes[kind])+' 0) scale(1 '+(kind==='two_wheeler'?.45:1)+')');
      document.getElementById('lights').setAttribute('transform','translate('+(sizes[kind]-21)+' 0)');
      document.getElementById('speedSign').textContent=target;
      document.getElementById('lights').setAttribute('opacity',weather==='Night'?'.57':'0');
      fx.innerHTML=({Dry:'',Night:'<rect width="1230" y="-56" height="374" fill="#0a1c36" opacity=".64"/>',
        Wet:'<rect width="1230" y="-56" height="374" fill="#1a3c59" opacity=".26"/><rect width="1230" y="-56" height="374" fill="url(#rain)"/>',
        Fog:'<rect width="1230" y="-56" height="374" fill="#f8ffff" opacity=".62"/>'})[weather];
    },
    position(x,braking){
      vehicle.setAttribute('transform','translate('+x+' 122)');
      document.getElementById('brakes').setAttribute('stroke',braking?'#ff180b':'#cf492e');
    }
  };
})();
