"use strict";
function brand(){return `<div class="brand"><img src="logo.svg" width="36" height="36" alt="">Пара</div>`}
function sidebar(){
 const menu=Object.entries(pages).map(([k,[title,ic]])=>btn('nav:'+k,`<span>${title}</span>`+(k==='tasks'&&waiting().length?`<em>${waiting().length}</em>`:''),ic,'nav '+(page===k?'on':''),`title="${title}"`)).join('');
 return `<aside>${brand()}
 ${btn('groups',`<div class="grow"><small>Группа</small><b>${esc(g.name)}</b></div>${icon('chevrons-up-down',16)}`,'graduation-cap','groupbtn','title="Сменить группу"')}
 <nav>${menu}</nav><div class="aside-end">
 ${btn('access','<span>Кабинет студента</span>','qr-code','nav','title="Кабинет студента"')}
 ${btn('nav:settings','<span>Настройки</span>','settings','nav '+(page==='settings'?'on':''),'title="Настройки"')}
 <div class="profile">${avatar({id:6,name:data.teacher})}<div class="grow"><b>${esc(data.teacher)}</b><small>Преподаватель</small></div></div>
 </div></aside>`
}
function week(){
 const mon=monday(day);
 return `<div class="week">${Array.from({length:7},(_,i)=>{
 const d=move(mon,i);
 return btn('day:'+d,`<span>${weekDay(d)}</span><b>${+d.slice(8)}</b><i class="${dayLessons(d).length?'dot':''}"></i>`,'','date '+(d===day?'sel':d===today()?'today':''),`title="${nice(d)}"`)
 }).join('')}</div>`
}
function plan(){
 const list=dayLessons(day);
 return `<section class="box plan"><div class="row spread"><h2>${day===today()?'Сегодня':nice(day)}</h2><div class="row gap4">${tiny('shift:-7','chevron-left','Предыдущая неделя')+tiny('shift:7','chevron-right','Следующая неделя')}</div></div>
 ${week()}<div class="lessonlist">${list.map(l=>btn('lesson:'+l.id,`${badge(l)}<div class="grow"><b>${esc(l.subject)}</b><small>${l.time} ${l.room?' · '+room(l):''}</small></div>${icon('chevron-right',16)}`,'','slot '+(l.id===lid?'active':''))).join('')||empty('На этот день занятий нет','calendar-days')}</div>
 ${btn('nav:schedule','Всё расписание'+icon('arrow-right',15),'','link full')}</section>`
}
function queue(){
 return `<section class="box queue"><h2>На проверку <em>${waiting().length}</em></h2>${waiting().slice(0,4).map(r=>reviewLine(r)).join('')||empty('Все работы проверены','circle-check')}
 ${waiting().length?btn('queue','Все работы'+icon('arrow-right',15),'','link full'):''}</section>`
}
function reviewLine(r){
 const l=lesson(r.lesson_id),s=person(r.student_id);
 return btn('review:'+l.id+':'+s.id,avatar(s)+`<div class="grow"><b>${esc(s.name)}</b><small>${esc(l.subject)} · ${nice(l.date)}</small></div>${icon('chevron-right',16)}`,'','reviewline')
}
function room(l){return /^\d/.test(l.room)?'Ауд. '+esc(l.room):esc(l.room)}
function banner(l){
 if(!l) return `<section class="box">${empty('На '+nice(day)+' занятий пока нет.','calendar-days')}<div class="row center">${btn('today','Сегодня','calendar-check','btn light')+btn('newLesson','Добавить занятие','plus','btn primary')}</div></section>`;
 return `<section class="hero"><img src="study.svg" alt=""><div class="hd"><div class="hero-meta">${icon('clock-3',16)} ${l.time} ${l.room?`<span></span>${icon('map-pin',16)} ${room(l)}`:''}</div>
 <h2>${esc(l.subject)}</h2><p>${esc(l.topic||nice(l.date,true))}</p>
 <div class="row">${btn('hw:'+l.id,l.homework?'Задание':'Выдать задание',l.homework?'book-marked':'plus','btn white')+tiny('editLesson:'+l.id,'pencil','Изменить занятие','glass')}</div></div></section>`
}
function attendance(l){
 const rows=entries(l.id),att=status=>rows.filter(r=>r.attendance===status).length;
 const yes=att(present),no=att(absent),rest=g.students.length-yes-no;
 return `<section class="box attendance"><div class="row spread wrap"><h2>Посещаемость</h2>${rest?btn('fill:'+l.id,rest===g.students.length?'Все на месте':'Остальные на месте','check-check','link') : tag('Все отмечены','green')}</div>
 <div class="counts"><span class="green">Были <b>${yes}</b></span><span class="red">Пропустили <b>${no}</b></span><span>Без отметки <b>${rest}</b></span></div>
 ${g.students.length?`<div class="scroll"><table><thead><tr><th>Студент</th><th>Присутствие</th><th>Задание</th><th>Балл</th></tr></thead><tbody>${g.students.map(s=>{
 const r=mark(l.id,s.id),a=r.attendance;
 const attend=(v,ic,label,cl)=>btn(`att:${s.id}:${v}`,icon(ic,16),'',`pick ${cl} ${a===(v===1?present:absent)?'selected':''}`,`aria-label="${esc(s.name)}. ${label}" aria-pressed="${a===(v===1?present:absent)}" title="${label}. Нажмите повторно, чтобы снять отметку"`);
 const action=l.homework?'review:'+l.id+':'+s.id:'hw:'+l.id;
 return `<tr><td>${nameBtn(s)}</td><td><div class="seg">${attend(1,'check','Присутствовал','yes')+attend(2,'x','Отсутствовал','no')}</div></td><td>${btn(action,l.homework?subStatus(r):'Выдать','','aslink')}</td><td>${btn(action,r.grade||'−','','grade '+(r.grade?'graded':''),'title="Работа и оценка"')}</td></tr>`
 }).join('')}</tbody></table></div>`:empty('Добавьте студентов в группу')+btn('addStudent','Добавить студента','user-round-plus','btn light')}</section>`
}
function journal(){
 const l=lesson(lid);
 return `<div class="dashboard"><div class="stack">${banner(l)}${l?attendance(l):''}</div><div class="stack rail">${plan()+queue()}</div></div>`
}
function schedulePage(){
 const mon=monday(day);
 return `<section class="box agenda"><div class="row spread wrap"><div class="row">${tiny('shift:-7','chevron-left','Неделей раньше')}<h2>${nice(mon)} – ${nice(move(mon,6),true)}</h2>${tiny('shift:7','chevron-right','Неделей позже')}</div><div class="row">${btn('today','Сегодня','','btn light')}<input aria-label="Перейти к дате" type="date" id="jump" value="${day}"></div></div>
 ${Array.from({length:7},(_,i)=>{let d=move(mon,i);return `<div class="agenda-day"><div><b class="${d===today()?'accent':''}">${weekDay(d)}, ${nice(d)}</b>${d===today()?tag('Сегодня','purple'):''}</div><div class="grow">${dayLessons(d).map(l=>`<div class="row agenda-row">${btn('lesson:'+l.id,`<b class="time">${l.time}</b>${badge(l)}<div class="grow"><b>${esc(l.subject)}</b><small>${esc(l.topic||'Тема не указана')}</small></div><span>${l.room?room(l):''}</span>`,'','slot')+tiny('editLesson:'+l.id,'pencil','Изменить занятие')}</div>`).join('')||'<span class="muted">Нет занятий</span>'}</div>${tiny('newLesson:'+d,'plus','Добавить занятие на '+nice(d))}</div>`}).join('')}</section>`
}
function tasksPage(){
 const list=homework();
 return `<div class="tabs">${btn('tab:all','Все задания · '+list.length,'',taskTab==='all'?'selected':'')+btn('tab:queue','На проверке · '+waiting().length,'',taskTab==='queue'?'selected':'')}</div>
 ${taskTab==='queue'?`<section class="box">${waiting().map(reviewLine).join('')||empty('Все ответы проверены','check-check')}</section>`:
 `<div class="grid2">${list.map(l=>`<section class="box task"><div class="row">${badge(l)}<div class="grow"><h3>${esc(l.subject)}</h3><small>${when(l)}</small></div>${tiny('hw:'+l.id,'pencil','Изменить задание')}</div>
 <p class="pre">${esc(l.homework.text)}</p><div class="push"><div class="row spread"><span class="muted">${due(l.homework)}</span><b>Принято ${progress(l.id)} из ${g.students.length}</b></div>${bar(progress(l.id),g.students.length)}
 ${btn('allWorks:'+l.id,'Работы студентов'+icon('arrow-right',16),'','link')}</div></section>`).join('')||empty('Выберите пару и выдайте первое задание.')}</div>`}`
}
function studentsPage(){
 return `<div class="box"><div class="row spread wrap"><h2>Состав группы <em>${g.students.length}</em></h2><input id="filter" placeholder="Поиск по имени или коду" type="search"></div><div class="scroll"><table><thead><tr><th>Студент</th><th>Код</th><th>Посещаемость</th><th>Принято работ</th><th>Средний балл</th><th>Кабинет</th></tr></thead><tbody>${g.students.map(s=>{const rows=g.marks.filter(r=>r.student_id===s.id);
 return `<tr class="filterrow"><td>${nameBtn(s)}</td><td>${s.id}</td><td>${rate(rows)}</td><td>${rows.filter(r=>r.submission===accepted).length} из ${homework().length}</td><td>${score(rows)}</td><td>${tiny('access:'+s.id,'qr-code','Выдать доступ')+tiny('editStudent:'+s.id,'pencil','Изменить имя')}</td></tr>`}).join('')}</tbody></table></div><p id="nomatch" ${g.students.length?'hidden':''}>Нет студентов</p></div>`
}
function statsPage(){
 const rows=g.marks;
 return `<div class="stats">${[['Посещаемость',rate(rows),'users-round'],['Средний балл',score(rows),'award'],['Работ принято',rows.filter(r=>r.submission===accepted).length,'file-check-2'],['На проверке',waiting().length,'clipboard-list']].map(([n,x,i])=>`<div class="box"><div class="row">${icon(i)}${n}</div><strong>${x}</strong></div>`).join('')}</div>
 <div class="box"><h2>Посещаемость по занятиям</h2><p class="muted">Проценты рассчитаны только по выставленным отметкам. Серым показаны студенты без отметки.</p>
 ${sorted().map(l=>{
 const rows=entries(l.id),n=g.students.length||1;
 const yes=rows.filter(r=>r.attendance===present).length,no=rows.filter(r=>r.attendance===absent).length;
 return btn('lesson:'+l.id,`<div><b>${esc(l.subject)}</b><small>${when(l)}</small></div><div class="bar line"><i style="width:${yes/n*100}%"></i><i style="width:${no/n*100}%"></i></div><b>${rate(rows)}</b>`,'','statline')
 }).join('')||empty('Пока нет занятий')}</div>`
}
