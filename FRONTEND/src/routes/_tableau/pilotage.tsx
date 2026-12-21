import { createFileRoute } from '@tanstack/react-router'
import Pilotage from '@/features/pilotage'

export const Route = createFileRoute('/_tableau/pilotage')({ component: Pilotage })
