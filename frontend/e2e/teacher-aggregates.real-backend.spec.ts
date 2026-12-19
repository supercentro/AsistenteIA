import { expect, test } from '@playwright/test'
import { hasCredentials, signIn } from './support/syntheticWorld.ts'

/**
 * The teacher's aggregate pages on the disposable verification stack (switches activity, topics and signals
 * on; five approved synthetic students; activity moved into ended weeks by the harness). Subject: "EAV Bases
 * de Datos". Skipped unless E2E_REAL_BACKEND=1 and the teacher credentials are given. The session lives in
 * memory, so every move is a link or "back" inside the application, never a reload.
 */
test.describe('teacher aggregates on the real backend', () => {
  test.skip(!hasCredentials('TEACHER'), 'needs E2E_REAL_BACKEND=1 and the teacher credentials')

  test('activity, topics, signals and suggestions show only aggregates and no student', async ({
    page,
  }) => {
    await signIn(page, 'TEACHER')
    await page.getByRole('link', { name: 'EAV Bases de Datos' }).click()
    const noStudent = async () => expect(page.locator('body')).not.toContainText('@eav.example.com')

    await page.getByRole('link', { name: 'Ver actividad' }).click()
    await expect(
      page.getByRole('heading', { level: 1, name: 'Actividad de la asignatura' }),
    ).toBeVisible()
    await expect(page.getByText('Estudiantes inscriptos')).toBeVisible()
    await expect(page.getByRole('table', { name: 'Preguntas por semana' })).toBeVisible()
    await noStudent()

    await page.getByRole('link', { name: 'Ver temas más consultados' }).click()
    await expect(
      page.getByRole('heading', { level: 1, name: 'Temas más consultados' }),
    ).toBeVisible()
    await noStudent()

    await page.goBack()
    await page.goBack()
    await page.getByRole('link', { name: 'Ver temas para revisar' }).click()
    await expect(page.getByRole('heading', { level: 1, name: 'Temas para revisar' })).toBeVisible()
    await noStudent()

    await page.goBack()
    await page.getByRole('link', { name: 'Ver sugerencias para la clase' }).click()
    await expect(
      page.getByRole('heading', { level: 1, name: 'Sugerencias para la clase' }),
    ).toBeVisible()
    await noStudent()
  })
})
