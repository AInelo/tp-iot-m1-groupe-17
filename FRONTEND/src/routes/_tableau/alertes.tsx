import { createFileRoute } from '@tanstack/react-router'
import Alertes from '@/features/alertes'

export const Route = createFileRoute('/_tableau/alertes')({ component: Alertes })
