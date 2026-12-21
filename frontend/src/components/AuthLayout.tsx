import type { ReactNode } from 'react'
import { strings } from '../lib/strings.es'
import { Card } from './Card'
import { ThemeSelect } from './ThemeSelect'

interface AuthLayoutProps {
  title: string
  children: ReactNode
}

/** Frame of the screens used without a session: application name, one heading and a card. */
export function AuthLayout({ title, children }: AuthLayoutProps) {
  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-4 px-4 py-8">
      <p className="text-center text-lg font-semibold text-accent">{strings.app.name}</p>
      <Card className="flex flex-col gap-4 sm:p-6">
        <h1 className="text-2xl font-semibold">{title}</h1>
        {children}
      </Card>
      <ThemeSelect className="self-center" />
    </main>
  )
}
