"""What an enrolled student practises with (change `student-practice-questions`).

Read only. It receives no answer: the answers are checked in the browser and never leave it.
"""

import uuid

from app.core.errors import NotFoundError
from app.models.practice import PracticeQuestion
from app.repositories.student_practice_repository import StudentPracticeRepository
from app.schemas.practice import (
    PracticeQuestionTopic,
    PracticeSourceView,
    StudentPracticeDocument,
    StudentPracticeDocumentList,
    StudentPracticeQuestion,
    StudentPracticeQuestionList,
)

# Same length as the fragment of a cited chat answer.
SNIPPET_LENGTH = 300


class StudentPracticeService:
    def __init__(self, questions: StudentPracticeRepository) -> None:
        self._questions = questions

    def documents(
        self, *, student_id: uuid.UUID, subject_id: uuid.UUID
    ) -> StudentPracticeDocumentList:
        if not self._questions.is_enrolled(student_id=student_id, subject_id=subject_id):
            raise NotFoundError("Subject not found")
        rows = self._questions.documents(student_id=student_id, subject_id=subject_id)
        return StudentPracticeDocumentList(
            items=[
                StudentPracticeDocument(document_id=i, filename=name, question_count=count)
                for i, name, count in rows
            ]
        )

    def questions(
        self, *, student_id: uuid.UUID, subject_id: uuid.UUID, document_id: uuid.UUID
    ) -> StudentPracticeQuestionList:
        rows = self._questions.questions(
            student_id=student_id, subject_id=subject_id, document_id=document_id
        )
        if not rows:
            # Not enrolled, another subject, unknown, or nothing published: one same answer.
            raise NotFoundError("Document not found")
        sources = self._questions.sources(
            subject_id=subject_id,
            question_ids=[question.id for question, _ in rows],
            length=SNIPPET_LENGTH,
        )
        return StudentPracticeQuestionList(
            filename=rows[0][1],
            items=[_view(question, sources.get(question.id, [])) for question, _ in rows],
        )


def _view(
    question: PracticeQuestion, sources: list[tuple[int | None, str]]
) -> StudentPracticeQuestion:
    topic = None
    if (
        question.topic_title is not None
        and question.topic_start_page is not None
        and question.topic_end_page is not None
    ):
        topic = PracticeQuestionTopic(
            title=question.topic_title,
            start_page=question.topic_start_page,
            end_page=question.topic_end_page,
        )
    return StudentPracticeQuestion(
        id=question.id,
        revision=question.revision,
        text=question.text,
        options=list(question.options),
        correct_option=question.correct_option,
        explanation=question.explanation,
        topic=topic,
        sources=[PracticeSourceView(page_number=page, snippet=text) for page, text in sources],
    )
