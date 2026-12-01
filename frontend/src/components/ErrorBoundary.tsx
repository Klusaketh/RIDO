import { Component, type ErrorInfo, type ReactNode } from 'react'
import { ErrorState } from './ui/feedback'

/** Keeps a failure on one page from blanking the whole application. */
export class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null }
  static getDerivedStateFromError(error: Error) { return { error } }
  componentDidCatch(error: Error, info: ErrorInfo) { console.error('Page error:', error.message, info.componentStack?.split('\n')[1]?.trim()) }
  render() {
    if (this.state.error) return <ErrorState message="This page hit an unexpected problem. Your data is safe." onRetry={() => this.setState({ error: null })} />
    return this.props.children
  }
}
