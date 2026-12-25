import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { SidebarState } from './components/SidebarState'
import { LoadingState } from './components/LoadingState'
import { RedirectIfAuthenticated } from './components/RedirectIfAuthenticated'
import { RequireAuth } from './components/RequireAuth'
import { RequireConsent } from './components/RequireConsent'
import { RequireRole } from './components/RequireRole'
import { RoleHome } from './components/RoleHome'
import {
  aiQualityDashboardEnabled,
  llmUsageDashboardEnabled,
  learningProgressEnabled,
  practiceHistoryEnabled,
  practiceQuestionsEnabled,
  studentPracticeEnabled,
  teacherActivityEnabled,
  teacherRecommendationsEnabled,
  teacherSignalsEnabled,
  teacherTopicsEnabled,
} from './lib/features'
import { strings } from './lib/strings.es'

// Each area is its own chunk: a visitor does not download screens they cannot open.
const LoginPage = lazy(() => import('./pages/LoginPage'))
const RegisterPage = lazy(() => import('./pages/RegisterPage'))
const PrivacyPage = lazy(() => import('./pages/PrivacyPage'))
const ConsentPage = lazy(() => import('./pages/ConsentPage'))
const SubjectsPage = lazy(() => import('./pages/SubjectsPage'))
const TeacherSubjectPage = lazy(() => import('./pages/TeacherSubjectPage'))
const TeacherMaterialsPage = lazy(() => import('./pages/TeacherMaterialsPage'))
const TeacherActivityPage = lazy(() => import('./pages/TeacherActivityPage'))
const TeacherTopicsPage = lazy(() => import('./pages/TeacherTopicsPage'))
const DocumentTopicsPage = lazy(() => import('./pages/DocumentTopicsPage'))
const TeacherSignalsPage = lazy(() => import('./pages/TeacherSignalsPage'))
const TeacherRecommendationsPage = lazy(() => import('./pages/TeacherRecommendationsPage'))
const PracticeQuestionsPage = lazy(() => import('./pages/PracticeQuestionsPage'))
const StudentPracticePage = lazy(() => import('./pages/StudentPracticePage'))
const PracticeHistoryPage = lazy(() => import('./pages/PracticeHistoryPage'))
const PracticeOverviewPage = lazy(() => import('./pages/PracticeOverviewPage'))
const PracticeEvolutionPage = lazy(() => import('./pages/PracticeEvolutionPage'))
const ChatPage = lazy(() => import('./pages/ChatPage'))
const AccountPage = lazy(() => import('./pages/AccountPage'))
const AdminHomePage = lazy(() => import('./pages/AdminHomePage'))
const AdminUsagePage = lazy(() => import('./pages/AdminUsagePage'))
const AdminQualityPage = lazy(() => import('./pages/AdminQualityPage'))
const NotFoundPage = lazy(() => import('./pages/NotFoundPage'))

export default function App() {
  return (
    <Suspense fallback={<LoadingState label={strings.states.loading} />}>
      <Routes>
        <Route element={<RedirectIfAuthenticated />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>
        <Route path="/privacy" element={<PrivacyPage />} />
        <Route element={<RequireAuth />}>
          <Route path="/" element={<RoleHome />} />
          <Route path="/consent" element={<ConsentPage />} />
          <Route element={<SidebarState />}>
            {/* Outside the consent gate: a held student may withdraw or delete from here. */}
            <Route element={<AppShell />}>
              <Route element={<RequireRole roles={['student', 'teacher']} />}>
                <Route path="/account" element={<AccountPage />} />
              </Route>
            </Route>
            <Route element={<RequireConsent />}>
              <Route element={<AppShell />}>
                <Route element={<RequireRole roles={['student', 'teacher']} />}>
                  <Route path="/subjects" element={<SubjectsPage />} />
                </Route>
                <Route element={<RequireRole roles={['teacher']} />}>
                  <Route path="/subjects/:subjectId" element={<TeacherSubjectPage />} />
                  <Route path="/subjects/:subjectId/documents" element={<TeacherMaterialsPage />} />
                  {practiceQuestionsEnabled() ? (
                    <Route
                      path="/subjects/:subjectId/documents/:documentId/practice"
                      element={<PracticeQuestionsPage />}
                    />
                  ) : null}
                  {teacherActivityEnabled() ? (
                    <Route path="/subjects/:subjectId/activity" element={<TeacherActivityPage />} />
                  ) : null}
                  {teacherTopicsEnabled() ? (
                    <>
                      <Route
                        path="/subjects/:subjectId/activity/topics"
                        element={<TeacherTopicsPage />}
                      />
                      <Route
                        path="/subjects/:subjectId/documents/:documentId/topics"
                        element={<DocumentTopicsPage />}
                      />
                    </>
                  ) : null}
                  {teacherSignalsEnabled() ? (
                    <Route
                      path="/subjects/:subjectId/activity/signals"
                      element={<TeacherSignalsPage />}
                    />
                  ) : null}
                  {teacherRecommendationsEnabled() ? (
                    <Route
                      path="/subjects/:subjectId/activity/recommendations"
                      element={<TeacherRecommendationsPage />}
                    />
                  ) : null}
                </Route>
                <Route element={<RequireRole roles={['admin']} />}>
                  <Route path="/admin" element={<AdminHomePage />} />
                  {llmUsageDashboardEnabled() ? (
                    <Route path="/admin/usage" element={<AdminUsagePage />} />
                  ) : null}
                  {aiQualityDashboardEnabled() ? (
                    <Route path="/admin/quality" element={<AdminQualityPage />} />
                  ) : null}
                </Route>
                <Route element={<RequireRole roles={['student']} />}>
                  <Route path="/subjects/:subjectId/chat" element={<ChatPage />} />
                  {practiceHistoryEnabled() ? (
                    <>
                      <Route
                        path="/subjects/:subjectId/practice-history"
                        element={<PracticeHistoryPage />}
                      />
                      <Route
                        path="/subjects/:subjectId/practice-history/:attemptId"
                        element={<PracticeHistoryPage />}
                      />
                    </>
                  ) : null}
                  {learningProgressEnabled() ? (
                    <>
                      <Route path="/practice-overview" element={<PracticeOverviewPage />} />
                      <Route
                        path="/subjects/:subjectId/practice-evolution/:documentId"
                        element={<PracticeEvolutionPage />}
                      />
                    </>
                  ) : null}
                  {studentPracticeEnabled() ? (
                    <>
                      <Route
                        path="/subjects/:subjectId/practice"
                        element={<StudentPracticePage />}
                      />
                      <Route
                        path="/subjects/:subjectId/practice/:documentId"
                        element={<StudentPracticePage />}
                      />
                    </>
                  ) : null}
                </Route>
              </Route>
            </Route>
          </Route>
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Suspense>
  )
}
