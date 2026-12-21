"use strict";
// Сервер уже отфильтровал данные. У абонента есть доступ только к собственной карточке.
function studentHome(s){
 const tasks=homework().filter(l=>![pending,accepted].includes(mark(l.id,s.id).submission));
 const todayList=dayLessons(today());
 const dates=sorted().filter(l=>l.date>today()).slice(0,4);
 const line=l=>btn('work:'+l.id,badge(l)+`<div class="grow"><b>${esc(l.subject)}</b><small>${(l.date===today()?l.time:when(l))} ${l.room?' · '+room(l):''}</small></div>${icon('chevron-right',15)}`,'','slot');
 return `<div class="dashboard"><div class="stack"><section class="hero hello"><img src="study.svg" alt=""><div class="hd"><div class="hero-meta">${nice(today(),true)}</div><h2>Привет, ${esc(s.name.split(' ')[0])}!</h2><p>${tasks.length?'Заданий к сдаче: '+tasks.length:'Все задания отправлены'}</p>${btn('nav:work','Мои задания','book-open','btn white')}</div></section>
 <section class="box"><h2>Нужно сдать</h2>${tasks.map(l=>taskRow(l,s)).join('')||empty('Новых заданий нет','check-check')}</section></div>
 <div class="stack rail"><section class="box"><h2>Занятия сегодня</h2>${todayList.map(line).join('')||empty('Сегодня занятий нет','calendar-days')}</section>
 <section class="box"><h2>Дальше по расписанию</h2>${dates.map(line).join('')||empty('Пока нет новых занятий')}</section></div></div>`
}
function taskRow(l,s){
 const r=mark(l.id,s.id);
 return btn('work:'+l.id,`${badge(l)}<div class="grow"><b>${esc(l.subject)}</b><small class="clamp">${esc(l.homework.text)}</small><small>${due(l.homework)}</small></div>${r.grade?tag('Оценка '+r.grade,'green'):subStatus(r)}${icon('chevron-right',16)}`,'','taskrow')
}
function history(s,student=false){
 const rows=g.marks.filter(r=>r.student_id===s.id);
 return `<div class="duo"><div class="summary"><small>Посещаемость</small><h2>${rate(rows)}</h2></div><div class="summary"><small>Средний балл</small><h2>${score(rows)}</h2></div></div>
 <div class="history">${sorted().reverse().map(l=>{const r=mark(l.id,s.id);
 return btn(student?'work:'+l.id:'lesson:'+l.id,`<div class="grow"><b>${esc(l.subject)}</b><small>${when(l)}</small></div><div class="row wrap">${r.attendance?tag(r.attendance===present?'Был на паре':'Пропуск',r.attendance===present?'green':'red'):tag('Нет отметки')}${r.submission?subStatus(r):''}${r.grade?`<b class="grade graded">${r.grade}</b>`:''}</div>`,'','histrow')}).join('')||empty('Занятий пока нет')}</div>`
}
function inbox(){
 return `<section class="box">${[...g.notifications].reverse().map(m=>{
 const l=lesson(m.lesson_id);
 const [title,ic,color]={homework:['Задание','book-open','purple'],absence:['Пропуск','calendar-days','red'],review:['Проверка работы','award','green']}[m.kind];
 return btn('work:'+l.id,`<span class="badge ${color}">${icon(ic)}</span><div class="grow"><b>${title} · ${esc(l.subject)}</b><p>${esc(m.text)}</p></div>${icon('chevron-right',16)}`,'','taskrow')
 }).join('')||empty('Уведомлений пока нет','bell')}</section>`
}
function studentUI(){
 const s=person(data.student);
 const views={home:()=>studentHome(s),work:()=>`<div class="box">${homework().map(l=>taskRow(l,s)).join('')||empty('Заданий пока нет')}</div>`,
              results:()=>`<div class="box">${history(s,true)}</div>`,messages:inbox};
 return `<div class="student"><header>${brand()}<div class="grow"></div>${originalKey?btn('backTeacher','К преподавателю','arrow-left','btn light'):''}
 <div class="row student-name">${avatar(s)}<div><b>${esc(s.name)}</b><small>Группа ${esc(g.name)}</small></div></div></header>
 <nav class="studentnav">${Object.entries(roles).map(([id,[t,ic]])=>btn('nav:'+id,t,ic,page===id?'on':'')).join('')}</nav>
 <main>${page!=='home'?`<h1>${roles[page][0]}</h1>`:''}${views[page]()}</main></div>`
}
function studentWork(l){
 const r=mark(l.id,data.student);
 const about=`<div class="detail"><b>${when(l)} ${l.room?' · '+room(l):''}</b><p>${esc(l.topic)}</p></div>`;
 if(!l.homework)return modal(l.subject,about+empty('Задание ещё не выдано','book-open'));
 const info=`${about}<h3>Задание</h3><p class="pre">${esc(l.homework.text)}</p>
 <div class="row spread">${tag(due(l.homework),l.homework.due<today()?'red':'purple')}${subStatus(r)}</div>
 ${r.comment||r.grade?`<div class="detail"><b>${r.grade?'Оценка '+r.grade:'Комментарий преподавателя'}</b><p class="pre">${esc(r.comment)}</p></div>`:''}`;
 if(r.submission===accepted)return modal(l.subject,info+(r.answer?`<h3>Мой ответ</h3><p class="pre">${esc(r.answer)}</p>`:''));
 modal(l.subject,info+form('answer:'+l.id,area('text','Мой ответ',r.answer||'',4000)+`<small>Напишите ответ или вставьте ссылку на работу. Преподаватель увидит текст сразу после отправки.</small>`,r.answer?'Обновить ответ':'Отправить ответ'))
}
