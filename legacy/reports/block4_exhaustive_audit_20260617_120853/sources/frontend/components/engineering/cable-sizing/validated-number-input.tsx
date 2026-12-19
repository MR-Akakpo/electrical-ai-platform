"use client"

import { Input } from "@/components/ui/input"
import { notifyError } from "@/services/notification-service"

type Props = {
  label: string
  unit: string
  value: number
  min: number
  max: number
  step?: number
  placeholder?: string
  field: string
  formData: any
  setFormData: (data: any) => void
  language: string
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
          onChange={(e) => updateValue(e.target.value)}
          onBlur={validateValue}
          className="h-12 rounded-2xl pr-16 font-semibold"
        />

        <span className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-black text-slate-600">
          {unit}
        </span>

      </div>

      <p className="text-xs font-medium text-slate-400">
        {language === "fr"
          ? `Plage : ${min} à ${max} ${unit}`
          : `Range: ${min} to ${max} ${unit}`}
      </p>

    </div>
  )
}
