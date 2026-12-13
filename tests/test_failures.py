"""Проверка отказов внутри работающего сеанса с учебной копией журнала."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import main
from marks import Marks
from notifications import Notifications
from schedule import Schedule


class FailureTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "journal.json"
        change_path = patch.object(main, "DATABASE", self.file)
        change_path.start()
        self.addCleanup(change_path.stop)
        self.data = main.load_data()
        self.notices = Notifications(self.data)
        self.schedule = Schedule(self.data, self.notices)
        self.marks = Marks(self.data, self.schedule, self.notices)
        self.actions = {"attendance": self.marks.set_attendance,
                        "homework": self.schedule.set_homework}
        main.save_data(self.data)
        self.before = deepcopy(self.data)
        self.old_bytes = self.file.read_bytes()

    def check_failure(self, action, params):
        reply = main.execute({"action": action, "params": params}, self.data, self.actions)
        self.assertFalse(reply["ok"])
        self.assertTrue(reply["error"])
        self.assertEqual(self.data, self.before)
        self.assertEqual(self.file.read_bytes(), self.old_bytes)

    def set_task(self):
        return main.execute({"action": "homework", "params": self.task_params()},
                            self.data, self.actions)

    def task_params(self):
        return {"lesson_id": 1, "text": "Задание", "due": "2026-11-26"}

    def test_white_schedule_offline(self):
        with patch.object(self.schedule, "get_lesson", side_effect=OSError("Расписание недоступно")):
            self.check_failure("attendance", {"lesson_id": 1, "student_id": 102,
                                             "status": "Отсутствовал"})

    def test_white_marks_offline(self):
        with patch.dict(self.actions, {"attendance": unittest.mock.Mock(
                side_effect=OSError("Модуль отметок недоступен"))}):
            self.check_failure("attendance", {"lesson_id": 1, "student_id": 102,
                                             "status": "Отсутствовал"})
        self.assertTrue(self.set_task()["ok"])

    def test_white_notices_offline(self):
        original = self.notices.set_message
        calls = []
        def stop_on_second(*args):
            calls.append(args)
            if len(calls) == 2:
                raise OSError("Уведомления недоступны")
            return original(*args)
        with patch.object(self.notices, "set_message", side_effect=stop_on_second):
            self.check_failure("homework", self.task_params())
        self.assertEqual(len(calls), 2)
        self.assertTrue(self.set_task()["ok"])
        self.assertEqual(len(self.data["notifications"]), 3)

    def test_white_disk_error(self):
        with patch.object(Path, "replace", side_effect=OSError("Ошибка записи")):
            self.check_failure("homework", self.task_params())
        self.assertTrue(self.set_task()["ok"])
        self.assertEqual(len(json.loads(self.file.read_text(encoding="utf-8"))["notifications"]), 3)
