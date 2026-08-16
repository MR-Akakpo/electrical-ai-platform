"use client"

import { useState } from "react"

import {
  evaluateTechnicalAudit,
  exportTechnicalAudit,
} from "@/services/api/technical-audit"

import type {
  AuditItem,
  TechnicalAuditEvaluationResult,
} from "@/types/technical-audit"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Card, CardContent } from "@/components/ui/card"

export function TechnicalAuditForm() {
  const [loading, setLoading] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [result, setResult] = useState<TechnicalAuditEvaluationResult | null>(null)

  const [projectName, setProjectName] = useState("Audit Datacenter Dakar")
  const [auditorName, setAuditorName] = useState("Ingénieur Auditeur")
  const [siteName, setSiteName] = useState("Site Principal")

  const [items, setItems] = useState<AuditItem[]>([
    {
      category: "lv_switchboards",
      requirement: "Short-circuit withstand verification",
      status: "partial",
      severity: "critical",
      comment: "Icw not confirmed by manufacturer documentation.",
    },
    {
      category: "earthing_and_bonding",
      requirement: "Earth resistance measurement availability",
      status: "compliant",
      severity: "medium",
      comment: "Latest measurement available.",
    },
  ])

  function updateItem(
    index: number,
    field: keyof AuditItem,
    value: string
  ) {
    const updated = [...items]
    updated[index] = {
      ...updated[index],
      [field]: value,
    }

    setItems(updated)
  }

  function addAuditItem() {
    setItems([
      ...items,
      {
        category: "general_installation",
        requirement: "",
        status: "compliant",
        severity: "medium",
        comment: "",
      },
    ])
  }

  async function runEvaluation() {
    try {
      setLoading(true)

      const response = await evaluateTechnicalAudit({
        project_name: projectName,
        auditor_name: auditorName,
        site_name: siteName,
        audit_items: items,
      })

      setResult(response)
    } catch (error) {
      console.error(error)
      alert("Audit evaluation failed.")
    } finally {
      setLoading(false)
    }
  }

  async function exportAudit(format: "pdf" | "docx") {
    if (!result) {
      alert("Run audit evaluation first.")
      return
    }

    try {
      setExporting(true)

      const response = await exportTechnicalAudit({
        file_name: `${projectName} Technical Audit`,
        export_format: format,
        audit_data: result,
        include_logo_1: false,
        include_logo_2: false,
      })

      alert(`Export created: ${response.path}`)
    } catch (error) {
      console.error(error)
      alert("Audit export failed.")
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="space-y-6">
      <Card className="rounded-2xl">
        <CardContent className="p-6 space-y-5">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
              Technical Electrical Audit
            </p>

            <h1 className="mt-2 text-3xl font-bold text-slate-950">
              Audit Technique Électrique Avancé
            </h1>

            <p className="mt-2 max-w-3xl text-slate-600">
              Évaluation structurée des installations électriques avec scoring,
              criticité, recommandations et export PDF/DOCX.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <Input
              value={projectName}
              onChange={(event) => setProjectName(event.target.value)}
              placeholder="Project name"
            />

            <Input
              value={auditorName}
              onChange={(event) => setAuditorName(event.target.value)}
              placeholder="Auditor name"
            />

            <Input
              value={siteName}
              onChange={(event) => setSiteName(event.target.value)}
              placeholder="Site name"
            />
          </div>
        </CardContent>
      </Card>

      <Card className="rounded-2xl">
        <CardContent className="p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold text-slate-950">
              Audit Items
            </h2>

            <Button onClick={addAuditItem}>
              Add Item
            </Button>
          </div>

          <div className="space-y-4">
            {items.map((item, index) => (
              <div
                key={index}
                className="grid gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-4 md:grid-cols-5"
              >
                <Input
                  value={item.category}
                  onChange={(event) =>
                    updateItem(index, "category", event.target.value)
                  }
                  placeholder="Category"
                />

                <Input
                  value={item.requirement}
                  onChange={(event) =>
                    updateItem(index, "requirement", event.target.value)
                  }
                  placeholder="Requirement"
                />

                <Input
                  value={item.status}
                  onChange={(event) =>
                    updateItem(index, "status", event.target.value)
                  }
                  placeholder="compliant / partial / non_compliant"
                />

                <Input
                  value={item.severity}
                  onChange={(event) =>
                    updateItem(index, "severity", event.target.value)
                  }
                  placeholder="low / medium / critical"
                />

                <Textarea
                  value={item.comment}
                  onChange={(event) =>
                    updateItem(index, "comment", event.target.value)
                  }
                  placeholder="Comment"
                />
              </div>
            ))}
          </div>

          <Button
            onClick={runEvaluation}
            disabled={loading}
            className="w-full"
          >
            {loading ? "Evaluating..." : "Evaluate Audit"}
          </Button>
        </CardContent>
      </Card>

      {result && (
        <Card className="rounded-2xl border-blue-200">
          <CardContent className="p-6 space-y-5">
            <h2 className="text-xl font-bold text-slate-950">
              Audit Result
            </h2>

            <div className="grid gap-4 md:grid-cols-4">
              <div className="rounded-xl bg-slate-100 p-4">
                <p className="text-sm text-slate-500">Score</p>
                <p className="mt-2 text-2xl font-bold">
                  {result.summary.score_percent} %
                </p>
              </div>

              <div className="rounded-xl bg-slate-100 p-4">
                <p className="text-sm text-slate-500">Status</p>
                <p className="mt-2 text-lg font-bold">
                  {result.summary.global_status}
                </p>
              </div>

              <div className="rounded-xl bg-slate-100 p-4">
                <p className="text-sm text-slate-500">Non-Compliant</p>
                <p className="mt-2 text-2xl font-bold">
                  {result.summary.non_compliant}
                </p>
              </div>

              <div className="rounded-xl bg-slate-100 p-4">
                <p className="text-sm text-slate-500">Critical Findings</p>
                <p className="mt-2 text-2xl font-bold">
                  {result.summary.critical_findings_count}
                </p>
              </div>
            </div>

            <div>
              <h3 className="font-semibold text-slate-900">
                Recommendations
              </h3>

              <ul className="mt-2 space-y-2">
                {result.recommendations.map((item: string) => (
                  <li
                    key={item}
                    className="rounded-lg bg-blue-50 px-3 py-2 text-sm text-blue-900"
                  >
                    {item}
                  </li>
                ))}
              </ul>
            </div>

            <div className="flex gap-3">
              <Button
                onClick={() => exportAudit("pdf")}
                disabled={exporting}
              >
                Export PDF
              </Button>

              <Button
                onClick={() => exportAudit("docx")}
                disabled={exporting}
                variant="outline"
              >
                Export DOCX
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
