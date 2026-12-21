"use strict";
function draw(){
 if(data.student){root.innerHTML=studentUI();return}
 const views={journal,schedule:schedulePage,tasks:tasksPage,students:studentsPage,stats:statsPage,settings};
 const add={journal:['newLesson','Новое занятие'],schedule:['newLesson','Новое занятие'],tasks:['newTask','Выдать задание'],students:['addStudent','Добавить студента'],stats:['export','Скачать CSV']}[page];
 const date=page==='journal'?day:today();
 const title={journal:'Журнал занятий',settings:'Настройки'}[page]||pages[page][0];
 const desc=dateObj(date).toLocaleString('ru-RU',{weekday:'long',day:'numeric',month:'long',year:'numeric'});
 root.innerHTML=`${sidebar()}<main class="main"><div class="top"><div><h1>${title}</h1><div class="topsub">${esc(g.name)}<span>·</span>${desc[0].toUpperCase()+desc.slice(1)}</div></div>
 <div class="row tools">${tiny('search','search','Поиск по занятиям и студентам (Ctrl + K)','framed')}${add?btn(add[0],add[1],page==='stats'?'download':'plus','btn primary'):''}</div></div>
 ${views[page]()}</main>`
}
function settings(){
 return `<div class="grid2"><section class="box"><h2>Профиль преподавателя</h2>${form('profile',input('name','Имя в журнале',data.teacher))}
 <h2>Группа</h2>${form('renameGroup',input('name','Название группы',g.name,'text',32))}${btn('newGroup','Создать другую группу','plus','link')}</section>
 <div class="stack"><section class="box"><h2>Данные журнала</h2><p>Журнал сохраняется автоматически в профиле Windows. При переносе программы на другой ПК перенесите и файл данных.</p><div class="path">%LOCALAPPDATA%\\ParaJournal\\book.json</div><div class="row wrap">${btn('backup','Скачать копию','download','btn light')+btn('export','Выгрузить CSV','file-down','btn light')}</div></section>
 <section class="box"><h2>Проверка программы</h2><p>Запустите тесты на отдельных учебных данных. Результаты можно сохранить в текстовый файл.</p>${btn('tests','Запустить тесты','flask-conical','btn light')}</section>
 <section class="box"><h2>Доступ студентов</h2><p>Персональная ссылка действует два часа или до закрытия программы. Для подключения с телефона используйте доверенную сеть Wi-Fi.</p><div class="row wrap">${btn('access','Открыть кабинет','qr-code','link')+btn('revoke','Закрыть доступ всем','','link danger')}</div></section></div></div>`
}
function editLesson(l,at){
 const d=l?.date||at||day;
 const taken=dayLessons(d).map(x=>x.time);
 const free=['09:00','10:40','13:00','14:40','16:20','18:00'].find(x=>!taken.includes(x))||'08:00';
 modal(l?'Изменить занятие':'Новое занятие',form('lesson:'+(l?.id||''),input('subject','Предмет',l?.subject)+input('topic','Тема занятия',l?.topic,'text',130,false)+
 `<div class="duo">${input('date','Дата',d,'date')+input('time','Начало',l?.time||free,'time')}</div>`+input('room','Аудитория или площадка',l?.room,'text',48,false),
 l?'Сохранить':'Добавить',l&&!l.homework&&!entries(l.id).length?tiny('delete:'+l.id,'trash-2','Удалить занятие','danger left'):''));$('input[name=subject]').focus()
}
function taskForm(l){
 if(!l) return modal('Выдать задание',empty('Сначала добавьте занятие.')+btn('newLesson','Новое занятие','plus','btn primary'));
 const h=l.homework;
 modal(h?'Задание к занятию':'Новое задание',form('homework',`<label>Занятие<select id="chooseLesson" name="lesson">${choices(sorted().map(x=>({id:x.id,name:x.subject+' · '+when(x)})),l.id)}</select></label>`+
 area('text','Что нужно сделать',h?.text)+input('due','Срок сдачи',h?.due||move(l.date<today()?today():l.date,3),'date')+
 `<small>Уведомление получит вся группа. При изменении задания сообщение обновится.</small>`, h?'Сохранить':'Выдать группе',h?btn('allWorks:'+l.id,'Работы','','link left'):'' ))
}
function review(l,s){
 const r=mark(l.id,s.id);
 modal('Проверка работы',form('review:'+l.id+':'+s.id,`<div class="row">${avatar(s)}<div><b>${esc(s.name)}</b><small>${esc(l.subject)} · ${nice(l.date)}</small></div></div>
 <div class="detail"><small>Задание</small><p class="pre">${esc(l.homework.text)}</p><small>Ответ студента</small><p class="pre">${esc(r.answer||'Ответ в журнал не загружен. Можно отметить сдачу на занятии.')}</p></div>
 <label>Решение<select name="status" id="decision"><option value="Сдано">Принять работу</option><option value="Не сдано" ${r.submission==='Не сдано'?'selected':''}>Вернуть на доработку</option></select></label>
 <fieldset id="grades" ${r.submission==='Не сдано'?'hidden':''}><legend>Оценка</legend><div class="row">${['','2','3','4','5'].map(n=>`<label class="radio"><input type="radio" name="grade" value="${n}" ${n===(r.grade||'').toString()?'checked':''}><span>${n||'Без оценки'}</span></label>`).join('')}</div></fieldset>`+
 area('comment','Комментарий студенту',r.comment,800,false),'Отправить результат'))
}
function allWorks(l){
 modal('Работы студентов',`<p>${esc(l.subject)} · ${nice(l.date)}</p> <div class="detail pre">${esc(l.homework.text)}</div>`+g.students.map(s=>{const r=mark(l.id,s.id);return btn('review:'+l.id+':'+s.id,`${avatar(s)}<b class="grow">${esc(s.name)}</b>${subStatus(r)}<b>${r.grade||'−'}</b>${icon('chevron-right',16)}`,'','reviewline')}).join('')+btn('hw:'+l.id,'Изменить задание','pencil','link'))
}
function studentCard(s){
 modal(s.name,`<div class="row spread wrap">${tag('Код '+s.id)}<div class="row">${btn('access:'+s.id,'Кабинет студента','qr-code','link')+tiny('editStudent:'+s.id,'pencil','Изменить имя')}</div></div>`+history(s),true)
}
function access(s){
 if(!s) return modal('Кабинет студента',empty('Сначала добавьте студента в эту группу.')+btn('addStudent','Добавить студента','plus','btn primary'));
 modal('Кабинет студента',`<p>Студент видит свои отметки и задания. В кабинете можно отправить ответ и прочитать комментарий преподавателя.</p>
 <label>Студент<select id="person">${choices(g.students,s.id)}</select></label>
 ${btn('preview','Открыть на этом компьютере','monitor','btn primary widebtn')}
 <div class="sep">или</div>
 <div id="net">${btn('lan','Подключить телефон','qr-code','btn light widebtn')}
 <small>Для учебных данных. Оба устройства должны быть в одной доверенной сети. Сервер использует HTTP без шифрования.</small></div>`)
}
async function lan(){
 const out=$('#net');const {addresses}=await api('addresses');
 if(!addresses.length){out.innerHTML='<p>Не найден адрес локальной сети. Подключитесь к Wi-Fi или откройте кабинет на этом компьютере.</p>';return}
 out.innerHTML=`<label>Адрес этого компьютера<select id="addr">${addresses.map(a=>`<option>${esc(a)}</option>`).join('')}</select></label><div id="qr"></div>`;
 await invite()
}
async function invite(){
 const out=$('#qr');out.textContent='Готовим личную ссылку…';const student=+$('#person').value;
 let url;
 try{url=(await api('invites',{group:gid,student,address:$('#addr').value})).url}
 catch(err){out.textContent='Выберите другой адрес или откройте кабинет на этом компьютере.';throw err}
 const qr=qrcode(0,'M');qr.addData(url);qr.make();
 out.innerHTML=`<div class="centerqr">${qr.createSvgTag(4,14)}</div>
 <p>Отсканируйте код камерой телефона. Ссылка даёт доступ к кабинету «${esc(person(student).name)}» на 2 часа или до закрытия журнала.</p>
 <input aria-label="Личная ссылка" readonly id="shareUrl" value="${esc(url)}">
 <div class="row spread wrap">${btn('copy','Скопировать','copy','link')+btn('revoke','Закрыть доступ всем','','link danger')}</div>`
}
function download(contents,type,filename){
 const url=URL.createObjectURL(new Blob([contents],{type}));
 const a=document.createElement('a');a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),20000)
}
function exportRows(){
 const rows=[['Группа','Студент','Дата','Начало','Предмет','Посещаемость','Сдача','Оценка']];
 for(const l of sorted()) for(const s of g.students){
 const r=mark(l.id,s.id);rows.push([g.name,s.name,l.date,l.time,l.subject,r.attendance,r.submission,r.grade])
 }
 const safe=v=>'"'+String(v??'').replace(/"/g,'""').replace(/^[\s]*[=\-+@]/,x=>"'"+x)+'"';
 download('\ufeff'+rows.map(r=>r.map(safe).join(';')).join('\r\n'),'text/csv;charset=utf-8','Журнал_'+today()+'.csv')
}
let protocol='';
async function tests(){
 modal('Проверка программы','<div class="loading" id="run-tests"><div class="spin"></div>Выполняются тесты…</div>');
 const r=await api('tests',{});
 if(!popup.open||!$('#run-tests'))return;
 protocol=r.output;
 modal('Результаты тестирования',tag(r.passed?'Все тесты пройдены':'Есть ошибки',r.passed?'green':'red')+`<pre>${esc(protocol)}</pre>`+btn('protocol','Сохранить протокол','download','btn light'),true)
}
function search(){
 const q=$('#query').value.toLowerCase().trim();
 const test=s=>s.toLowerCase().includes(q);
 $('#found').innerHTML=[...g.students.filter(s=>test(s.name+' '+s.id)).map(s=>btn('card:'+s.id,avatar(s)+esc(s.name),'','slot')),...sorted().filter(l=>test([l.subject,l.topic,l.homework?.text,when(l)].join(' '))).map(l=>btn('lesson:'+l.id,badge(l)+`<div><b>${esc(l.subject)}</b><small>${when(l)}</small></div>`,'','slot'))].join('')||empty('Совпадений нет','search')
}

async function click(action){
 const [a,b,c]=action.split(':');const l=lesson(b),s=person(b);
 switch(a){
 case 'close':return popup.close();
 case 'nav':page=b;taskTab='all';break;
 case 'lesson':return goLesson(b);
 case 'shift':day=move(day,+b); lid=dayLessons(day)[0]?.id;break;
 case 'day':day=b;lid=dayLessons(day)[0]?.id;break;
 case 'today':day=today();lid=dayLessons(day)[0]?.id;break;
 case 'tab':taskTab=b;break;
 case 'queue':taskTab='queue';page='tasks';break;
 case 'newLesson':return editLesson(null,b);
 case 'editLesson':return editLesson(l);
 case 'hw':return taskForm(l);
 case 'newTask':return taskForm(dayLessons(day).find(x=>!x.homework)||sorted().find(x=>!x.homework)||lesson(lid)||g.lessons[0]);
 case 'delete':return modal('Удалить занятие?',`<p>${esc(l.subject)} · ${when(l)}</p><div class="formfoot">${btn('close','Отмена','','btn light')+btn('confirmDelete:'+b,'Удалить','','btn danger')}</div>`);
 case 'confirmDelete':return change('lesson',{lesson:+b},'DELETE',null,'Занятие удалено');
 case 'review':return review(l,person(c));
 case 'allWorks':return allWorks(l);
 case 'att':{
  const status=c==='1'?present:absent;
  return change('attendance',{lesson:lid,student:s.id,status:mark(lid,s.id).attendance===status?null:status},'PUT',null,'Посещаемость сохранена')
 }
 case 'fill':return change('fill',{lesson:lid},'POST',null,'Пустые отметки заполнены');
 case 'groups':return modal('Учебные группы',data.groups.map(x=>btn('group:'+x.id,`<div class="grow"><b>${esc(x.name)}</b><small>Студентов в группе: ${x.students.length}</small></div>${x.id===gid?icon('check'):''}`,'graduation-cap','slot '+(x.id===gid?'active':''))).join('')+btn('newGroup','Новая группа','plus','btn primary widebtn'));
 case 'group':gid=+b;localStorage.setItem('last-gid',gid);page='journal';day=today();lid=null;assign(data);break;
 case 'newGroup':return modal('Новая группа',form('group',input('name','Название группы','','text',32),'Создать группу'));
 case 'addStudent':
 case 'editStudent':return modal(s?'Изменить имя':'Новый студент',form('student:'+(s?.id||''),input('name','Имя и фамилия',s?.name,'text',72),s?'Сохранить':'Добавить'));
 case 'card':return studentCard(s);
 case 'search':modal('Поиск по группе',`<input type="search" autofocus placeholder="Имя, предмет или задание" id="query"><div id="found"></div>`);return search();
 case 'access':return access(s||person(102)||g.students[0]);
 case 'preview':{
  const {url}=await api('invites',{group:gid,student:+$('#person').value});
  originalKey=key;key=url.split('#')[1];
  try{assign(await api('state'));page='home'}catch(e){key=originalKey;originalKey=null;throw e}
  break
 }
 case 'backTeacher':key=originalKey;originalKey=null;page='journal';assign(await api('state'));break;
 case 'work':return studentWork(l);
 case 'lan':return lan();
 case 'copy':{const el=$('#shareUrl');el.select();if(navigator.clipboard)await navigator.clipboard.writeText(el.value);else document.execCommand('copy');return toast('Ссылка скопирована')}
 case 'revoke':await api('invites',{},'DELETE');popup.close();return toast('Личные ссылки отключены');
 case 'export':return exportRows();
 case 'backup':return download(JSON.stringify(data,null,2),'application/json','book-'+today()+'.json');
 case 'tests':return tests();
 case 'protocol':return download('\ufeff'+protocol,'text/plain;charset=utf-8','Проверка_'+today()+'.txt');
 case 'retry':return boot();
 }
 popup.close();draw();window.scrollTo(0,0)
}
document.addEventListener('click',ev=>{
 const button=ev.target.closest('[data-do]');
 if(button && !busy)click(button.dataset.do).catch(reportError)
});
document.addEventListener('submit',ev=>{
 ev.preventDefault();const form=ev.target;
 const [op,b,c]=form.dataset.form.split(':'),p=Object.fromEntries(new FormData(form));
 switch(op){
 case 'lesson':return change(b?'lesson':'lessons',{...p,lesson:+b},b?'PATCH':'POST',id=>{day=p.date;lid=id;page='journal'},'Занятие сохранено');
 case 'homework':return change('homework',{...p,lesson:+p.lesson},'PUT',null,'Задание сохранено. Уведомления обновлены');
 case 'review':return change('review',{...p,student:+c,lesson:+b,grade:p.status===accepted&&p.grade?+p.grade:null},'PUT',null,'Результат отправлен студенту');
 case 'group':return change('groups',p,'POST',id=>{gid=id;assign(data);localStorage.setItem('last-gid',gid);page='students';lid=null},'Группа создана');
 case 'renameGroup':return change('group',p);
 case 'profile':return change('profile',p);
 case 'student':return change(b?'student':'students',{...p,student:+b},b?'PUT':'POST');
 case 'answer':return change('answer',{...p,lesson:+b},'PUT',null,'Ответ отправлен преподавателю')
 }
});
document.addEventListener('change',ev=>{
 const el=ev.target;
 if(el.id==='jump'&&el.value){day=el.value;lid=dayLessons(day)[0]?.id;draw()}
 if(el.id==='chooseLesson')taskForm(lesson(el.value));
 if(el.id==='decision')$('#grades').hidden=el.value!==accepted;
 if(el.id==='person')access(person(el.value));
 if(el.id==='addr')invite().catch(reportError)
});
document.addEventListener('input',ev=>{
 if(ev.target.id==='query')search();
 if(ev.target.id==='filter'){
  const q=ev.target.value.trim().toLowerCase();
  document.querySelectorAll('.filterrow').forEach(row=>row.hidden=!row.textContent.toLowerCase().includes(q));
  $('#nomatch').hidden=!!$('.filterrow:not([hidden])')
 }
});
document.addEventListener('keydown',e=>{
 if(e.ctrlKey&&e.code==='KeyK'&&data&&!data.student&&!popup.open){e.preventDefault();click('search')}
});
function disconnected(msg){
 root.innerHTML=`<div class="loading">${brand()}<h2>Журнал недоступен</h2><p>${esc(msg)}</p>${btn(originalKey?'backTeacher':'retry',originalKey?'Вернуться к преподавателю':'Повторить','refresh-cw','btn primary')}</div>`
}
async function boot(){
 try{assign(await api('state'));draw()}catch(e){disconnected(e.message)}
}
boot();
// Не прерываем ввод в форме и не заменяем список под курсором пользователя.
setInterval(async()=>{
 if(!data||busy||popup.open||document.hidden||document.activeElement?.matches('input,textarea,select'))return;
 const token=key;
 try{
  const newData=await api('state');
  if(key===token&&!busy&&!popup.open&&newData.revision>data.revision){
   assign(newData);draw();toast('Журнал обновлён')
  }
 }catch(e){if(e.status===403&&key===token){data=null;disconnected(e.message)}}
},4000);
