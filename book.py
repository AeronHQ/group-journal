"""Операции графического журнала. Каждая группа имеет свой комплект трёх модулей."""
import json
from copy import deepcopy
from datetime import date, timedelta
from threading import RLock

import main
from marks import Marks
from notifications import Notifications
from schedule import Schedule, check_format


def field(value, limit, required=True):
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f'Допускается не более {limit} символов.')
    if required and not value.strip():
        raise ValueError('Заполните обязательные поля.')
    return value.strip()


def find(rows, code):
    for row in rows:
        if type(code) is int and row['id'] == code:
            return row
    raise ValueError('Запись не найдена. Обновите страницу.')


def new_group(code, name):
    return dict(id=code, name=field(name, 32), lessons=[], students=[], marks=[], notifications=[])


def modules(group):
    notices = Notifications(group)
    schedule = Schedule(group, notices)
    return schedule, Marks(group, schedule, notices), notices


def sample():
    """Учебная группа с вымышленными именами и занятиями относительно первого запуска."""
    g = new_group(1, '1041/9')
    names = ['Алина Морозова', 'Илья Орлов', 'Денис Соколов', 'София Белова',
             'Тимур Каримов', 'Кирилл Волков', 'Виктория Романова', 'Марк Громов']
    g['students'] = [dict(id=i, name=n) for i, n in enumerate(names, 101)]
    schedule, marks, _ = modules(g)
    def day(n):
        return (date.today() + timedelta(days=n)).isoformat()
    items = [(0, '09:00', 'Базы данных', 'Связи между таблицами', '305'),
             (0, '10:40', 'Программирование', 'Списки и словари', '312'),
             (0, '13:00', 'Веб-разработка', 'Семантическая разметка', '204'),
             (1, '10:40', 'Компьютерные сети', 'Локальные сети', '405'),
             (2, '09:00', 'Программирование', 'Функции', '312'),
             (-2, '09:00', 'Веб-разработка', 'Структура страницы', '204'),
             (-3, '10:40', 'Базы данных', 'Первичный ключ', '305'),
             (4, '12:30', 'Базы данных', 'Объединение таблиц', '305')]
    for when, time, title, topic, room in items:
        schedule.add_lesson(day(when), time, title).update(topic=topic, room=room)
    schedule.set_homework(1, 'Составьте схему из трёх таблиц для библиотеки. Опишите первичные и внешние ключи.', day(3))
    schedule.set_homework(6, 'Сверстайте страницу курса. Пришлите ссылку на результат и опишите структуру страницы.', day(1))
    schedule.set_homework(7, 'Объясните, зачем нужен первичный ключ. Приведите пример.', day(-1))
    for s in g['students']:
        i = s['id']
        for lesson in (6, 7):
            marks.set_attendance(lesson, i, 'Отсутствовал' if (i + lesson) % 6 == 0 else 'Присутствовал')
            if i != 105 and (lesson == 7 or i in (103, 106, 108)):
                marks.set_homework_result(lesson, i, 'Сдано', 5 - (i+lesson)%3)
        if i <= 105:
            marks.set_attendance(1, i, 'Отсутствовал' if i == 103 else 'Присутствовал')
    marks.send_answer(1, 101, 'Книги, читатели и выдачи. В таблице выдач храню идентификаторы книги и читателя, а также дату выдачи.')
    marks.send_answer(1, 104, 'Книга и читатель связаны через выдачу. У каждой записи есть собственный ключ id. Для одной книги возможны разные даты выдачи.')
    marks.set_homework_result(1, 105, 'Сдано', 5)
    marks.send_answer(6, 107, 'Страница состоит из шапки, основного содержания с перечнем уроков и подвала с контактами.')
    return dict(groups=[g], teacher='Алексей Миронов', revision=1)


class Book:
    def __init__(self):
        self.lock = RLock()
        self.path = main.DATABASE
        if not self.path.exists():
            self.data = sample()
            main.save_data(self.data)
        else:
            self.data = json.loads(self.path.read_text(encoding='utf-8'))
        if not self.data.get('groups') or 'revision' not in self.data:
            raise ValueError('Не удалось прочитать группы. Сохранённый файл оставлен без изменений.')

    def view(self, identity=None):
        with self.lock:
            if identity is None:
                return deepcopy(self.data)
            group_id, sid = identity
            g = find(self.data['groups'], group_id)
            _, _, notices = modules(g)
            private = dict(id=g['id'], name=g['name'], students=[find(g['students'], sid)],
                           marks=[r for r in g['marks'] if r['student_id'] == sid],
                           lessons=g['lessons'], notifications=notices.for_student(sid))
            return deepcopy(dict(groups=[private], teacher=self.data['teacher'],
                                 revision=self.data['revision'], student=sid))

    def change(self, op, fields, revision, identity=None):
        """Проверка версии, изменение копии и одна запись для всей операции."""
        with self.lock:
            if self.data['revision'] != revision:
                raise RuntimeError('Журнал изменился. Проверьте новые данные и повторите действие.')
            draft = deepcopy(self.data)
            result = update(draft, op, fields, identity)
            draft['revision'] += 1
            main.save_data(draft)
            self.data = draft
            return result


