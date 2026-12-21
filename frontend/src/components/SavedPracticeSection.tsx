import { PANEL } from '../lib/styles'
import { useRemoveAllPractice } from '../hooks/usePracticeHistory'
import { strings } from '../lib/strings.es'
import { ConfirmPanel } from './ConfirmPanel'
import { RemovalFeedback } from './RemovalFeedback'

const text = strings.practiceHistory

/**
 * Deletion of every saved practice, from the account page. It does not depend on the switch: what
 * was saved can always be deleted.
 */
export function SavedPracticeSection({ userId }: { userId: string }) {
  const removal = useRemoveAllPractice(userId)
  return (
    <section aria-labelledby="saved-practice-heading" className={`${PANEL} flex flex-col gap-3`}>
      <h2 id="saved-practice-heading" className="text-lg font-semibold">
        {text.title}
      </h2>
      <RemovalFeedback error={removal.error} done={removal.isSuccess} />
      <ConfirmPanel
        id="saved-practice"
        triggerLabel={text.remove.all}
        question={text.remove.allQuestion}
        body={text.remove.body}
        confirmLabel={text.remove.confirm}
        workingLabel={text.remove.working}
        cancelLabel={text.remove.cancel}
        pending={removal.isPending}
        busy={removal.isPending}
        onConfirm={() => removal.mutate()}
      />
    </section>
  )
}
