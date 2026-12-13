class Marks:
    def __init__(self, data, schedule, notices):
        self.data = data
        self.schedule = schedule
        self.notices = notices

    def get_record(self, lesson_id, student_id):
        for row in self.data["marks"]:
            if row["lesson_id"] == lesson_id and row["student_id"] == student_id:
                return row
        return None

    def _record(self, lesson_id, student_id):
        if type(student_id) is not int or not any(s["id"] == student_id for s in self.data["students"]):
            raise ValueError("Студент не найден.")
        row = self.get_record(lesson_id, student_id)
        if row is None:
            row = {"lesson_id": lesson_id, "student_id": student_id,
                   "attendance": None, "submission": None, "grade": None}
            self.data["marks"].append(row)
        return row

    def set_attendance(self, lesson_id, student_id, status):
        lesson = self.schedule.get_lesson(lesson_id)
        if status not in ("Присутствовал", "Отсутствовал"):
            raise ValueError("Выберите допустимую отметку посещаемости.")
        row = self._record(lesson_id, student_id)
        row["attendance"] = status
        message = None
        if status == "Отсутствовал":
            message = f'Отмечен пропуск: {lesson["date"]}, {lesson["subject"]}.'
        self.notices.set_message(lesson_id, student_id, "absence", message)
        return row

    def set_homework_result(self, lesson_id, student_id, status, grade=None):
        lesson = self.schedule.get_lesson(lesson_id)
        if lesson["homework"] is None:
            raise ValueError("Сначала выдайте задание.")
        if status not in ("Сдано", "Не сдано"):
            raise ValueError("Выберите допустимый результат сдачи.")
        if grade is not None:
            if status != "Сдано" or type(grade) is not int or grade not in (2, 3, 4, 5):
                raise ValueError("Оценку 2-5 можно поставить только за сданную работу.")
        row = self._record(lesson_id, student_id)
        row["submission"] = status
        row["grade"] = grade
        return row
