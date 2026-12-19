import { DashboardLayout } from "@/components/layout/dashboard-layout"
import { EngineeringCommandCenter } from "@/components/dashboard/engineering-command-center"

export default function DashboardPage() {
  return (
    <DashboardLayout>
      <EngineeringCommandCenter />
    </DashboardLayout>
  )
}
