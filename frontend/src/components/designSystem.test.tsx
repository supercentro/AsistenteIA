import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Link, MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { strings } from '../lib/strings.es'
import { AuthLayout } from './AuthLayout'
import { Button } from './Button'
import { Card } from './Card'
import { ConfirmPanel } from './ConfirmPanel'
import { PageHeader } from './PageHeader'

describe('Button variants', () => {
  it.each([
    ['danger', 'bg-danger'],
    ['ghost', 'bg-transparent'],
    ['secondary', 'bg-surface'],
    ['primary', 'bg-accent'],
  ] as const)('%s is styled as %s', (variant, expected) => {
    render(<Button variant={variant}>x</Button>)

    expect(screen.getByRole('button')).toHaveClass(expected, 'min-h-11')
  })
})

describe('ConfirmPanel', () => {
  it('shows the confirm control as destructive and the cancel control as secondary', async () => {
    render(
      <ConfirmPanel
        id="a"
        triggerLabel="abrir"
        question="pregunta"
        body="cuerpo"
        confirmLabel="confirmar"
        workingLabel="trabajando"
        cancelLabel="cancelar"
        pending={false}
        busy={false}
        onConfirm={() => undefined}
      />,
    )
    await userEvent.click(screen.getByRole('button', { name: 'abrir' }))

    expect(screen.getByRole('button', { name: 'confirmar' })).toHaveClass('bg-danger')
    expect(screen.getByRole('button', { name: 'cancelar' })).toHaveClass('bg-surface')
  })

  it('keeps the normal style on a confirmation that deletes nothing', async () => {
    render(
      <ConfirmPanel
        id="b"
        destructive={false}
        triggerLabel="abrir"
        question="pregunta"
        body="cuerpo"
        confirmLabel="confirmar"
        workingLabel="trabajando"
        cancelLabel="cancelar"
        pending={false}
        busy={false}
        onConfirm={() => undefined}
      />,
    )
    await userEvent.click(screen.getByRole('button', { name: 'abrir' }))

    expect(screen.getByRole('button', { name: 'confirmar' })).toHaveClass('bg-accent')
  })
})

describe('Card', () => {
  it('renders the requested element with its content and attributes', () => {
    render(
      <ul>
        <Card as="li" aria-label="tarjeta">
          contenido
        </Card>
      </ul>,
    )

    expect(screen.getByRole('listitem', { name: 'tarjeta' })).toHaveTextContent('contenido')
  })
})

describe('PageHeader', () => {
  it('has one level-one heading, the way there, its actions and the description', () => {
    render(
      <MemoryRouter>
        <PageHeader
          title="Título"
          crumbs={<Link to="/subjects">Volver</Link>}
          actions={<button type="button">Acción</button>}
        >
          <p>descripción</p>
        </PageHeader>
      </MemoryRouter>,
    )

    expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1)
    expect(screen.getByRole('link', { name: 'Volver' })).toHaveAttribute('href', '/subjects')
    expect(screen.getByRole('button', { name: 'Acción' })).toBeInTheDocument()
    expect(screen.getByText('descripción')).toBeInTheDocument()
  })
})

describe('AuthLayout', () => {
  it('shows the application name and one level-one heading in the main landmark', () => {
    render(<AuthLayout title="Entrar">formulario</AuthLayout>)

    expect(screen.getByRole('main')).toHaveTextContent(strings.app.name)
    expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1)
    expect(screen.getByRole('heading', { level: 1, name: 'Entrar' })).toBeInTheDocument()
  })
})
