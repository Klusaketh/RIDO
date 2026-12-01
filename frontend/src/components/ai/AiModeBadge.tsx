import { Cpu, Sparkles } from 'lucide-react'
import type { AiMode } from '@/api/types'
import { Badge } from '../ui/badge'

export function AiModeBadge({ mode }: { mode: AiMode }) {
  return mode === 'llm'
    ? <Badge tone="primary"><Sparkles className="h-3 w-3" />Gemini + backend data</Badge>
    : <Badge tone="neutral"><Cpu className="h-3 w-3" />Rule-based mode</Badge>
}
