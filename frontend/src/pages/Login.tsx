import { zodResolver } from '@hookform/resolvers/zod'
import { Car, Lock, Sparkles, ShieldCheck, Zap } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { errorMessage } from '@/api/client'
import { Button } from '@/components/ui/button'
import { Field, Input } from '@/components/ui/form'
import { useAuth } from '@/lib/auth'

const schema = z.object({ email: z.string().min(1, 'Email is required'), password: z.string().min(1, 'Password is required') })
type Form = z.infer<typeof schema>

export default function Login() {
  const { login } = useAuth()
  const [error, setError] = useState('')
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Form>({ resolver: zodResolver(schema) })
  const onSubmit = async (v: Form) => {
    setError('')
    try { await login(v.email, v.password) } catch (e) { setError(errorMessage(e)) }
  }
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="relative hidden flex-col justify-between overflow-hidden bg-sidebar p-12 text-white lg:flex">
        <div className="flex items-center gap-2.5"><div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-primary-foreground"><Car className="h-5 w-5" /></div><span className="text-lg font-semibold">FleetPilot</span></div>
        <div>
          <h2 className="max-w-md text-4xl font-semibold leading-tight tracking-tight">Run your rental fleet with AI that works from your own data.</h2>
          <ul className="mt-8 space-y-4 text-sm text-slate-300">
            <li className="flex items-center gap-3"><Sparkles className="h-4 w-4 text-indigo-300" />Rental assistant, smart search, recommendations</li>
            <li className="flex items-center gap-3"><Zap className="h-4 w-4 text-indigo-300" />Dynamic pricing and business insights</li>
            <li className="flex items-center gap-3"><ShieldCheck className="h-4 w-4 text-indigo-300" />Double-booking prevention enforced in the database</li>
          </ul>
        </div>
        <p className="text-xs text-slate-500">Vehicle Rental Management System · 3-tier architecture</p>
        <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-primary/20 blur-3xl" />
      </div>
      <div className="flex items-center justify-center p-6">
        <form onSubmit={handleSubmit(onSubmit)} className="animate-in w-full max-w-sm space-y-5" noValidate>
          <div className="lg:hidden flex items-center gap-2"><div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground"><Car className="h-5 w-5" /></div><span className="font-semibold">FleetPilot</span></div>
          <div><h1 className="text-2xl font-semibold tracking-tight">Admin sign in</h1><p className="mt-1 text-sm text-muted-foreground">Enter your administrator credentials to continue.</p></div>
          <Field label="Email" error={errors.email?.message}><Input type="email" autoComplete="username" autoFocus {...register('email')} /></Field>
          <Field label="Password" error={errors.password?.message}><Input type="password" autoComplete="current-password" {...register('password')} /></Field>
          {error && <p className="rounded-lg bg-danger-soft px-3 py-2 text-sm text-danger" role="alert">{error}</p>}
          <Button type="submit" className="w-full" size="lg" loading={isSubmitting}><Lock className="h-4 w-4" />Sign in</Button>
        </form>
      </div>
    </div>
  )
}
