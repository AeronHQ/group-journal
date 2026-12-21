"use strict";
const root = document.getElementById('root'), popup = document.getElementById('popup');
const $ = sel => document.querySelector(sel);
const esc = x => String(x ?? '').replace(/[&<>"']/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
const icon = (name,n=18) => `<svg class="ico" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${shapes[name]||''}</svg>`;
const btn = (act,text,ic='',cl='btn',attr='') => `<button type="button" class="${cl}" data-do="${act}" ${attr}>${ic?icon(ic):''}${text}</button>`;
const tiny = (act, ic, label, cls='') => btn(act,'',ic,'tiny '+cls,`title="${esc(label)}" aria-label="${esc(label)}"`);
const tag = (label,c='')=>`<span class="tag ${c}">${esc(label)}</span>`;
const empty = (html,ic='inbox')=>`<div class="empty">${icon(ic,28)}<div>${html}</div></div>`;
const dayKey = d=>[d.getFullYear(),('0'+(d.getMonth()+1)).slice(-2),('0'+d.getDate()).slice(-2)].join('-');
const today = ()=> dayKey(new Date());
const dateObj = day=>new Date(day+'T12:00:00');
function move(day,n){let d=dateObj(day);d.setDate(d.getDate()+n);return dayKey(d)}
const days = ['Вс','Пн','Вт','Ср','Чт','Пт','Сб'];
const weekDay = d=>days[dateObj(d).getDay()];
const nice = (day,year=false)=>dateObj(day).toLocaleString('ru-RU',{day:'numeric', month:'long',...(year?{year:'numeric'}:{})});
const monday=day=>move(day,-((dateObj(day).getDay()+6)%7));
const when = l=>nice(l.date)+' · '+l.time;
const initials = name=>name.trim().split(/\s+/).slice(0,2).map(s=>s[0]).join('').toUpperCase();
const avatar = s=>`<span class="avatar a${s.id%6}">${esc(initials(s.name))}</span>`;
const course = l=>/баз|данн|sql/i.test(l.subject)?['database','purple']:/прогр|алгор|python/i.test(l.subject)?['code-xml','green']:/веб|web|сет/i.test(l.subject)?['globe','orange']:['book-open','blue'];
const badge = l=>`<span class="badge ${course(l)[1]}">${icon(course(l)[0],21)}</span>`;
const item = (a,id)=>a.find(x=>x.id===Number(id));
const choices = (a,key)=>a.map(x=>`<option value="${x.id}" ${x.id==key?'selected':''}>${esc(x.name)}</option>`).join('');
const pages = {journal:['Журнал','book-open'],schedule:['Расписание','calendar-days'],tasks:['Задания','clipboard-list'],students:['Студенты','users-round'],stats:['Статистика','chart-no-axes-combined']};
const present='Присутствовал', absent='Отсутствовал', pending='На проверке', accepted='Сдано';
const roles = {home:['Главная','layout-grid'],work:['Задания','clipboard-list'],results:['Результаты','award'],messages:['Уведомления','bell']};
const person = i=>item(g.students,i);
const lesson = i=>item(g.lessons,i);
const mark = (l,s)=>g.marks.find(r=>r.lesson_id===l && r.student_id===s)||{};
const entries = id=>g.marks.filter(r=>r.lesson_id===id);
const progress = id=>entries(id).filter(r=>r.submission===accepted).length;
const waiting = ()=>g.marks.filter(r=>r.submission===pending);
const sorted = ()=>[...g.lessons].sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time));
const dayLessons = d=>sorted().filter(l=>l.date===d);
const homework = ()=>sorted().filter(l=>l.homework).sort((a,b)=>a.homework.due.localeCompare(b.homework.due));
function score(rows) {
    const arr=rows.filter(r=>r.grade);
    return arr.length?(arr.reduce((v,r)=>v+r.grade,0)/arr.length).toFixed(1).replace('.',','):'−';
}
const rate = rows=>{let a=rows.filter(r=>r.attendance);return a.length ? Math.round(a.filter(r=>r.attendance===present).length*100/a.length)+'%' : '−'};
const nameBtn = s=>btn('card:'+s.id,avatar(s)+`<b>${esc(s.name)}</b>`,'','person');
const due = h=>h.due<today()?'Срок прошёл · '+nice(h.due):h.due===today()?'До конца дня':'До '+nice(h.due);
const subStatus=r=>r.submission===pending?tag('На проверке','orange'):r.submission===accepted?tag('Сдано','green'):r.submission?tag(r.answer?'Доработка':'Не сдано','red'):tag('Нет ответа');
const bar=(a,b)=>`<div class="bar"><i style="width:${b?100*a/b:0}%"></i></div>`;
let key=location.hash.slice(1)||sessionStorage.getItem('para-key'), originalKey=null;
if(key){sessionStorage.setItem('para-key',key);history.replaceState(null,'',location.pathname)}
let data, gid=Number(localStorage.getItem('last-gid')) || 1, g, page='journal', day=today(), lid=null, taskTab='all', busy=false, toastTimer;
function toast(msg,err=false){
 const t=$('#toast'); t.textContent=msg;t.className='show'+(err?' error':'');
 clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.className='',3300)
}
async function api(path,body=null,method='POST'){
 const opt={method:body?method:'GET',headers:{Authorization:'Bearer '+key}};
 if(body){opt.headers['Content-Type']='application/json';opt.body=JSON.stringify(body)}
 let res;
 try{res=await fetch('/api/'+path,opt)}catch{throw Error('Нет связи с журналом. Проверьте, открыто ли приложение.')}
 const j=await res.json();
 if(!res.ok){const ex=Error(j.error);ex.status=res.status;throw ex}
 return j
}
function assign(state) {
 data=state;
 g=item(data.groups,gid)||data.groups[0];gid=g.id;
 if(data.student && !roles[page]) page='home';
 if(!data.student && !pages[page] && page!=='settings')page='journal';
 if(!dayLessons(day).some(l=>l.id===lid)) lid=dayLessons(day)[0]?.id ?? null;
}
function modal(title,content,wide=false){
 popup.className=wide?'wide':'';
 popup.innerHTML=`<div class="dialoghead"><h2 id="pop-title">${esc(title)}</h2>${tiny('close','x','Закрыть')}</div>${content}<div class="err" role="alert"></div>`;
 if(!popup.open)popup.showModal();popup.scrollTop=0;
 const el=popup.querySelector('[autofocus]');if(el)el.focus()
}
function reportError(err){if(popup.open)popup.querySelector('.err').textContent=err.message;else toast(err.message,true)}
function form(id,html,submit='Сохранить',extra=''){
 return `<form data-form="${id}">${html}<div class="formfoot">${extra}${btn('close','Отмена','','btn light')}<button class="btn primary" type="submit">${esc(submit)}</button></div></form>`
}
function input(name,label,value='',type='text',max=70,required=true){
 return `<label>${esc(label)}<input name="${name}" type="${type}" value="${esc(value)}" maxlength="${max}" ${required?'required':''} ${type==='date'?'min="1900-01-01" max="9999-12-31"':''}></label>`
}
const area=(name,label,value='',max=1600,required=true)=>`<label>${esc(label)}<textarea rows="4" name="${name}" maxlength="${max}" ${required?'required':''}>${esc(value)}</textarea></label>`;
function goLesson(id){lid=Number(id);day=lesson(lid).date;page='journal';popup.close();draw();window.scrollTo(0,0)}
async function change(path,fields={},method='PUT',after=null,msg='Сохранено'){
 if(busy)return;busy=true;
 try{
  const reply=await api(path,{group:gid,revision:data.revision,...fields},method);
  assign(reply.state);popup.close();if(after)after(reply.result);draw();toast(msg);
 }catch(err){
  if(err.status===409){assign(await api('state'));draw(); if(popup.open)popup.close()}
  reportError(err)
 }finally{busy=false}
}
