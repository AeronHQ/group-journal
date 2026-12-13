"""Пять проверок по отчёту. Ввод и результат проходят через меню или JSON-команду."""
import json
import os
from pathlib import Path
from shutil import copy2
import subprocess
import sys
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
TASK = "Составить схему из трёх таблиц"
NAMES = {101: "Алина Морозова", 102: "Илья Орлов", 103: "Денис Соколов"}


class JournalCases(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        for file in [*PROJECT.glob("*.py"), PROJECT / "demo.json"]:
            copy2(file, self.folder / file.name)

    def launch(self, args=(), keys=""):
        process = subprocess.run(
            [sys.executable, "main.py", *args], cwd=self.folder, input=keys,
            capture_output=True, encoding="utf-8", timeout=10,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        return process.stdout

    def request(self, action, **params):
        file = self.folder / "request.json"
        file.write_text(json.dumps({"action": action, "params": params},
                                   ensure_ascii=False), encoding="utf-8")
        return json.loads(self.launch(["--request", file.name]))

    def menu(self, *keys):
        return self.launch(keys="\n".join(map(str, (*keys, 0))) + "\n")

    def saved(self):
        file = self.folder / "journal.json"
        if not file.exists():
            file = self.folder / "demo.json"
        return json.loads(file.read_text(encoding="utf-8"))

    def card(self, student):
        return self.menu(3, student)

    def messages(self, student):
        card = self.card(student)
        self.assertIn("Мои уведомления", card)
        return [s.strip()[2:] for s in card.splitlines() if s.strip().startswith("• ")]

    def homework(self, date, text=TASK):
        return self.request("homework", lesson_id=1, text=text, due=date)

    def attendance(self, value):
        return self.request("attendance", lesson_id=1, student_id=102, status=value)

    def submission(self, grade):
        return self.request("submission", lesson_id=1, student_id=102,
                            status="Сдано", grade=grade)

    def test_01_schedule(self):
        data = {"date": "2026-11-25", "time": "09:00"}
        created = self.request("add_lesson", subject="Базы данных", **data)
        self.assertTrue(created["ok"], created)
        self.assertEqual(created["result"]["id"], 3)
        duplicate = self.request("add_lesson", subject="Программирование", **data)
        self.assertFalse(duplicate["ok"])
        self.assertIn("уже есть занятие", duplicate["error"])
        view = self.menu(1)
        self.assertEqual(view.count("2026-11-25 09:00"), 1)
        for line in ("2026-11-23 09:00", "2026-11-24 10:40", "2026-11-25 09:00"):
            self.assertIn(line, view)
        rows = [s.strip() for s in view.splitlines() if "2026-11-" in s]
        self.assertEqual(len(rows), 3)
        for row, subject in zip(rows, ["Базы данных", "Программирование", "Базы данных"]):
            self.assertIn(subject, row)
        print("ТК-01. Три пары, новый код 3. Второй ввод отклонён.")

    def test_02_attendance(self):
        for _ in range(2):
            reply = self.attendance("Отсутствовал")
            self.assertTrue(reply["ok"], reply)
        self.assertEqual(len(self.saved()["marks"]), 1)
        first = [len(self.messages(k)) for k in NAMES]
        self.assertEqual(first, [0, 1, 0])
        self.assertIn("пропуск", self.messages(102)[0])
        self.assertTrue(self.attendance("Присутствовал")["ok"])
        second = [len(self.messages(k)) for k in NAMES]
        self.assertEqual(second, [0, 0, 0])
        self.assertEqual(len(self.saved()["marks"]), 1)
        journal = self.menu(2, 5, 1, 0)
        self.assertIn("Посещаемость: Присутствовал", journal)
        print("ТК-02. Сообщения до исправления", first, "после", second)

    def test_03_homework(self):
        for due in ("2026-11-23", "2026-11-26"):
            self.assertTrue(self.homework(due)["ok"])
            self.assertIn(TASK, self.menu(1))
            self.assertIn(due, self.menu(1).split("Срок: ")[1].splitlines()[0])
            for student in NAMES:
                messages = self.messages(student)
                self.assertEqual(len(messages), 1)
                self.assertIn(due, messages[0])
                self.assertIn(TASK, messages[0])
        print("ТК-03. Одно задание и три сообщения со сроком 2026-11-26.")

    def test_04_invalid_homework(self):
        for due, text, part in [("2026-11-22", TASK, "Срок раньше"),
                                ("2026-11-26", "", "Введите текст")]:
            reply = self.homework(due, text)
            self.assertFalse(reply["ok"])
            self.assertIn(part, reply["error"])
            self.assertNotIn("Задание:", self.menu(1))
            self.assertEqual(self.saved()["notifications"], [])
            self.assertTrue(all(row["homework"] is None for row in self.saved()["lessons"]))
        print("ТК-04. Два отказа с разными причинами. Заданий и сообщений 0.")

    def test_05_submission(self):
        first = self.submission(5)
        self.assertFalse(first["ok"])
        self.assertEqual(first["error"].rstrip("."), "Сначала выдайте задание")
        self.assertIn("Сдача: нет отметки", self.card(102))
        self.assertTrue(self.homework("2026-11-26")["ok"])
        bad = self.submission(6)
        self.assertFalse(bad["ok"])
        self.assertIn("Сдача: нет отметки", self.card(102))
        self.assertTrue(self.submission(5)["ok"])
        self.assertTrue(self.attendance("Отсутствовал")["ok"])
        view = self.card(102)
        self.assertIn("Посещаемость: Отсутствовал | Сдача: Сдано | Оценка: 5", view)
        messages = self.messages(102)
        self.assertEqual(len(messages), 2)
        self.assertTrue(any(TASK in text for text in messages))
        self.assertTrue(any("пропуск" in text for text in messages))
        print("ТК-05. Два отказа, затем Отсутствовал / Сдано / 5 и два сообщения.")
