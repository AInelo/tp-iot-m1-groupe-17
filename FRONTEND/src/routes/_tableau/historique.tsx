import { createFileRoute } from '@tanstack/react-router'
import Historique from '@/features/historique'

export const Route = createFileRoute('/_tableau/historique')({ component: Historique })
