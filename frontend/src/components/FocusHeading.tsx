import { useFocusOnMount } from '../hooks/useFocusOnMount'

/** The page heading, focused once when it appears: mount it only when the page has its data. */
export function FocusHeading({ title }: { title: string }) {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  return (
    <h1 ref={heading} tabIndex={-1} className="break-words text-2xl font-semibold">
      {title}
    </h1>
  )
}