def update(data, op, p, identity):
    if identity is not None:
        if op != 'answer':
            raise PermissionError('Это действие доступно преподавателю.')
        gid, sid = identity
        g = find(data['groups'], gid)
        find(g['students'], sid)
        _, marks, _ = modules(g)
        marks.send_answer(p['lesson'], sid, p['text'])
        return
    if op == 'answer':
        raise PermissionError('Ответ отправляется из кабинета студента.')
    if op == 'profile':
        data['teacher'] = field(p['name'], 70)
        return
    if op in ('add_group', 'rename_group'):
        name = field(p['name'], 32)
        gid = p['group'] if op == 'rename_group' else len(data['groups']) + 1
        if any(g['name'].casefold() == name.casefold() and g['id'] != gid for g in data['groups']):
            raise ValueError('Группа с таким названием уже есть.')
        if op == 'add_group':
            data['groups'].append(new_group(gid, name))
        else:
            find(data['groups'], gid)['name'] = name
        return gid
    g = find(data['groups'], p['group'])
    schedule, marks, notices = modules(g)
    if op == 'student':
        name = field(p['name'], 72)
        if p.get('student'):
            find(g['students'], p['student'])['name'] = name
        else:
            sid = max((s['id'] for s in g['students']), default=100) + 1
            g['students'].append(dict(id=sid, name=name))
            for lesson in g['lessons']:
                hw = lesson['homework']
                if hw and hw['due'] >= date.today().isoformat():
                    text = f"{lesson['subject']}: {hw['text']} Срок: {hw['due']}."
                    notices.set_message(lesson['id'], sid, 'homework', text)
        return
    if op == 'add_lesson':
        item = schedule.add_lesson(p['date'], p['time'], field(p['subject'], 70))
        item.update(room=field(p.get('room', ''), 48, False), topic=field(p.get('topic',''), 130, False))
        return item['id']
    lid = p['lesson']
    lesson = schedule.get_lesson(lid)
    if op == 'edit_lesson':
        check_format(p['date'], '%Y-%m-%d', '2026-11-23')
        check_format(p['time'], '%H:%M', '09:00')
        if any(x['id'] != lid and x['date'] == p['date'] and x['time'] == p['time'] for x in g['lessons']):
            raise ValueError('На это время уже есть занятие.')
        lesson.update(date=p['date'], time=p['time'], subject=field(p['subject'],70),
                      topic=field(p.get('topic',''),130,False), room=field(p.get('room',''),48,False))
        if lesson['homework']:
            schedule.set_homework(lid, **lesson['homework'])
        for row in g['marks']:
            if row['lesson_id'] == lid and row['attendance'] == 'Отсутствовал':
                marks.set_attendance(lid, row['student_id'], row['attendance'])
        return lid
    if op == 'delete_lesson':
        if lesson['homework'] or any(row['lesson_id']==lid for row in g['marks']):
            raise ValueError('Можно удалить только занятие без задания и отметок.')
        g['lessons'].remove(lesson)
    elif op == 'homework':
        schedule.set_homework(lid, field(p['text'], 1600, False), p['due'])
    elif op == 'attendance':
        sid = p['student']
        find(g['students'],sid)
        if p['status'] is None:
            row = marks.get_record(lid, sid)
            if row:
                row['attendance'] = None
                notices.set_message(lid, sid, 'absence', None)
        else:
            marks.set_attendance(lid, sid, p['status'])
    elif op == 'fill':
        for student in g['students']:
            sid = student['id']
            if not (marks.get_record(lid, sid) or {}).get('attendance'):
                marks.set_attendance(lid, sid, 'Присутствовал')
    elif op == 'review':
        find(g['students'], p['student'])
        marks.review(lid, p['student'], p['status'], p.get('grade'), p.get('comment',''))
    else:
        raise ValueError('Неизвестная операция.')
