import { createContext } from 'react'

/** Whether the side column is collapsed, kept while the session lasts (memory only). */
export const SidebarContext = createContext<readonly [boolean, (collapsed: boolean) => void]>([
  false,
  () => {},
])
