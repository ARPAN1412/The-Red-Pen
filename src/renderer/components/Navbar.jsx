import { BarChart3, Cpu, History, NotebookPen, UserRound } from 'lucide-react'
import { cn } from '@lib/utils'

const items = [
  { key: 'home', label: 'Compose', icon: NotebookPen },
  { key: 'results', label: 'Results', icon: BarChart3 },
  { key: 'history', label: 'History', icon: History },
  { key: 'profile', label: 'Profile', icon: UserRound }
]

export default function Navbar({ currentPage, backendStatus, onNavigate }) {
  const statusTone =
    backendStatus.state === 'online'
      ? 'bg-pine'
      : backendStatus.state === 'checking'
        ? 'bg-gold'
        : 'bg-ember'

  return (
    <header className="panel flex flex-col gap-5 px-5 py-5 lg:flex-row lg:items-center lg:justify-between lg:px-6">
      <div className="flex items-start gap-4">
        <div className="rounded-2xl bg-ink px-4 py-3 text-paper shadow-lg">
          <NotebookPen className="h-6 w-6" />
        </div>

        <div>
          <p className="section-title">Offline Desktop Grader</p>
          <h1 className="text-2xl sm:text-3xl">The Red Pen <span className="text-sm font-normal text-ink/40">v2.0</span></h1>
          <p className="mt-1 max-w-xl text-sm text-ink/70">
            7-criteria scoring with sentence analysis, writing profile, and progress tracking.
          </p>
        </div>
      </div>

      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between lg:justify-end">
        <nav className="flex flex-wrap gap-2">
          {items.map((item) => {
            const Icon = item.icon
            const isActive = currentPage === item.key

            return (
              <button
                key={item.key}
                type="button"
                onClick={() => onNavigate(item.key)}
                className={cn(
                  'inline-flex items-center gap-2 rounded-full border px-4 py-2 text-sm font-medium transition',
                  isActive
                    ? 'border-ink bg-ink text-paper'
                    : 'border-slate-200 bg-white/80 text-ink hover:border-slateblue hover:text-slateblue'
                )}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            )
          })}
        </nav>

        <div className="flex items-center gap-3 rounded-full border border-slate-200 bg-white/80 px-4 py-2 text-sm text-ink/70">
          <Cpu className="h-4 w-4 text-slateblue" />
          <span className={cn('h-2.5 w-2.5 rounded-full', statusTone)} />
          <span>{backendStatus.detail}</span>
        </div>
      </div>
    </header>
  )
}
