import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { SidebarContext } from './sidebarContext'

/** Above every frame, so that moving between route groups does not expand the column again. */
export function SidebarState() {
  const state = useState(false)
  return (
    <SidebarContext.Provider value={state}>
      <Outlet />
    </SidebarContext.Provider>
  )
}
