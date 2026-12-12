import { zodResolver } from '@hookform/resolvers/zod'
import { useCallback, useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useLocation } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { Button } from '../components/Button'
import { FormField } from '../components/FormField'
import { LoginIncompleteError, useLogin, useVerifyMfa } from '../hooks/useLogin'
import { ApiError, messageFor } from '../lib/apiError'
import { loginSchema, mfaCodeSchema, type LoginValues, type MfaCodeValues } from '../lib/schemas'
import { clearNotice, peekNotice, type EndReason } from '../lib/session'
import { strings } from '../lib/strings.es'

const SESSION_NOTICES: Record<EndReason, string> = {
  expired: strings.auth.notices.expired,
  unauthorized: strings.auth.notices.unauthorized,
  'signed-out': strings.auth.notices.signedOut,
  'account-deleted': strings.auth.notices.accountDeleted,
  'login-failed': strings.auth.notices.loginFailed,
}

function loginErrorMessage(error: Error): string {
  if (error instanceof LoginIncompleteError) {
    return strings.auth.errors.loginIncomplete
  }
  if (error instanceof ApiError) {
    // A 401 here always means bad credentials: the endpoint is public.
    return error.status === 401 ? strings.auth.errors.invalidCredentials : messageFor(error)
  }
  return strings.errors.unknown
}

/** Wrong codes allowed before the challenge is discarded and the password asked again. */
const MAX_CODE_ATTEMPTS = 5

interface Challenge {
  value: string
  expiresAt: number
}

function codeErrorMessage(error: Error): string {
  if (error instanceof LoginIncompleteError) {
    return strings.auth.errors.loginIncomplete
  }
  if (error instanceof ApiError && error.status !== 401 && error.status !== 422) {
    return messageFor(error)
  }
  // Wrong, reused, locked or expired: the server never says which, and neither does the page.
  return strings.auth.errors.invalidCode
}

/** Second step of an administrator's sign-in. Challenge and code live only in this component. */
function CodeStep({
  challenge,
  onLeave,
}: {
  challenge: Challenge
  onLeave: (expired: boolean) => void
}) {
  const verify = useVerifyMfa()
  const [attempts, setAttempts] = useState(0)
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<MfaCodeValues>({ resolver: zodResolver(mfaCodeSchema) })

  useEffect(() => {
    const remaining = Math.max(challenge.expiresAt - Date.now(), 0)
    const timer = setTimeout(() => onLeave(true), remaining)
    return () => clearTimeout(timer)
  }, [challenge, onLeave])

  const onSubmit = handleSubmit(({ code }) => {
    if (verify.isPending) {
      return
    }
    verify.mutate(
      { challenge: challenge.value, code },
      {
        onError: () => {
          reset({ code: '' })
          const next = attempts + 1
          setAttempts(next)
          if (next >= MAX_CODE_ATTEMPTS) {
            onLeave(false)
          }
        },
      },
    )
  })

  return (
    <>
      <h1 className="text-2xl font-bold text-slate-900">{strings.auth.mfa.title}</h1>
      <p className="text-sm text-slate-600">{strings.auth.mfa.intro}</p>
      {verify.error ? <Alert variant="error">{codeErrorMessage(verify.error)}</Alert> : null}
      <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
        <FormField
          label={strings.auth.mfa.code}
          type="text"
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={8}
          error={errors.code?.message}
          {...register('code')}
        />
        <Button type="submit" pending={verify.isPending}>
          {verify.isPending ? strings.auth.mfa.submitting : strings.auth.mfa.submit}
        </Button>
        <Button type="button" variant="secondary" onClick={() => onLeave(false)}>
          {strings.auth.mfa.back}
        </Button>
      </form>
    </>
  )
}

export default function LoginPage() {
  const location = useLocation()
  const [notice] = useState<string | null>(() => {
    if ((location.state as { registered?: unknown } | null)?.registered === true) {
      return strings.auth.notices.registered
    }
    const reason = peekNotice()
    return reason ? SESSION_NOTICES[reason] : null
  })
  useEffect(() => {
    clearNotice()
  }, [])

  const login = useLogin()
  const [challenge, setChallenge] = useState<Challenge | null>(null)
  const [mfaNotice, setMfaNotice] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) })

  const onSubmit = handleSubmit((values) => {
    if (!login.isPending) {
      login.mutate(values, {
        onSuccess: (outcome) => {
          if (outcome.kind === 'challenge') {
            // The password is not kept: the form is emptied before the code is asked.
            reset({ email: '', password: '' })
            setMfaNotice(null)
            setChallenge({
              value: outcome.challenge,
              expiresAt: Date.now() + outcome.expiresIn * 1000,
            })
            // The mutation keeps its variables (the password) and result (the challenge) in memory
            // until reset; the code step needs only its own state.
            login.reset()
          }
        },
      })
    }
  })

  const { reset: resetLogin } = login
  const leaveCodeStep = useCallback(
    (expired: boolean) => {
      setChallenge(null)
      setMfaNotice(expired ? strings.auth.notices.mfaExpired : null)
      resetLogin()
    },
    [resetLogin],
  )

  if (challenge !== null) {
    return (
      <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-4 px-4 py-8">
        <CodeStep challenge={challenge} onLeave={leaveCodeStep} />
      </main>
    )
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-4 px-4 py-8">
      <h1 className="text-2xl font-bold text-slate-900">{strings.auth.login.title}</h1>
      {mfaNotice ? <Alert variant="info">{mfaNotice}</Alert> : null}
      {notice ? (
        <Alert variant={notice === strings.auth.notices.registered ? 'success' : 'info'}>
          {notice}
        </Alert>
      ) : null}
      {login.error ? <Alert variant="error">{loginErrorMessage(login.error)}</Alert> : null}
      <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
        <FormField
          label={strings.auth.login.email}
          type="email"
          autoComplete="username"
          error={errors.email?.message}
          {...register('email')}
        />
        <FormField
          label={strings.auth.login.password}
          type="password"
          autoComplete="current-password"
          error={errors.password?.message}
          {...register('password')}
        />
        <Button type="submit" pending={login.isPending}>
          {login.isPending ? strings.auth.login.submitting : strings.auth.login.submit}
        </Button>
      </form>
      <Link className="text-sm text-slate-900 underline" to="/register">
        {strings.auth.login.createAccount}
      </Link>
    </main>
  )
}
