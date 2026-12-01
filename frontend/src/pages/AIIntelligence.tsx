import { Bot, DollarSign, FileBarChart, Search, Sparkles, ThumbsUp } from 'lucide-react'
import { useState } from 'react'
import { AssistantTab } from '@/components/ai/AssistantTab'
import { InsightsTab } from '@/components/ai/InsightsTab'
import { PricingTab } from '@/components/ai/PricingTab'
import { RecommendTab } from '@/components/ai/RecommendTab'
import { SearchTab } from '@/components/ai/SearchTab'
import { PageHeader } from '@/components/ui/feedback'
import { Tabs } from '@/components/ui/tabs'

const ITEMS = [
  { id: 'assistant', label: 'Rental Assistant', icon: <Bot className="h-4 w-4" /> },
  { id: 'recommend', label: 'Recommendations', icon: <ThumbsUp className="h-4 w-4" /> },
  { id: 'search', label: 'Smart Search', icon: <Search className="h-4 w-4" /> },
  { id: 'pricing', label: 'Dynamic Pricing', icon: <DollarSign className="h-4 w-4" /> },
  { id: 'insights', label: 'Business Insights', icon: <FileBarChart className="h-4 w-4" /> },
]

export default function AIIntelligence() {
  const [tab, setTab] = useState(() => { try { return sessionStorage.getItem('ai_tab') || 'assistant' } catch { return 'assistant' } })
  const change = (t: string) => { setTab(t); try { sessionStorage.setItem('ai_tab', t) } catch { /* ignore */ } }
  return (
    <div>
      <PageHeader title="AI Intelligence" description="Five AI features that work from your live rental data through controlled backend services." actions={<span className="flex items-center gap-1.5 text-xs text-muted-foreground"><Sparkles className="h-3.5 w-3.5" />The AI key stays on the server</span>} />
      <div className="mb-5"><Tabs items={ITEMS} value={tab} onChange={change} /></div>
      <div key={tab} className="animate-in">
        {tab === 'assistant' && <AssistantTab />}
        {tab === 'recommend' && <RecommendTab />}
        {tab === 'search' && <SearchTab />}
        {tab === 'pricing' && <PricingTab />}
        {tab === 'insights' && <InsightsTab />}
      </div>
    </div>
  )
}
