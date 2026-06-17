"use client"

import { ReactNode } from "react"
import { EngineeringSidebar } from "@/components/navigation/engineering-sidebar"
import { LanguageProvider } from "@/context/language-context"
import { PageActionBar } from "@/components/layout/page-action-bar"

interface DashboardLayoutProps {
  children: ReactNode
}

export function DashboardLayout({
  children,
}: DashboardLayoutProps) {
  return (
    <LanguageProvider>
      <div className="flex min-h-screen bg-[radial-gradient(circle_at_top_left,#dbeafe,transparent_35%),linear-gradient(to_bottom,#f8fafc,#eef2ff)]">
        <EngineeringSidebar />

        <main className="flex-1 overflow-auto">
          <div className="mx-auto max-w-[1500px] space-y-8 p-8">
            <PageActionBar />
            {children}
          </div>
        </main>
      </div>
    </LanguageProvider>
  )
}

