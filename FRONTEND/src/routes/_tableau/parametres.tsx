import { createFileRoute } from '@tanstack/react-router'
import Parametres from '@/features/parametres'

export const Route = createFileRoute('/_tableau/parametres')({ component: Parametres })
