import { useEffect, useState } from 'react'
import { LoaderCircle } from 'lucide-react'

// These messages describe the frontend progress only.
// They are not live status reports from the backend.
const PROGRESS_STEPS = [
  'Reading your trip details…',
  'Looking at routes and airports…',
  'Checking possible places to stay…',
  'Reviewing the weather for your dates…',
  'Putting your day-by-day plan together…',
]

const STEP_INTERVAL_MS = 4500

// Mount one loader per request (Home uses a key) to restart the messages.
function PlanLoader() {
  const [stepIndex, setStepIndex] = useState(0)

  useEffect(() => {
    const timer = setInterval(() => {
      setStepIndex((index) => Math.min(index + 1, PROGRESS_STEPS.length - 1))
    }, STEP_INTERVAL_MS)
    return () => clearInterval(timer)
  }, [])

  const progress = Math.round(((stepIndex + 1) / PROGRESS_STEPS.length) * 100)

  return (
    <div className="card planner-status planning-loader" role="status" aria-live="polite">
      <p className="eyebrow">
        <LoaderCircle size={14} className="planning-spinner" aria-hidden="true" />
        Working on your plan
      </p>
      <h3>Planning your trip…</h3>
      <p className="planning-step-text">{PROGRESS_STEPS[stepIndex]}</p>
      <div
        className="planning-progress"
        role="progressbar"
        aria-label="Planning progress (frontend estimate only)"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={progress}
      >
        <span className="planning-progress-bar" style={{ width: `${progress}%` }} />
      </div>
      <p className="text-muted">
        TripMate is gathering flights, hotels and weather. This can take a little time.
        Keep this page open.
      </p>
      <p className="planning-progress-note">
        Progress shown on this page is an estimate only.
      </p>
    </div>
  )
}

export default PlanLoader
