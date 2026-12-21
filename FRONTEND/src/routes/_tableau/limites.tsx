import { createFileRoute } from '@tanstack/react-router'
import Limites from '@/features/limites'

export const Route = createFileRoute('/_tableau/limites')({ component: Limites })
