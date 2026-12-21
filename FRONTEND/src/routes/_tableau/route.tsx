import { createFileRoute } from '@tanstack/react-router'
import { TableauLayout } from '@/components/layout/tableau-layout'

export const Route = createFileRoute('/_tableau')({ component: TableauLayout })
