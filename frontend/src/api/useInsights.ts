import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { errorMessage } from './client'
import { get } from './endpoints'
import type { InsightsResponse } from './types'

/** Business report shared between the dashboard card and the AI Intelligence tab. */
export function useInsights() {
  const qc = useQueryClient()
  const cached = useQuery({ queryKey: ['insights'], queryFn: () => null as InsightsResponse | null, enabled: false, initialData: () => qc.getQueryData<InsightsResponse>(['insights']) ?? null })
  const gen = useMutation({
    mutationFn: () => get<InsightsResponse>('/api/ai/business-insights'),
    onSuccess: (d) => qc.setQueryData(['insights'], d),
    onError: (e) => toast.error(errorMessage(e)),
  })
  return { data: gen.data ?? cached.data, generate: () => gen.mutate(), isPending: gen.isPending }
}
