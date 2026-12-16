import { forwardRef, type ButtonHTMLAttributes } from 'react'
import { buttonClasses, type ButtonVariant } from '../lib/styles'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  /** A request is in flight: the control is disabled so it cannot be activated twice. */
  pending?: boolean
  variant?: ButtonVariant
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  {
    pending = false,
    variant = 'primary',
    type = 'button',
    disabled,
    className = '',
    children,
    ...rest
  },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      disabled={disabled || pending}
      aria-busy={pending}
      className={`${buttonClasses(variant)} ${className}`}
      {...rest}
    >
      {children}
    </button>
  )
})
