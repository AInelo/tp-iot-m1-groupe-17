import { toast } from 'sonner'
import { ApiError } from '@/api/client'

export function handleServerError(error: unknown) {
  toast.error(error instanceof ApiError || error instanceof Error ? error.message : 'Une erreur est survenue')
}
