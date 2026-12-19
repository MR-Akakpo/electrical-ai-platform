"use client"

import type { ChangeEvent } from "react"

import { Input } from "@/components/ui/input"
import { notifyError } from "@/services/notification-service"
import type {
  CableSizingFormData,
  Language,
  NumericInputValue,
  SetCableSizingFormData,
} from "@/types/cable-sizing-ui"

type Props = {
  label: string
  unit: string
  value: NumericInputValue
  min: number
  max: number
  step?: number
  placeholder?: string
  field: keyof CableSizingFormData
  formData: CableSizingFormData
  setFormData: SetCableSizingFormData
  language: Language
}

export function ValidatedNumberInput({
  label,
  unit,
  value,
  min,
  max,
  step = 1,
  placeholder,
  field,
  formData,
  setFormData,
  language,
}: Props) {

  function updateValue(rawValue: string) {
    const numericValue = Number(rawValue)

    if (rawValue === "") {
      setFormData({
        ...formData,
        [field]: "",
      })
      return
    }

    if (Number.isNaN(numericValue)) return

    setFormData({
      ...formData,
      [field]: numericValue,
    })
  }

  function validateValue() {
    const numericValue = Number(value)

    if (Number.isNaN(numericValue)) return

    if (numericValue < min) {
      notifyError(
        language === "fr"
          ? `${label} ne peut pas être inférieur à ${min} ${unit}`
          : `${label} cannot be lower than ${min} ${unit}`
      )

      setFormData({
        ...formData,
        [field]: min,
      })

      return
    }

    if (numericValue > max) {
      notifyError(
        language === "fr"
          ? `${label} ne peut pas dépasser ${max} ${unit}`
          : `${label} cannot exceed ${max} ${unit}`
      )

      setFormData({
        ...formData,
        [field]: max,
      })
    }
  }

  return (
    <div className="space-y-1">

      <div className="relative">

        <Input
          type="number"
          value={value ?? ""}
          min={min}
          max={max}
          step={step}
          placeholder={placeholder}
          onChange={(event: ChangeEvent<HTMLInputElement>) => updateValue(event.target.value)}
          onBlur={validateValue}
          className="h-11 rounded-xl border-slate-200 bg-white pr-14 text-sm font-semibold shadow-none"
        />

        <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 rounded-lg bg-slate-100 px-2 py-1 text-[11px] font-black text-slate-600">
          {unit}
        </span>

      </div>

      <p className="text-[11px] font-medium leading-4 text-slate-400">
        {language === "fr"
          ? `Plage : ${min} à ${max} ${unit}`
          : `Range: ${min} to ${max} ${unit}`}
      </p>

    </div>
  )
}
