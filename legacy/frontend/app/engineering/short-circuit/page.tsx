import { DashboardLayout } from "@/components/layout/dashboard-layout"
import { ShortCircuitEngineeringWorkspace } from "@/components/engineering/short-circuit/short-circuit-engineering-workspace"

export default function ShortCircuitEngineeringPage() {
  return (
    <DashboardLayout>
      <ShortCircuitEngineeringWorkspace />
    </DashboardLayout>
  )
}
