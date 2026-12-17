#!/bin/bash
# Mutation checks: each one edits the copy in /work (never the worktree), runs the targeted tests, and expects a failure.
export MSYS_NO_PATHCONV=1
base="postgresql+psycopg://ci:ci_password_not_a_secret@alrcheck-db:5432"
sync() { docker exec alrcheck-py bash -c "rm -rf /work && mkdir /work && cd /src && tar --exclude=node_modules --exclude=.venv --exclude=.git -cf - . | tar -xf - -C /work"; }
t() { docker exec -w /work/backend -e UV_PROJECT_ENVIRONMENT=/venv -e DATABASE_URL="$base/asistenteia_app" -e TEST_DATABASE_URL="$base/asistenteia_test" alrcheck-py uv run --frozen --extra ingestion pytest -p no:cacheprovider -q tests/unit/test_practice_recommendations.py tests/integration/test_practice_recommendations_api.py 2>&1 | grep -E "passed|failed|^FAILED" | head -6; }
mut() { # name file python-replace(old,new)
  sync
  docker exec -i -w /work/backend alrcheck-py python - "$2" "$3" "$4" <<'PY'
import sys
p,o,n=sys.argv[1:4]
s=open(p).read()
assert s.count(o)>=1,(p,o)
open(p,'w').write(s.replace(o,n,1))
PY
  echo "== MUTATION: $1"; t
}
echo "== BASELINE (no mutation)"; sync; t
mut "student filter removed from the latest answers" app/repositories/practice_attempt_repository.py "                PracticeAttempt.student_id == student_id,
                PracticeAttempt.subject_id == subject_id,
                PracticeQuestion.subject_id == subject_id," "                PracticeAttempt.subject_id == subject_id,
                PracticeQuestion.subject_id == subject_id,"
mut "published-state condition removed from the latest answers" app/repositories/practice_attempt_repository.py "                PracticeQuestion.state == QuestionState.PUBLISHED,
            )
            .distinct(PracticeAttemptAnswer.question_id)" "            )
            .distinct(PracticeAttemptAnswer.question_id)"
mut "student filter removed from the answered subquery of the coverage" app/repositories/practice_attempt_repository.py "            .join(PracticeAttempt, PracticeAttempt.id == PracticeAttemptAnswer.attempt_id)
            .where(
                PracticeAttempt.student_id == student_id,
                PracticeAttempt.subject_id == subject_id,
            )
            .distinct()
            .subquery()
        )
        practised" "            .join(PracticeAttempt, PracticeAttempt.id == PracticeAttemptAnswer.attempt_id)
            .where(
                PracticeAttempt.subject_id == subject_id,
            )
            .distinct()
            .subquery()
        )
        practised"
mut "enrolment check removed" app/services/practice_recommendation_service.py "if not self._attempts.is_enrolled(student_id=student.id, subject_id=subject_id):" "if False:"
mut "revision rule of the coverage removed" app/repositories/practice_attempt_repository.py "                & (answered.c.revision == PracticeQuestion.revision),
            )
            .outerjoin(practised" "            )
            .outerjoin(practised"
mut "minimum of 3 questions lowered to 1" app/services/practice_progress.py "MIN_ANSWERS_TO_REINFORCE = 3" "MIN_ANSWERS_TO_REINFORCE = 1"
mut "nothing-without-saved-practice rule removed" app/services/practice_recommendations.py "    if attempts == 0:
        return [], 0" "    pass"
mut "cap of 5 removed" app/services/practice_recommendations.py "MAX_ITEMS = 5" "MAX_ITEMS = 50"
mut "start and continue are not told apart" app/services/practice_recommendations.py 'kind="continue" if document.practised else "start"' 'kind="continue"'
mut "unpublished questions are not excluded" app/repositories/practice_attempt_repository.py "                PracticeQuestion.state == QuestionState.PUBLISHED,
            )
            .group_by(Document.id, Document.filename)" "            )
            .group_by(Document.id, Document.filename)"
