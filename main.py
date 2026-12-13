from contextlib import contextmanager
from copy import deepcopy
import json
import os
import sys
from pathlib import Path

from marks import Marks
from notifications import Notifications
from schedule import Schedule

FOLDER = Path(__file__).resolve().parent
DATABASE = FOLDER / "journal.json"


# Обозначения студентов в файлах раннего прототипа.
OLD_IDS = {"S01": 101, "S02": 102, "S03": 103}


@contextmanager
def journal_session():
    """Один открытый журнал за раз. ОС снимает блокировку при закрытии файла."""
    with DATABASE.with_suffix(".lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                if lock.tell() == 0:
                    lock.write(b"0")
                    lock.flush()
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError("Не удалось открыть журнал для записи. Проверьте другое окно и права папки.") from error
        yield


def load_data():
    source = DATABASE if DATABASE.exists() else FOLDER / "demo.json"
    with source.open(encoding="utf-8") as file:
        data = json.load(file)
    keys = ("students", "lessons", "marks", "notifications")
    if not isinstance(data, dict) or not all(isinstance(data.get(k), list) for k in keys):
        raise ValueError("В файле журнала отсутствуют нужные списки.")
    for section, key in (("students", "id"), ("marks", "student_id"),
                         ("notifications", "student_id")):
        for row in data[section]:
            if isinstance(row[key], str) and row[key] in OLD_IDS:
                row[key] = OLD_IDS[row[key]]
    return data


def save_data(data):
    # Записываем целиком. Рабочий файл заменяется только после закрытия временного.
    temporary = DATABASE.with_suffix(".tmp")
    try:
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        temporary.replace(DATABASE)
    finally:
        temporary.unlink(missing_ok=True)


def execute(request, data, actions):
    if not isinstance(request, dict):
        return {"ok": False, "error": "Запрос должен быть объектом."}
    action = request.get("action")
    params = request.get("params")
    if not isinstance(action, str) or action not in actions or not isinstance(params, dict):
        return {"ok": False, "error": "Проверьте имя операции и объект params."}
    # Снимок нужен, чтобы после отказа открытое меню не показывало половину операции.
    before = deepcopy(data)
    code = params.get("student_id")
    if isinstance(code, str) and code in OLD_IDS:
        params = dict(params, student_id=OLD_IDS[code])
    try:
        result = actions[action](**params)
        save_data(data)
    except (TypeError, ValueError, OSError) as error:
        data.clear()
        data.update(before)
        if isinstance(error, TypeError):
            reason = "Проверьте поля запроса."
        elif isinstance(error, OSError):
            reason = f"Операция не сохранена: {error}"
        else:
            reason = str(error)
        return {"ok": False, "error": reason}
    return {"ok": True, "result": result}


def show_lessons(data):
    for lesson in sorted(data["lessons"], key=lambda row: (row["date"], row["time"])):
        print(f'  {lesson["id"]}. {lesson["date"]} {lesson["time"]} - {lesson["subject"]}')
        hw = lesson["homework"]
        if hw:
            print(f'     Задание: {hw["text"]} | Срок: {hw["due"]}')


def choose_student(data):
    for student in data["students"]:
        print(f'  {student["id"]} - {student["name"]}')
    value = input("Код студента: ").strip()
    if not value.isdecimal():
        raise ValueError("Введите числовой код студента.")
    student_id = int(value)
    if not any(s["id"] == student_id for s in data["students"]):
        raise ValueError("Студент не найден.")
    return student_id


def choose_lesson(data, schedule):
    show_lessons(data)
    value = input("Номер занятия: ").strip()
    if not value.isdecimal():
        raise ValueError("Введите номер занятия.")
    return schedule.get_lesson(int(value))["id"]


def show_record(row):
    row = row or {}
    attendance = row.get("attendance") or "нет отметки"
    submission = row.get("submission") or "нет отметки"
    grade = row.get("grade") or "-"
    print(f"     Посещаемость: {attendance} | Сдача: {submission} | Оценка: {grade}")


def teacher_action(choice, data, schedule, marks, actions):
    if choice == "1":
        name = "add_lesson"
        fields = {"date": input("Дата (ГГГГ-ММ-ДД): "), "time": input("Время (ЧЧ:ММ): "),
                  "subject": input("Предмет: ")}
    else:
        lesson_id = choose_lesson(data, schedule)
        fields = {"lesson_id": lesson_id}
    if choice == "2":
        name = "attendance"
        fields["student_id"] = choose_student(data)
        value = input("1 - Присутствовал, 2 - Отсутствовал: ").strip()
        fields["status"] = {"1": "Присутствовал", "2": "Отсутствовал"}.get(value)
    elif choice == "3":
        name = "homework"
        fields["text"] = input("Текст задания: ")
        fields["due"] = input("Срок (ГГГГ-ММ-ДД): ").strip()
    elif choice == "4":
        name = "submission"
        fields["student_id"] = choose_student(data)
        value = input("1 - Сдано, 2 - Не сдано: ").strip()
        fields["status"] = {"1": "Сдано", "2": "Не сдано"}.get(value)
        if value == "1":
            grade = input("Оценка (2-5) или Enter, чтобы пропустить: ").strip()
            if grade and not grade.isdecimal():
                raise ValueError("Введите целую оценку от 2 до 5.")
            fields["grade"] = int(grade) if grade else None
    elif choice == "5":
        for student in data["students"]:
            print(student["name"])
            show_record(marks.get_record(lesson_id, student["id"]))
        return
    response = execute({"action": name, "params": fields}, data, actions)
    print("Сохранено." if response["ok"] else response["error"])


def teacher_menu(data, schedule, marks, actions):
    while True:
        print("\n1 - Добавить занятие\n2 - Отметить посещаемость\n3 - Выдать или уточнить задание")
        print("4 - Отметить сдачу\n5 - Журнал занятия\n0 - Назад")
        choice = input("Выбор: ").strip()
        if choice == "0":
            return
        if choice not in ("1", "2", "3", "4", "5"):
            print("Выберите пункт от 0 до 5.")
            continue
        try:
            teacher_action(choice, data, schedule, marks, actions)
        except ValueError as error:
            print(error)


def student_card(data, marks, notices):
    student_id = choose_student(data)
    for lesson in sorted(data["lessons"], key=lambda row: (row["date"], row["time"])):
        print(f'{lesson["date"]} {lesson["time"]} - {lesson["subject"]}')
        hw = lesson["homework"]
        if hw:
            print(f'     Задание: {hw["text"]} | Срок: {hw["due"]}')
        show_record(marks.get_record(lesson["id"], student_id))
    print("Мои уведомления")
    messages = notices.for_student(student_id)
    for message in messages:
        print("  •", message["text"])
    if not messages:
        print("  Уведомлений нет.")


def main():
    data = load_data()
    notices = Notifications(data)
    schedule = Schedule(data, notices)
    marks = Marks(data, schedule, notices)
    actions = {"add_lesson": schedule.add_lesson, "homework": schedule.set_homework,
               "attendance": marks.set_attendance, "submission": marks.set_homework_result}
    if len(sys.argv) > 1:
        if len(sys.argv) != 3 or sys.argv[1] != "--request":
            raise ValueError("Пример запуска: python main.py --request example.json")
        with open(sys.argv[2], encoding="utf-8-sig") as file:
            response = execute(json.load(file), data, actions)
        print(json.dumps(response, ensure_ascii=False, indent=2))
        return
    while True:
        print("\nЖурнал группы 1041/9\n1 - Расписание   2 - Преподаватель   3 - Карточка студента   0 - Выход")
        choice = input("Выбор: ").strip()
        try:
            if choice == "0":
                return
            if choice == "1":
                show_lessons(data)
            elif choice == "2":
                teacher_menu(data, schedule, marks, actions)
            elif choice == "3":
                student_card(data, marks, notices)
            else:
                print("Выберите пункт от 0 до 3.")
        except ValueError as error:
            print(error)


if __name__ == "__main__":
    try:
        with journal_session():
            main()
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f"Ошибка работы с файлом или его форматом: {error}", file=sys.stderr)
        sys.exit(1)
    except (KeyboardInterrupt, EOFError):
        print("\nВыход.")
