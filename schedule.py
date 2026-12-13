from datetime import datetime


def check_format(value, pattern, example):
    """Сравнение с обратным форматированием проверяет и ведущие нули."""
    try:
        parsed = datetime.strptime(value, pattern)
        if parsed.strftime(pattern) == value:
            return
    except (ValueError, TypeError):
        pass
    raise ValueError(f"Проверьте дату или время. Пример ввода: {example}.")


class Schedule:
    def __init__(self, data, notices):
        self.data = data
        self.notices = notices

    def get_lesson(self, lesson_id):
        for lesson in self.data["lessons"]:
            if type(lesson_id) is int and lesson["id"] == lesson_id:
                return lesson
        raise ValueError("Занятие не найдено.")

    def add_lesson(self, date, time, subject):
        check_format(date, "%Y-%m-%d", "2026-11-23")
        check_format(time, "%H:%M", "09:00")
        if not isinstance(subject, str) or not subject.strip():
            raise ValueError("Введите название предмета.")
        lessons = self.data["lessons"]
        if any(row["date"] == date and row["time"] == time for row in lessons):
            raise ValueError("На это время уже есть занятие.")
        number = max((row["id"] for row in lessons), default=0) + 1
        lesson = {"id": number, "date": date, "time": time,
                  "subject": subject.strip(), "homework": None}
        lessons.append(lesson)
        return lesson

    def set_homework(self, lesson_id, text, due):
        lesson = self.get_lesson(lesson_id)
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Введите текст задания.")
        check_format(due, "%Y-%m-%d", "2026-11-26")
        # Две проверенные даты формата ГГГГ-ММ-ДД можно сравнить как строки.
        if due < lesson["date"]:
            raise ValueError("Срок раньше даты занятия.")
        lesson["homework"] = {"text": text.strip(), "due": due}
        message = f'{lesson["subject"]}: {text.strip()} Срок: {due}.'
        for student in self.data["students"]:
            self.notices.set_message(lesson_id, student["id"], "homework", message)
        return lesson
