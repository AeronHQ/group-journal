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

    def send_answer(self, lesson_id, student_id, text):
        """Студент может отправить ответ, но не может поставить себе оценку."""
        lesson = self.schedule.get_lesson(lesson_id)
        if not lesson['homework']:
            raise ValueError("У занятия нет задания.")
        if not isinstance(text, str) or not text.strip() or len(text) > 4000:
            raise ValueError("Введите ответ длиной от 1 до 4000 символов.")
        row = self._record(lesson_id, student_id)
        if row['submission'] == "Сдано":
            raise ValueError("Преподаватель уже принял работу.")
        row.update(answer=text.strip(), submission="На проверке", grade=None)
        self.notices.set_message(lesson_id, student_id, "review", None)

    def review(self, lesson_id, student_id, status, grade, comment):
        """Фиксируем решение преподавателя и сообщаем его студенту."""
        if not isinstance(comment, str) or len(comment) > 800:
            raise ValueError("Сократите комментарий до 800 символов.")
        row = self.set_homework_result(lesson_id, student_id, status, grade)
        row['comment'] = comment.strip()
        title = self.schedule.get_lesson(lesson_id)['subject']
        result = 'Работа принята' if status == 'Сдано' else 'Работа не принята'
        if grade:
            result += f'. Оценка {grade}'
        self.notices.set_message(lesson_id, student_id, "review", f"{title}. {result}. {comment.strip()}")
