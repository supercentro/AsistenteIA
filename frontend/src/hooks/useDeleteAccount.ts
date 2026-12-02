import { useMutation } from '@tanstack/react-query'
import { useRef } from 'react'
import { endSession, getSnapshot } from '../lib/session'
import { accountService } from '../services/accountService'

/**
 * Deletes the account. The password is handed over through `submit` and held in a ref only until the
 * request starts: it never becomes mutation variables, so React Query keeps no copy of it. On
 * success the session ends (which also clears every cached response), but only if the session that
 * sent the request is still the open one: a late answer must not end another person's session.
 */
export function useDeleteAccount() {
  const passwordRef = useRef('')
  const mutation = useMutation<void, Error, void, { token: string | null }>({
    onMutate: () => ({ token: getSnapshot().token }),
    mutationFn: () => {
      const password = passwordRef.current
      passwordRef.current = ''
      return accountService.remove(password)
    },
    onSuccess: (_data, _variables, context) => {
      if (context?.token != null && context.token === getSnapshot().token) {
        endSession('account-deleted')
      }
    },
  })

  function submit(password: string) {
    if (mutation.isPending) {
      return
    }
    passwordRef.current = password
    mutation.mutate()
  }

  return { ...mutation, submit }
}
