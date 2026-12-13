class Notifications:
    def __init__(self, data):
        self.data = data

    def set_message(self, lesson_id, student_id, kind, text):
        """У одной пары, одного студента и одной причины может быть одно сообщение."""
        messages = self.data["notifications"]
        for message in messages:
            if (message["lesson_id"], message["student_id"], message["kind"]) == (lesson_id, student_id, kind):
                if text is None:
                    messages.remove(message)
                else:
                    message["text"] = text
                return
        if text is not None:
            messages.append({"lesson_id": lesson_id, "student_id": student_id,
                             "kind": kind, "text": text})

    def for_student(self, student_id):
        return [m for m in self.data["notifications"] if m["student_id"] == student_id]
