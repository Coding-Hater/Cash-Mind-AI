import {h,icon as I,day,short,cash,fmt,brief,addDay,spark,plot} from './view.js';

const $ = sel => document.querySelector(sel);
const root=$('#app'), dialog=$('#modal');
const pages={
  home:['LayoutDashboard','Tổng quan','Tổng quan tài chính'],
  ledger:['ArrowLeftRight','Sổ giao dịch','Sổ giao dịch'],
  forecast:['ChartSpline','Dự báo dòng tiền','Dự báo dòng tiền'],
  simulator:['SlidersHorizontal','Mô phỏng','Mô phỏng kịch bản'],
  assistant:['Sparkles','Trợ lý AI','Trợ lý CashMind'],
  model:['BrainCircuit','Mô hình AI','Đánh giá mô hình'],
};
let page='home',account,rows=[],data,days=30,filter='all',query='',idx=0,chat=[],seq=0,timer,notice;
let plan={cost:30000000,spend_day:5,haircut:0,shift:0};
const logo=`<div class="logo"><img src="/static/mark.svg" alt="">CashMind <small>AI</small></div>`;
const btn=(key,label,icon='',cls='')=>`<button type="button" class="${cls}" data-act="${key}">${icon?I(icon):''}${label}</button>`;
const move=(to,label)=>btn('go:'+to,label+I('ArrowRight',15),'','link');
const empty=msg=>`<div class="empty">${I('ClipboardList',26)}${msg}</div>`;
const upcoming=()=>data.upcoming;
const overdue=()=>upcoming().filter(r=>r.kind==='in'&&r.overdue);
const tag=(label,style='')=>`<span class="tag ${style}">${label}</span>`;
const percent=n=>fmt(n)+'%';
const size=12;
function toast(message){
  const box=$('#toast'); box.hidden=false;box.textContent=message;
  clearTimeout(notice); notice=setTimeout(()=>box.hidden=true,4000);
}
function problem(e){
  if(e.status===401&&account){account=null;login();return}
  const el=dialog.open && $('#formError');
  if(el)el.textContent=e.message;
  else toast(e.message);
}
async function api(path,body,method=body===undefined?'GET':'POST'){
  const headers={'Content-Type':'application/json'};
  if(account)headers['If-Match']=String(account.revision);
  const res=await fetch('/api/'+path,{method,headers,body:JSON.stringify(body)});
  const result=await res.json().catch(()=>({}));
  if(!res.ok)throw Object.assign(new Error(result.detail||'Không thể kết nối với máy chủ.'),{status:res.status});
  return result;
}
async function load(){
  const state=await api('state');
  account=state.account; rows=state.rows;
  await refresh();
}
async function refresh(partial=false){
  const request=++seq;
  const forecast=await api('forecast',{days,...(page==='simulator'?plan:{})});
  if(request!==seq)return;
  if(forecast.revision!==account.revision)return load();
  data=forecast;
  if(partial && $('#comparison')){
    $('#comparison').innerHTML=comparison();
    $('#scenarioChart').innerHTML=chart(true); draw();
  }else render();
}
async function begin(){
  try {await load()}
  catch(e){
    if(e.status===401){
      if(localStorage.getItem('cm-logged-out'))login();
      else {await api('demo',{});await load()}
    }else throw e;
  }
}
function switchTo(name){
  page=name;idx=0;filter='all';query='';
  clearTimeout(timer);window.scrollTo(0,0);
  if(page==='simulator')refresh().catch(problem);
  else {seq++;render()}
}
function nav(name){
  const [icon,label]=pages[name];
  return btn('go:'+name,label,icon,page===name?'active':'');
}
function render(){
  const alerts=overdue().length;
  const subtitle={
    home:`Số liệu đến ngày ${day(account.date)} · Đơn vị VND`,
    ledger:'Quản lý hóa đơn, khoản phải thu và lịch thanh toán.',
    forecast:'Theo dõi số dư cuối ngày dựa trên các khoản đã ghi sổ.',
    simulator:'So sánh phương án mới với kế hoạch hiện tại, giữ nguyên sổ giao dịch.',
    assistant:'Tra cứu dữ liệu và thử kịch bản bằng tiếng Việt.',
    model:'So sánh các dự báo trên những hóa đơn xuất sau mốc huấn luyện.'
  };
  root.innerHTML=`<div class="shade" data-act="menu"></div><aside>
    ${logo}
    <div class="company"><i>${I('Building2')}</i><div><b>${h(account.name)}</b>
      <small>${account.demo?'Không gian dùng thử':'Không gian cá nhân'}</small></div></div>
    <nav><small>QUẢN LÝ</small>${nav('home')}${nav('ledger')}${nav('forecast')}${nav('simulator')}
      <small>PHÂN TÍCH AI</small>${nav('assistant')}${nav('model')}</nav>
    <div class="foot">
      ${btn('help','Hướng dẫn','CircleHelp')}
      <div class="profile"><i>${I('UserRound',20)}</i>
        <div><b>${account.demo?'Khách dùng thử':'Quản trị viên'}</b>
        ${btn(account.demo?'signin':'logout',account.demo?'Đăng nhập':'Đăng xuất','','link')}</div>
        <button class="icon" aria-label="Tài khoản" data-act="${account.demo?'signin':'logout'}">${I('LogOut')}</button>
      </div>
    </div>
  </aside>
  <main>
    <header><div class="row">
      <button aria-label="Menu" class="icon" data-act="menu">${I('PanelLeft',19)}</button>
      <span class="crumb">CashMind AI ${I('ChevronRight',14)}</span><b>${pages[page][1]}</b></div>
      <div class="row">
        ${account.demo?btn('demoInfo','Dữ liệu mẫu','Database','sample'):''}
        <button class="icon bell" data-act="alerts" aria-label="Cảnh báo">${I('Bell',20)}${alerts||data.base.risk>0?'<em></em>':''}</button>
      </div>
    </header>
    <div class="content"><div class="heading">
      <div><h1>${pages[page][2]}</h1><p>${subtitle[page]}</p></div>
      <div class="row actions">${['home','ledger'].includes(page)?
      (page==='ledger'?'<a class="button" href="/api/export">'+I('Download')+'Xuất CSV</a>':'')+
        btn('import','Nhập CSV','Upload')+btn('add','Thêm giao dịch','Plus','primary'):
        page==='model'?tag(data.model.algorithm,'purple'):periods()}</div>
    </div>
    ${({home,ledger,forecast:forecastPage,simulator,model,assistant})[page]()}
    </div>
  </main>`;
  root.classList.remove('opened');
  draw();
  if(page==='ledger')fillTable();
  if(page==='assistant')$('#messages').scrollTop=$('#messages').scrollHeight;
}
function periods(){
  return `<div class="segments">${[7,30,90].map(n=>btn('days:'+n,n+' ngày','',n===days?'on':'')).join('')}</div>`;
}
function chart(scenario=false){
  return `<div class="blockhead"><h2>${scenario?'Số dư theo kịch bản':'Biến động dòng tiền'}</h2>${page==='home'?periods():''}</div>
  <div class="legend"><span><i></i>Thực tế</span><span><i></i>Dự báo</span>
  <span><i></i>Khoảng P10–P90</span>${scenario?'<span><i></i>Mô phỏng</span>':''}</div>
  <div class="plot" tabindex="0" aria-label="Dùng phím trái, phải để xem số dư mỗi ngày"></div>`;
}
function draw(){const el=$('.plot');if(el)plot(el,data,page==='simulator')}
let redraw;
window.addEventListener('resize',()=>{clearTimeout(redraw);redraw=setTimeout(draw,120)});
function kpis(){
  const b=data.base;
  const cards=[
    ['Số dư hiện tại','Wallet',account.balance,'Đến '+short(account.date),'#039b7d',data.history.map(x=>x.mean)],
    ['Dự kiến thu','ArrowDownLeft',b.incoming,days+' ngày tới','#397ade',b.series.map(x=>x.incoming)],
    ['Dự kiến chi','ArrowUpRight',b.outgoing,days+' ngày tới','#ec8144',b.series.map(x=>x.outgoing)],
    ['Số dư cuối kỳ','Landmark',b.end,'Ngày '+short(b.series.at(-1).date),'#7865dc',b.series.map(x=>x.mean)]
  ];
  return `<section class="kpis">${cards.map(([label,icon,value,hint,color,points],j)=>`<article style="--accent:${color}">
    <div class="kpiLabel"><i>${I(icon,18)}</i>${label}${j===0?'<button class="icon" data-act="balance" aria-label="Chỉnh số dư">'+I('PencilLine',14)+'</button>':''}</div>
    <strong title="${cash(value)}">${Math.abs(value)>=1e10?brief(value):fmt(value)} <small>₫</small></strong>
    <div class="under"><span>${hint}</span>${spark(points,color,'spark'+j)}</div>
    </article>`).join('')}</section>`;
}
function risk(){
  const b=data.base,r=b.risk;
  const color=r<10?'#00a580':r<40?'#ef9a39':'#e85e64';
  return `<article class="risk"><div class="blockhead"><h2>Rủi ro thiếu tiền</h2>
    <button class="icon" data-act="risk" aria-label="Cách tính rủi ro">${I('Info',17)}</button></div>
    <div class="gauge"><svg viewBox="0 0 216 119" aria-hidden="true">
      <path d="M15 106 A93 93 0 0 1 201 106" stroke="#eaf0f3" stroke-width="15" stroke-linecap="round" fill="none"/>
      <path d="M15 106 A93 93 0 0 1 201 106" pathLength="100" stroke="${color}" stroke-width="15" stroke-linecap="round" stroke-dasharray="${r} 101" fill="none" opacity="${r>0?1:0}"/>
      </svg><div><strong>${percent(r)}</strong><b style="color:${color}">${r<10?'Thấp':r<40?'Trung bình':'Cao'}</b></div></div>
    <div class="row spread"><span>Số dư đáy dự kiến</span><b>${cash(b.minimum)}</b></div>
    <div class="row spread"><span>Ngày chạm đáy</span><b>${day(b.low_date)}</b></div>
    ${btn('go:simulator','Thử mô phỏng','SlidersHorizontal','soft wide')}</article>`;
}
function noticeText(){
  if(!data.model.history||data.model.history<40)return 'Dưới 40 hóa đơn đã thu. Hệ thống tạm tính theo ngày đến hạn, khoản thu quá hạn được dời thêm 7 ngày.';
  const count=upcoming().filter(x=>x.fallback).length;
  if(count)return `${count} khoản thu thiếu dữ liệu dự báo có điều kiện. Xem giả định trong mục Dự báo dòng tiền.`;
  return '';
}
function home(){
  return `${kpis()}<section class="grid"><article>${chart()}</article>${risk()}</section>
  ${noticeText()?'<p class="warning">'+noticeText()+'</p>':''}
  <section class="grid lower"><article>
    <div class="blockhead"><h2>Công nợ quá hạn ${tag(overdue().length,'red')}</h2>${move('overdue','Xem tất cả')}</div>
    ${miniList(overdue().slice(0,4),true)}</article>
  <article><div class="blockhead"><h2>Khoản chi sắp tới</h2>${move('expenses','Xem tất cả')}</div>
    ${miniList(upcoming().filter(x=>x.kind==='out').slice(0,4),false)}</article></section>`;
}
function miniList(items,income){
  if(!items.length)return empty('Chưa có khoản nào.');
  return items.map((x,i)=>`<button class="entry" data-act="view:${x.id}">
    <i class="avatar c${i%4}">${income?h(x.party.split(/\s+/).slice(0,2).map(k=>k[0]).join('').toUpperCase()):I('CalendarDays',17)}</i>
    <span><b>${h(x.party)}</b><small>${h(x.category)} · ${short(x.due)}</small></span>
    ${income?tag('Trễ '+Math.round((Date.parse(account.date)-Date.parse(x.due))/86400000)+' ngày','red'):''}
    <b>${income?cash(x.amount):brief(x.amount)+' ₫'}</b>${I('ChevronRight',15)}</button>`).join('');
}
function ledger(){
  return `<article class="ledger">
    <div class="tools"><label class="search">${I('Search')}<input id="search" placeholder="Tìm đối tác, danh mục…" value="${h(query)}"></label>
    <select id="status" aria-label="Lọc giao dịch">${Object.entries({all:'Tất cả giao dịch',open:'Chưa thanh toán',overdue:'Thu quá hạn',expenses:'Chi chưa trả',paid:'Đã thanh toán',unusual:'Thu bất thường'}).map(([key,name])=>`<option value="${key}" ${key===filter?'selected':''}>${name}</option>`).join('')}</select>
    ${btn('balance','Số dư '+cash(account.balance),'PencilLine','link')}</div>
    <div id="table"></div></article>`;
}
function table(headers,body){
  return `<div class="scroll"><table><thead><tr>${headers.map(s=>'<th>'+s+'</th>').join('')}</tr></thead><tbody>${body}</tbody></table></div>`;
}
function fillTable(){
  const rare=new Set(upcoming().filter(r=>r.unusual).map(r=>r.id));
  const subset=rows.filter(r=>{
    const ok={all:true,open:!r.paid,overdue:!r.paid&&r.kind==='in'&&r.due<account.date,
      expenses:!r.paid&&r.kind==='out',paid:!!r.paid,unusual:rare.has(r.id)};
    return ok[filter]&&(r.party+' '+r.category).toLowerCase().includes(query.trim().toLowerCase());
  }).sort((a,b)=>Number(!!a.paid)-Number(!!b.paid)||(a.paid?b.paid.localeCompare(a.paid):a.due.localeCompare(b.due)));
  const part=subset.slice(idx*size,(idx+1)*size);
  $('#table').innerHTML=(part.length?table(['Đối tác','Danh mục','Đến hạn','Số tiền','Trạng thái',''],part.map(r=>`<tr>
    <td><b>${h(r.party)}</b> ${rare.has(r.id)?tag('Bất thường','orange'):''}</td>
    <td>${h(r.category)}</td><td>${day(r.due)}</td>
    <td class="${r.kind==='in'?'plus':'minus'}">${r.kind==='in'?'+':'−'}${cash(r.amount)}</td>
    <td>${r.paid?tag('Đã trả','green'):r.due<account.date?tag('Quá hạn','red'):tag('Đang mở','purple')}</td>
    <td>${btn('view:'+r.id,'Chi tiết','ChevronRight','link')}</td></tr>`).join('')):empty('Không có giao dịch phù hợp.'))+
    `<div class="pager"><span>${fmt(subset.length)} giao dịch · Trang ${idx+1}/${Math.max(1,Math.ceil(subset.length/size))}</span>
    <button data-act="prev" ${idx===0?'disabled':''}>${I('ChevronLeft',16)}Trước</button>
    <button data-act="next" ${(idx+1)*size>=subset.length?'disabled':''}>Sau${I('ChevronRight',16)}</button></div>`;
}
function forecastPage(){
  return `<article>${chart()}<p class="note">${data.model.algorithm} · ${fmt(data.base.paths)} lần mô phỏng. Khoảng màu tím chứa 80% giá trị giữa phân phối số dư mỗi ngày. Không bao gồm hợp đồng chưa nhập.</p></article>
    ${noticeText()?'<p class="warning">'+noticeText()+'</p>':''}
    <article><div class="blockhead"><h2>Dự báo theo ngày</h2>${btn('download','Tải CSV','Download','link')}</div>
    ${table(['Ngày','Tiền vào','Tiền ra','P10','Trung bình','P90','Tỷ lệ âm'],data.base.series.map(x=>`<tr><td>${day(x.date)}</td><td>${cash(x.incoming)}</td><td>${cash(x.outgoing)}</td><td>${cash(x.low)}</td><td><b>${cash(x.mean)}</b></td><td>${cash(x.high)}</td><td>${percent(x.negative)}</td></tr>`).join(''))}</article>
    <article><h2>Hóa đơn đang chờ thu</h2><p class="note">Nếu không còn ngày phù hợp trong phân phối đã học, tạm dùng ngày muộn hơn giữa hạn trả và ngày chốt cộng 7 ngày. “Theo hạn” dùng cho sổ có ít lịch sử.</p>
    ${table(['Đối tác','Đến hạn','Dự kiến thu','Số tiền','Xác suất trễ','Cơ sở'],upcoming().filter(r=>r.kind==='in').map(r=>`<tr>
      <td>${h(r.party)}</td><td>${day(r.due)}</td><td>${day(r.expected)}</td><td>${cash(r.amount)}</td>
      <td>${r.overdue?'Đã quá hạn':r.fallback?'—':percent(r.late)}</td><td>${r.fallback?(r.overdue?'Giả định':'Theo hạn'):'Random Forest'}</td></tr>`).join(''))}</article>`;
}
function comparison(){
  const b=data.base,c=data.case||b;
  const timing=c.timing;
  const dateChoice=timing && timing.risk<c.risk ?
    btn('best:'+timing.day,'Thử chi ngày '+short(addDay(account.date,timing.day))+' · rủi ro '+percent(timing.risk),'CalendarDays','soft wide'):'';
  return `<div class="blockhead"><h2>Tác động đến dòng tiền</h2>${tag('Trong '+days+' ngày','purple')}</div>
    ${table(['Chỉ số','Kế hoạch gốc','Mô phỏng'],[
      ['Rủi ro thiếu tiền',percent(b.risk),percent(c.risk)],
      ['Số dư đáy dự kiến',cash(b.minimum),cash(c.minimum)],
      ['Ngày chạm đáy',day(b.low_date),day(c.low_date)],
      ['Dự kiến thu',cash(b.incoming),cash(c.incoming)],
      ['Dự kiến chi',cash(b.outgoing),cash(c.outgoing)],
      ['Số dư cuối kỳ',cash(b.end),cash(c.end)]
    ].map(([label,first,last])=>`<tr><td>${label}</td><td>${first}</td><td><b>${last}</b></td></tr>`).join(''))}
    <div class="callout">${I('Info')}<div>Rủi ro thiếu tiền ${c.risk===b.risk?'không đổi':'tăng '+fmt(c.risk-b.risk)+' điểm phần trăm'}. Số dư cuối kỳ thay đổi ${cash(c.end-b.end)}.</div></div>
    ${dateChoice}`;
}
function scenarioLabel(key){
  return ({cost:cash(plan.cost),spend_day:day(addDay(account.date,plan.spend_day)),haircut:percent(plan.haircut),shift:plan.shift+' ngày'})[key];
}
function simulator(){
  return `<section class="sim">
    <article><div class="blockhead"><h2>Giả định</h2>${btn('reset','Đặt lại','RotateCcw','link')}</div>
    ${[['cost','Chi thêm',0,500000000,1000000],['spend_day','Ngày chi',1,days,1],['haircut','Giảm tiền thu',0,100,1],['shift','Khách trả chậm thêm',0,30,1]].map(([key,title,min,max,step])=>`<label class="slider"><span>${title}<b id="label-${key}">${scenarioLabel(key)}</b></span>
      <input type="range" data-plan="${key}" min="${min}" max="${max}" step="${step}" value="${plan[key]}"></label>`).join('')}
    <p class="note">Các thay đổi áp dụng cho toàn bộ khoản thu đang mở. Ngày chi tính từ ngày chốt sổ. So sánh mọi ngày và hiển thị ngày đầu tiên có rủi ro thấp nhất nếu tốt hơn ngày đã chọn. Chưa tính chi phí trì hoãn.</p></article>
    <article id="comparison">${comparison()}</article>
    </section><article id="scenarioChart">${chart(true)}</article>`;
}
function model(){
  const m=data.model,ev=m.evaluation;
  return `<article><div class="blockhead"><h2>Kiểm thử theo thời gian</h2>${tag(fmt(m.history)+' hóa đơn đã thu','green')}</div>
    ${ev?`<p class="note">Chia tại ${day(ev.split)} · ${fmt(ev.train)} hóa đơn huấn luyện · ${fmt(ev.test)} hóa đơn kiểm thử</p>
    ${table(['Phương pháp','MAE (ngày) ↓','RMSE (ngày) ↓','F1 trễ hạn ↑','Brier ↓'],ev.scores.map(x=>`<tr><td><b>${x.name}</b></td><td>${x.mae}</td><td>${x.rmse}</td><td>${x.f1}</td><td>${x.brier}</td></tr>`).join(''))}`:
    empty('Chưa đủ lịch sử để chia tập huấn luyện và kiểm thử theo thời gian.')}
    <p class="note">MAE và RMSE đo sai số ngày trả. F1 đo phát hiện trả trễ ở ngưỡng 50%. Brier đo sai số xác suất. Chỉ đánh giá hóa đơn đã thu, đến hạn cách ngày chốt ít nhất 45 ngày. Kết quả có thể thiên lệch khi còn nợ dài hạn.</p>
    ${account.demo?'<p class="warning">Toàn bộ kết quả trên dữ liệu giả lập. Chưa kiểm chứng trên doanh nghiệp thực tế.</p>':''}</article>
    <div class="grid"><article><h2>Mức quan trọng của đặc trưng</h2>
    ${m.importance.map(([name,v])=>`<div class="bar"><span>${name}</span><div><i style="width:${v*100}%"></i></div><b>${percent(v*100)}</b></div>`).join('')||empty('Cần ít nhất 40 khoản thu đã trả.')}
    <p class="note">Độ giảm độ bất thuần trung bình trong Random Forest, không thể hiện quan hệ nhân quả.</p></article>
    <article><h2>Khoản thu bất thường</h2><p class="note">Isolation Forest gắn cờ hóa đơn khác biệt về giá trị và kỳ hạn. Cần đối chiếu lại chứng từ.</p>
    <strong class="big">${m.history>=40?upcoming().filter(x=>x.unusual).length:'—'}</strong>
    ${move('unusual','Kiểm tra giao dịch')}</article></div>`;
}
function assistant(){
  const prompts=['Khoản thu nào đã quá hạn?','Có đủ tiền trả lương không?','Nếu chi 50 triệu ngày mai thì sao?','Khi nào số dư thấp nhất?'];
  return `<article class="chat"><div class="welcome"><i>${I('Sparkles',25)}</i><h2>Hỏi về dòng tiền của bạn</h2>
    <p class="note">Trợ lý dùng mẫu câu tiếng Việt và kết quả mô hình tại máy. Kỳ đang chọn là ${days} ngày.</p></div>
    <div class="prompts">${prompts.map((p,i)=>btn('prompt:'+i,p,'','')).join('')}</div>
    <div id="messages">${chat.map(([role,text])=>`<p class="${role}">${h(text)}</p>`).join('')}</div>
    <form id="ask"><input name="text" maxlength="500" required aria-label="Câu hỏi" placeholder="Nhập câu hỏi về số dư, công nợ hoặc khoản chi…"><button class="primary">${I('Send')} Gửi</button></form></article>`;
}
async function ask(text){
  if(!text.trim())return;
  chat.push(['me',text]);render();
  const target=chat;
  const result=await api('ask',{text,days});
  target.push(['bot',result.reply]);
  if(target===chat&&page==='assistant')render();
}
function popup(title,body){
  dialog.innerHTML=`<div class="blockhead"><h2>${h(title)}</h2>
    <button class="icon" data-act="close" aria-label="Đóng">${I('X')}</button></div>
    ${body}<div id="formError" role="alert"></div>`;
  if(!dialog.open)dialog.showModal();
}
const field=(label,name,type='text',attrs='')=>`<label>${label}<input name="${name}" type="${type}" required ${attrs}></label>`;
const submit=text=>`<button type="submit" class="primary wide">${text}</button>`;
function login(register=false){
  dialog.close();
  root.classList.remove('opened');
  root.innerHTML=`<div class="login"><article>${logo}<h1>${register?'Tạo sổ doanh nghiệp':'Đăng nhập'}</h1>
    <form id="${register?'register':'login'}" class="fields">
      ${register?field('Tên doanh nghiệp','name','text','maxlength="90"')+field('Số dư hiện tại (VND)','balance','number','value="0"'):''}
      ${field('Địa chỉ email','email','email','autocomplete="username"')}
      ${field('Mật khẩu · ít nhất 10 ký tự','password','password','minlength="10" maxlength="128"')}
      ${submit(register?'Tạo tài khoản':'Đăng nhập')}
    </form>
    ${btn(register?'signin':'signup',register?'Đã có tài khoản? Đăng nhập':'Tạo tài khoản mới','','link wide')}
    ${btn('demo','Dùng thử với dữ liệu mẫu','Database','soft wide')}
    </article></div>`;
}
function detail(id){
  const r=rows.find(x=>x.id===Number(id));
  const receipt=r.kind==='in';
  const forecast=upcoming().find(x=>x.id===r.id);
  popup(r.party,`<strong class="big ${receipt?'plus':'minus'}">${receipt?'+':'−'}${cash(r.amount)}</strong>
    ${[['Danh mục',h(r.category)],['Ngày lập',day(r.issued)],['Ngày đến hạn',day(r.due)],
      ['Thanh toán',r.paid?day(r.paid):'Đang mở'],
      ...(forecast?[[forecast.fallback?'Ngày giả định':'Dự kiến',day(forecast.expected)]]:[])].map(([k,v])=>`<div class="row spread"><span>${k}</span><b>${v}</b></div>`).join('')}
    <p class="note">Xác nhận thanh toán sẽ cập nhật số dư tại ngày chốt. Xóa bản ghi chỉ sửa sổ, không hoàn tác số dư.</p>
    ${r.paid?'':btn('pay:'+id,'Xác nhận đã '+(receipt?'thu':'chi'),'CircleCheck','wide primary')}
    ${btn('remove:'+id,'Xóa bản ghi','Trash2','wide danger') }`);
}
function download(){
  const lines=['date,incoming,outgoing,mean,p10,p90,negative_pct',...data.base.series.map(x=>
    [x.date,x.incoming,x.outgoing,x.mean,x.low,x.high,x.negative].join(','))];
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([lines.join('\n')],{type:'text/csv'}));
  a.download='cashmind-'+days+'-ngay.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
}
async function changed(message){
  dialog.close();idx=0;chat=[];await load();toast(message);
}
async function action(el){
  const [key,arg]=el.dataset.act.split(':');
  switch(key){
    case 'menu':root.classList.toggle(innerWidth<=960?'opened':'collapsed');draw();break;
    case 'go':
      dialog.close();
      if(['expenses','overdue','unusual'].includes(arg)){filter=arg;query='';idx=0;page='ledger';render();window.scrollTo(0,0)}
      else switchTo(arg);
      break;
    case 'days':
      days=Number(arg);plan.spend_day=Math.min(plan.spend_day,days);
      chat=[];await refresh();break;
    case 'prev':idx--;fillTable();break;
    case 'next':idx++;fillTable();break;
    case 'download':download();break;
    case 'best':plan.spend_day=Number(arg);await refresh();break;
    case 'reset':plan={cost:0,spend_day:1,shift:0,haircut:0};await refresh();break;
    case 'prompt':await ask(el.textContent);break;
    case 'close':dialog.close();break;
    case 'signin':login();break;
    case 'signup':login(true);break;
    case 'logout':
      await api('logout',{});account=null;chat=[];rows=[];data=null;localStorage.setItem('cm-logged-out','1');login();break;
    case 'demo':
      await api('demo',{});localStorage.removeItem('cm-logged-out');dialog.close();chat=[];page='home';await load();break;
    case 'view':detail(arg);break;
    case 'pay':
      await api('ledger/'+arg+'/pay',{});await changed('Đã cập nhật số dư và dự báo.');break;
    case 'remove':
      popup('Xóa giao dịch?',`<p>Xóa bản ghi này khỏi sổ sẽ giữ nguyên số dư hiện tại.</p>${btn('delete:'+arg,'Xác nhận xóa','Trash2','wide danger')}`);break;
    case 'delete':
      await api('ledger/'+arg,{},'DELETE');await changed('Đã xóa bản ghi.');break;
    case 'balance':
      popup('Đối chiếu số dư',`<form id="balance" class="fields">${field('Số dư thực tế tại '+day(account.date)+' (VND)','balance','number','value="'+account.balance+'"')}
        <p class="note">Số dư này đã bao gồm mọi giao dịch đã thanh toán.</p>${submit('Lưu số dư')}</form>`);break;
    case 'add':
      popup('Thêm giao dịch',`<form id="add" class="fields">
        <label>Loại giao dịch<select name="kind"><option value="in">Khoản thu</option><option value="out">Khoản chi</option></select></label>
        ${field('Đối tác / nội dung','party','text','maxlength="90"')+field('Danh mục','category','text','maxlength="90"')+field('Số tiền (VND)','amount','number','min="1" max="1000000000000"')}
        <div class="pair">${field('Ngày lập','issued','date',`max="${account.date}" value="${account.date}"`)}
        ${field('Ngày đến hạn','due','date',`value="${addDay(account.date,7)}"`)}</div>
        <p class="note">Thêm khoản đang mở. Sau khi thực thu hoặc thực chi, chọn giao dịch để xác nhận thanh toán.</p>
        ${submit('Thêm vào sổ')}</form>`);break;
    case 'import':
      popup('Nhập sổ giao dịch',`<form id="import" class="fields">
        <p>Chọn CSV UTF-8 theo mẫu. Dòng mới sẽ được thêm vào cuối sổ. Nhập lại cùng tệp sẽ tạo bản trùng.</p>
        <a class="button" href="/static/mau.csv" download>${I('Download')} Tải mẫu CSV</a>
        <label>Tệp CSV<input name="file" type="file" accept=".csv,text/csv" required></label>
        <p class="note">Dùng in cho thu, out cho chi. Ngày theo YYYY-MM-DD. Để trống paid nếu chưa thanh toán. Nhập lịch sử giữ nguyên số dư đã đối chiếu.</p>
        ${submit('Nhập dữ liệu')}</form>`);break;
    case 'risk':
      popup('Rủi ro thiếu tiền',`<p>Tỷ lệ trong ${fmt(data.base.paths)} lần mô phỏng có ít nhất một ngày kết thúc với số dư âm trong ${days} ngày tới.</p>
        <p>Thấp dưới 10%, trung bình từ 10% đến dưới 40%, cao từ 40%. Đây là các ngưỡng minh họa. Mô hình chỉ thay đổi thời điểm thu, không tính mất khả năng thu nợ.</p>
        <p>Số dư đáy là điểm thấp nhất trên đường trung bình. Một số kịch bản vẫn có thể âm khi đường này dương.</p>`);break;
    case 'alerts':
      popup('Cảnh báo dòng tiền',`<p>${overdue().length} khoản phải thu đã quá hạn. Tổng giá trị ${cash(overdue().reduce((v,x)=>v+x.amount,0))}.</p>
        ${move('overdue','Xem công nợ')}<p>${percent(data.base.risk)} kịch bản có số dư âm trong ${days} ngày tới.</p>${move('simulator','Thử mô phỏng')}`);break;
    case 'demoInfo':
      popup('Không gian dùng thử',`<p>Hóa đơn và đối tác đều được tạo giả lập tại ngày 15/12/2026. Thay đổi chỉ thuộc phiên thử của bạn. Đăng nhập sẽ kết thúc phiên thử.</p>
        ${btn('signup','Tạo sổ riêng','Plus','primary wide')}${btn('resetDemo','Khôi phục dữ liệu mẫu','RotateCcw','wide')}`);break;
    case 'resetDemo':popup('Khôi phục dữ liệu mẫu?',`<p>Mọi thay đổi trong phiên thử này sẽ mất.</p>${btn('demo','Khôi phục','','wide danger')}`);break;
    case 'help':
      popup('Bắt đầu với CashMind',`<p>1. Kiểm tra số dư tại ngày chốt. Với sổ mới, nhập lịch sử bằng CSV. Số dư phải gồm các khoản đã thanh toán.</p>
        <p>2. Thêm các khoản chờ thu và chi. Chọn giao dịch trong sổ để ghi nhận thanh toán.</p>
        <p>3. Xem dự báo 7, 30 hoặc 90 ngày. Thử thay đổi khoản đầu tư trong Mô phỏng và tra cứu bằng Trợ lý AI.</p>
        <p class="note">Dự báo chỉ bao gồm giao dịch đã nhập. Hãy kiểm chứng các giả định trước khi ra quyết định.</p>${move('model','Xem cách đánh giá mô hình')}`);break;
  }
}
document.addEventListener('click',e=>{
  const el=e.target.closest('[data-act]');
  if(!el||el.disabled)return;
  el.disabled=true;action(el).catch(problem).finally(()=>el.disabled=false);
});
document.addEventListener('input',e=>{
  const el=e.target;
  if(el.id==='search'){query=el.value;idx=0;fillTable()}
  if(el.id==='status'){filter=el.value;idx=0;fillTable()}
  if(el.dataset.plan){
    const key=el.dataset.plan;plan[key]=Number(el.value);
    $('#label-'+key).textContent=scenarioLabel(key);
    ++seq;clearTimeout(timer);timer=setTimeout(()=>refresh(true).catch(problem),170);
  }
});
async function submitForm(form){
  const payload=Object.fromEntries(new FormData(form));
  switch(form.id){
    case 'ask':await ask(payload.text);break;
    case 'register':case 'login':
      await api(form.id,payload);localStorage.removeItem('cm-logged-out');
      chat=[];page='home';await load();break;
    case 'balance':await api('balance',payload,'PUT');await changed('Đã cập nhật số dư.');break;
    case 'add':await api('ledger',payload);await changed('Đã thêm giao dịch.');break;
    case 'import':
      if(payload.file.size>1500000)throw new Error('Dung lượng tối đa 1,5 MB.');
      const res=await api('import',{content:await payload.file.text()});
      await changed('Đã thêm '+res.added+' giao dịch.');break;
  }
}
document.addEventListener('submit',e=>{
  e.preventDefault();
  const button=e.target.querySelector('button');if(button.disabled)return;
  button.disabled=true;submitForm(e.target).catch(problem).finally(()=>button.disabled=false);
});
begin().catch(e=>{root.innerHTML='<div class="loading">Chưa thể tải dữ liệu. Vui lòng tải lại trang.</div>';problem(e)});
