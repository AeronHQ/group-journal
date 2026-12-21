"""Проверки сетевого интерфейса с отдельным временным журналом."""
import http.client
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

import main
from desktop import Service


class DesktopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'book.json'
        self.enterContext(patch.object(main, 'DATABASE', self.path))
        self.server = Service()
        self.addCleanup(self.server.close)
        self.port = urlsplit(self.server.home).port
        self.teacher = self.server.teacher

    def request(self, method, path, key, fields=None, code=200):
        connection = http.client.HTTPConnection('127.0.0.1', self.port, timeout=8)
        try:
            headers = {'Authorization':'Bearer '+key,'Content-Type':'application/json'}
            body = None
            if fields is not None:
                data = dict(group=1, revision=self.server.book.data['revision'])
                data.update(fields)
                body = json.dumps(data).encode()
            connection.request(method, '/api/'+path, body, headers)
            response = connection.getresponse()
            result = json.loads(response.read())
            self.assertEqual(response.status, code, result)
            return result
        finally:
            connection.close()

    def invite(self, student=102):
        reply = self.request('POST','invites',self.teacher,dict(student=student))
        return urlsplit(reply['url']).fragment

    def test_06_private_access(self):
        key = self.invite()
        group = self.request('GET','state',key)['groups'][0]
        self.assertEqual([s['id'] for s in group['students']], [102])
        for name in ('marks','notifications'):
            self.assertTrue(all(row['student_id']==102 for row in group[name]))
        self.request('PUT','review',key,dict(lesson=1, student=102, grade=5),403)
        self.request('GET','state','unknown',code=403)
        self.request('DELETE','invites',self.teacher,{})
        self.request('GET','state',key,code=403)

    def test_07_submit_and_grade(self):
        key = self.invite()
        self.request('PUT','answer',key,dict(lesson=1,text='Ответ',student=101))
        data = self.request('GET','state',self.teacher)
        row = next(x for x in data['groups'][0]['marks'] if x['student_id']==102 and x['lesson_id']==1)
        self.assertEqual((row['answer'], row['submission']),('Ответ','На проверке'))
        self.request('PUT','review',self.teacher,dict(lesson=1,student=102,status='Сдано',grade=5,comment='Верно'))
        group = self.request('GET','state',key)['groups'][0]
        grade = next(x for x in group['marks'] if x['lesson_id']==1)
        self.assertEqual((grade['grade'],grade['comment']),(5,'Верно'))
        self.assertEqual(len([m for m in group['notifications'] if m['kind']=='review']),1)
        self.request('PUT','answer',key,dict(lesson=1,text='Подмена'),400)

    def test_08_attendance_fill(self):
        self.request('PUT','attendance',self.teacher,dict(lesson=1,student=102,status='Отсутствовал'))
        self.request('POST','fill',self.teacher,dict(lesson=1))
        rows = self.server.book.data['groups'][0]['marks']
        saved = [x for x in rows if x['lesson_id']==1]
        self.assertEqual(len(saved),8)
        self.assertEqual(sorted(x['student_id'] for x in saved if x['attendance']=='Отсутствовал'),[102,103])

    def test_09_rollback(self):
        original = self.path.read_bytes()
        with patch.object(Path,'replace',side_effect=OSError('Сбой')):
            self.request('PUT','attendance',self.teacher,dict(lesson=1,student=102,status='Отсутствовал'),500)
        self.assertEqual(self.path.read_bytes(),original)
        self.assertEqual(self.server.book.data,json.loads(original.decode()))

    def test_10_two_clients(self):
        revision = self.server.book.data['revision']
        self.request('PUT','answer',self.invite(),dict(lesson=1,text='Ответ'))
        self.request('PUT','review',self.teacher,dict(lesson=1,student=102,status='Сдано',
                     grade=5,revision=revision),409)
        self.assertEqual(self.server.book.data['revision'],revision+1)

    def test_11_group_isolation(self):
        key = self.invite()
        new = self.request('POST','groups',self.teacher,dict(name='Новая группа'))['result']
        self.request('POST','students',self.teacher,dict(name='Новый студент',group=new))
        self.assertEqual(len(self.request('GET','state',key)['groups']),1)
        self.assertEqual(len(self.server.book.data['groups'][1]['students']),1)
        self.assertEqual(len(self.server.book.data['groups'][0]['students']),8)

    def test_12_resubmit(self):
        key = self.invite()
        self.request('PUT','answer',key,dict(lesson=1,text='Первая попытка'))
        self.request('PUT','review',self.teacher,dict(lesson=1,student=102,status='Не сдано',comment='Добавить ключи'))
        self.request('PUT','answer',key,dict(lesson=1,text='Исправлено'))
        row = next(x for x in self.server.book.data['groups'][0]['marks']
                   if x['student_id']==102 and x['lesson_id']==1)
        self.assertEqual((row['submission'],row['answer']),('На проверке','Исправлено'))
