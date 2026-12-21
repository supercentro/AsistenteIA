# Task 5.1: existing tests touched by the shell, route and token changes (2026-12-21)

No behaviour assertion was removed. Each change keeps what the test checks and only says where to look.

| File | Change | Reason |
|---|---|---|
| `pages/ChatAsking.test.tsx` | the file name is read from `main bdi` | the navigation now also isolates the subject name |
| `pages/SubjectsPage.test.tsx` | buttons are read inside `main`; the expected lists drop "sign out" | sign out belongs to the frame |
| `pages/TeacherActivityPage.test.tsx`, `pages/PracticeQuestionsPage.test.tsx` | selectors are read inside `main` | the frame has the theme selector |
| `reviewFixes.test.tsx` | keyboard order: menu, collapse, subjects, account, theme, sign out | new shell |
| `pages/TeacherDocuments`, `TeacherUpload`, `TeacherReviewFixes` | open the materials route | the document list moved there |
| `pages/TeacherSubjectPage.test.tsx` | document tests open the materials route; on it the subject name is text under the "Materiales" heading; one test added for the name, description and way back of the subject page | same split |
| `pages/TeacherEnrollments.test.tsx` | "the rest of the page stays" is checked with the subject heading instead of a document name | the subject page no longer lists documents |
| `pages/PracticeQuestionsPage`, `TeacherTopicsPage` (document links) | open the materials route | the links are on the document list |
| `tests/designTokens.test.ts` | both themes; accent turquoise; `on-accent`/`danger` pairs replaced by `on-danger`/`danger`; more pairs; every component and page instead of a fixed list | new tokens |
| `tests/setup.ts` | the storage guard allows only the theme key with `light` or `dark` | approved theme choice |

Backend tests are not touched.
