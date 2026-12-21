import { useCallback, useSyncExternalStore } from 'react'

/** Whether the viewport matches; `false` where the browser cannot tell. */
export function useMediaQuery(query: string): boolean {
  const subscribe = useCallback(
    (onChange: () => void) => {
      const list = window.matchMedia?.(query)
      list?.addEventListener('change', onChange)
      return () => list?.removeEventListener('change', onChange)
    },
    [query],
  )
  const read = () => window.matchMedia?.(query).matches ?? false
  return useSyncExternalStore(subscribe, read, () => false)
}
