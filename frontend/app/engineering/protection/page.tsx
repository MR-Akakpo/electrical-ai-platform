import { DashboardLayout } from "@/components/layout/dashboard-layout"
import { ProtectionEngineeringWorkspace } from "@/components/engineering/protection/protection-engineering-workspace"

export default function ProtectionEngineeringPage() {
  return (
    <DashboardLayout>
      <ProtectionEngineeringWorkspace />
    </DashboardLayout>
  )
}
