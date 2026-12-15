import {paths} from './icons.js';

export const h = x => String(x ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;')
  .replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;");
export const icon = (name,size=18) => `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" fill="none">${paths[name]}</svg>`;
export const fmt = n => Number(n).toLocaleString('vi-VN',{maximumFractionDigits:1});
export const cash = n => fmt(n)+' ₫';
export const day = iso => iso.slice(0,10).split('-').reverse().join('/');
export const short = iso => day(iso).slice(0,5);
export const addDay = (iso,n) => new Date(Date.parse(iso)+n*86400000).toISOString().slice(0,10);
export function brief(n){
  const v = Math.abs(n);
  if(v>=1e9) return fmt(n/1e9)+' tỷ';
  if(v>=1e6) return fmt(n/1e6)+' tr';
  if(v>=1000) return fmt(n/1000)+' N';
  return fmt(n);
}

export function spark(values, color, id){
  const min=Math.min(...values), range=Math.max(...values)-min||1;
  const line=values.map((val,i)=>[i*94/(values.length-1),30-(val-min)/range*26].join(',')).join(' ');
  return `<svg viewBox="0 0 94 36" class="spark" aria-hidden="true">
    <defs><linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1">
    <stop stop-color="${color}" stop-opacity=".21"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient></defs>
    <polygon points="0,36 ${line} 94,36" fill="url(#${id})"/>
    <polyline points="${line}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round"/></svg>`;
}

export function plot(el, data, scenario=false){
  const all=[...data.history,...data.base.series], mark=data.history.length-1;
  const bounds=all.flatMap(x=>[x.low??x.mean,x.high??x.mean]);
  const compare=scenario && data.case;
  if(compare) bounds.push(...compare.series.map(x=>x.mean));
  const width=Math.max(260,el.clientWidth), height=245;
  const left=52,right=16,bottom=215,top=24;
  const lo=Math.min(...bounds), hi=Math.max(...bounds);
  const raw=(hi-lo||Math.abs(hi)*.1||1000000)/4;
  const power=10**Math.floor(Math.log10(raw));
  const step=[1,1.5,2,2.5,3,4,5,6,8,10].find(x=>x>=raw/power)*power;
  const min=Math.floor(lo/step)*step-(lo===hi?step:0);
  const max=Math.ceil(hi/step)*step+(lo===hi?step:0);
  const x=i=>left+i*(width-left-right)/(all.length-1);
  const y=v=>bottom-(v-min)/(max-min)*(bottom-top);
  const line=(vals,key,offset=0)=>vals.map((v,i)=>`${x(i+offset)},${y(v[key]??v.mean)}`).join(' ');
  const next=all.slice(mark);
  const series=(points,color,dash='')=>`<polyline points="${points}" fill="none" stroke="${color}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="${dash}"/>`;
  let axes='';
  for(let n=min;n<=max+step/10;n+=step){
    axes+=`<line x1="${left}" x2="${width-right}" y1="${y(n)}" y2="${y(n)}" stroke="${n===0 && min<0?'#f89585':'#e5ebf1'}" stroke-dasharray="4 4"/>
      <text x="${left-9}" text-anchor="end" y="${y(n)+4}">${brief(Math.round(n))}</text>`;
  }
  const ticks=Math.min(8,Math.max(2,Math.floor((width-60)/71)));
  for(let j=0;j<=ticks;j++){
    const i=Math.round(j*(all.length-1)/ticks);
    axes+=`<text x="${x(i)}" y="238" text-anchor="middle">${short(all[i].date)}</text>`;
  }
  el.innerHTML=`<svg width="100%" height="245" role="img" aria-label="Biến động số dư từ ${day(all[0].date)} đến ${day(all.at(-1).date)}">
    <defs><linearGradient id="actual" x1="0" x2="0" y1="0" y2="1">
    <stop stop-color="#08a582" stop-opacity=".16"/><stop offset="1" stop-color="#08a582" stop-opacity=".008"/></linearGradient></defs>
    ${axes}
    <polygon fill="url(#actual)" points="${left},${bottom} ${line(data.history,'mean')} ${x(mark)},${bottom}"/>
    <polygon fill="#e7e4ff" opacity=".85" points="${line(next,'high',mark)} ${line(next,'low',mark).split(' ').reverse().join(' ')}"/>
    ${series(line(data.history,'mean'),'#009c7c')}
    ${series(line(next,'mean',mark),'#7462e8','6 5')}
    ${compare?series(line([all[mark],...compare.series],'mean',mark),'#ef8542'):''}
    <path d="M${x(mark)} 20 V${bottom}" stroke="#90a0af" stroke-dasharray="3 4"/>
    <rect x="${x(mark)-33}" width="66" height="21" rx="6" fill="#eff3f7"/>
    <text x="${x(mark)}" text-anchor="middle" y="14" style="font-weight:600;fill:#43546c">Ngày chốt</text>
    <circle cx="${x(mark)}" cy="${y(all[mark].mean)}" r="5" fill="#00a481" stroke="#fff" stroke-width="2"/>
    <g class="hover" visibility="hidden"><path d="M0 24 V215" stroke="#53647a" stroke-dasharray="2 3"/>
    <circle r="5" fill="#172d45" stroke="white" stroke-width="2"/></g></svg><div hidden class="tip"></div>`;
  const tip=el.querySelector('.tip'), hover=el.querySelector('.hover');
  let index=mark;
  function show(i){
    index=Math.max(0,Math.min(i,all.length-1));
    const point=all[index];
    hover.setAttribute('transform',`translate(${x(index)} 0)`);
    hover.setAttribute('visibility','visible');
    hover.querySelector('circle').setAttribute('cy',y(point.mean));
    tip.hidden=false;
    tip.style.left=Math.max(0, Math.min(width-210,x(index)-100))+'px';
    tip.innerHTML=`<b>${day(point.date)}</b><br>${index<=mark?'Số dư':'Trung bình'} · ${cash(point.mean)}
      ${index>mark?`<br>P10 · ${cash(point.low)}<br>P90 · ${cash(point.high)}`:''}
      ${compare&&index>mark?`<br>Mô phỏng · ${cash(compare.series[index-mark-1].mean)}`:''}`;
  }
  el.onpointermove=e=>show(Math.round((e.clientX-el.getBoundingClientRect().left-left)/(width-left-right)*(all.length-1)));
  el.onblur=el.onpointerleave=()=>{tip.hidden=true;hover.setAttribute('visibility','hidden')};
  el.onfocus=()=>show(index);
  el.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();show(index+(e.key==='ArrowRight'?1:-1))}};
}
