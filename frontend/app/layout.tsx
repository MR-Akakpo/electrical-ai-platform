import type { Metadata } from "next"
import type { CSSProperties, ReactNode } from "react"
import "./globals.css"

import { EngineeringToaster } from "@/components/system/engineering-toaster"

const platformFontVariables = {
  "--font-geist-sans":
    '"Segoe UI", Inter, Roboto, Helvetica, Arial, sans-serif',
  "--font-geist-mono":
    '"Cascadia Code", "SFMono-Regular", Consolas, monospace',
} as CSSProperties

export const metadata: Metadata = {
  title: "Electrical AI Platform",
  description: "Open-source AI-powered electrical engineering platform",
}

export default function RootLayout({
  children,
}: Readonly<{
  children: ReactNode
}>) {
  return (
    <html
      lang="fr"
      suppressHydrationWarning
      style={platformFontVariables}
    >
      <body suppressHydrationWarning>
        {children}
        <EngineeringToaster />
      </body>
    </html>
  )
}
