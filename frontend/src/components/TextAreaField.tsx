import type { TextareaHTMLAttributes } from 'react'
import { forwardRef, useId } from 'react'
import { FIELD } from '../lib/styles'

interface TextAreaFieldProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  name: string
  label: string
  error?: string
  /** The label is only for assistive technology: the placeholder shows what to write. */
  labelHidden?: boolean
}

/** Same wiring as `FormField` (label, error linked with `aria-describedby`) for multi-line text. */
export const TextAreaField = forwardRef<HTMLTextAreaElement, TextAreaFieldProps>(
  function TextAreaField(
    { name, label, error, labelHidden = false, className = '', ...rest },
    ref,
  ) {
    const id = useId()
    const errorId = `${id}-error`

    return (
      <div className="flex min-w-0 flex-col gap-1">
        <label htmlFor={id} className={labelHidden ? 'sr-only' : 'text-sm font-medium text-ink'}>
          {label}
        </label>
        <textarea
          id={id}
          ref={ref}
          name={name}
          rows={3}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          className={`${FIELD} ${className}`}
          {...rest}
        />
        {error ? (
          <p id={errorId} role="alert" className="text-xs text-danger">
            {error}
          </p>
        ) : null}
      </div>
    )
  },
)
