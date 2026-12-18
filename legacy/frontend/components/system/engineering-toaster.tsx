"use client"

import { Toaster } from "sonner"

export function EngineeringToaster() {
  return (
    <Toaster
      position="top-right"
      richColors
      closeButton
      expand
      toastOptions={{
        duration: 5000,
        className:
          "rounded-2xl border border-slate-200 shadow-2xl",
      }}
    />
  )
}
