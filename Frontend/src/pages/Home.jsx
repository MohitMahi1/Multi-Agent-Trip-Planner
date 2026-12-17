import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, CircleAlert, CloudSun, Hotel, Plane, Route, RotateCcw } from 'lucide-react'
import TravelForm from '../components/TravelForm.jsx'
import PlanLoader from '../components/PlanLoader.jsx'
import PlanResults from '../components/PlanResults.jsx'
import { planTrip } from '../services/api.js'
import heroImage from '../assets/hero-travel.jpg'
import '../styles/home.css'

const IDLE_STATE = { status: 'idle', query: '', plan: null, error: null }

const DEFAULT_ERROR_INFO = {
  title: 'We could not create your plan',
  hint: 'Please try again. If the problem continues, check that the backend is running.',
  retryable: true,
}

// One clear title and next step for each error code from the API service.
const ERROR_INFO = {
  offline: {
    title: 'The planning service is not running',
    hint: 'Start the backend from the project root with "python app.py", then try again.',
    retryable: true,
  },
  network: {
    title: 'Could not reach the planning service',
    hint: 'Check your internet connection and make sure the backend is running.',
    retryable: true,
  },
  timeout: {
    title: 'The planning service took too long',
    hint: 'The request timed out. Try again. Large trips can take longer to plan.',
    retryable: true,
  },
  invalid: {
    title: 'Check your trip details',
    hint: 'Change the fields in the form above and submit the request again.',
    retryable: false,
  },
  empty: {
    title: 'The service returned an empty plan',
    hint: 'Try again. If it keeps happening, change your trip details slightly.',
    retryable: true,
  },
  unexpected: {
    title: 'The service sent an unexpected reply',
    hint: 'The backend may be out of date. Try again in a moment.',
    retryable: true,
  },
  server: {
    title: 'The planning service had a problem',
    hint: 'Try again in a moment. The backend log may show more detail.',
    retryable: true,
  },
  http: {
    title: 'The planning service refused the request',
    hint: 'Try again. If the problem continues, check the backend log.',
    retryable: true,
  },
}

function getErrorInfo(error) {
  return ERROR_INFO[error?.code] || DEFAULT_ERROR_INFO
}

const HIGHLIGHTS = [
  {
    icon: Plane,
    title: 'Flight options',
    text: 'See route and timing details for your dates.',
  },
  {
    icon: Hotel,
    title: 'Hotel ideas',
    text: 'Get stay suggestions that fit your destination.',
  },
  {
    icon: CloudSun,
    title: 'Weather outlook',
    text: 'Know what the weather looks like before you pack.',
  },
  {
    icon: Route,
    title: 'Daily itinerary',
    text: 'Follow a simple day-by-day plan for your trip.',
  },
]

function Home() {
  const [planState, setPlanState] = useState(IDLE_STATE)
  const controllerRef = useRef(null)
  const resultsRef = useRef(null)

  // Stop any request that is still running when the page unmounts.
  useEffect(() => () => controllerRef.current?.abort(), [])

  // Bring the new plan into view when it arrives.
  useEffect(() => {
    if (planState.status === 'success') {
      resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }, [planState.status, planState.plan])

  async function sendPlanRequest(query) {
    controllerRef.current?.abort()
    const controller = new AbortController()
    controllerRef.current = controller

    setPlanState({ status: 'loading', query, plan: null, error: null })

    try {
      const plan = await planTrip(query, { signal: controller.signal })
      if (controller.signal.aborted) {
        return
      }
      setPlanState({ status: 'success', query, plan, error: null })
    } catch (error) {
      if (controller.signal.aborted || error?.code === 'canceled') {
        return
      }
      setPlanState({ status: 'error', query, plan: null, error })
    }
  }

  function handlePlanSubmit(query) {
    sendPlanRequest(query)
  }

  const isLoading = planState.status === 'loading'
  const errorInfo = planState.error ? getErrorInfo(planState.error) : null

  return (
    <main className="page home">
      <section className="container hero">
        <div className="hero-grid">
          <div className="hero-copy">
            <p className="eyebrow">AI-powered travel planning</p>
            <h1>Your Next Journey Starts Here.</h1>
            <p className="hero-lead">
              Tell TripMate where you want to go and when. Our AI agents gather flight
              details, hotel ideas, weather and a daily plan, then bring everything
              together in one clear trip summary.
            </p>
            <div className="hero-actions">
              <Link to="/#plan" className="btn btn-primary">
                Plan your trip
                <ArrowRight size={16} aria-hidden="true" />
              </Link>
              <Link to="/about" className="btn btn-secondary">
                How it works
              </Link>
            </div>
          </div>

          <figure className="hero-media">
            <img
              src={heroImage}
              alt="A quiet coastal town with terracotta houses above a calm sea at golden hour"
              width="1184"
              height="880"
            />
          </figure>
        </div>
      </section>

      <section id="plan" className="container planner" aria-labelledby="planner-heading">
        <div className="section-intro">
          <p className="eyebrow">Trip planner</p>
          <h2 id="planner-heading">Tell us about your trip</h2>
          <p className="text-soft">
            Add your route, dates and travel style. TripMate sends the request to the
            planning service and shows the full plan here.
          </p>
        </div>

        <div className="planner-form-wrap">
          <TravelForm onSubmit={handlePlanSubmit} isSubmitting={isLoading} />
        </div>

        {isLoading && <PlanLoader key={planState.query} />}

        {planState.status === 'error' && planState.error && errorInfo && (
          <div className="card planner-status planner-status-error" role="alert">
            <p className="eyebrow">
              <CircleAlert size={14} aria-hidden="true" /> Request failed
            </p>
            <h3>{errorInfo.title}</h3>
            <p className="planner-status-text">{planState.error.message}</p>
            <p className="planner-error-hint">{errorInfo.hint}</p>
            {errorInfo.retryable && (
              <div className="planner-error-actions">
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => sendPlanRequest(planState.query)}
                  disabled={isLoading}
                >
                  <RotateCcw size={16} aria-hidden="true" />
                  Try again
                </button>
              </div>
            )}
          </div>
        )}

        {planState.status === 'success' && planState.plan && (
          <div ref={resultsRef}>
            <PlanResults plan={planState.plan} query={planState.query} />
          </div>
        )}
      </section>

      <section className="container highlights" aria-labelledby="highlights-heading">
        <div className="section-intro">
          <p className="eyebrow">What you get</p>
          <h2 id="highlights-heading">One plan, every detail in place</h2>
        </div>

        <ul className="highlights-grid">
          {HIGHLIGHTS.map(({ icon: Icon, title, text }) => (
            <li key={title} className="highlight">
              <span className="highlight-icon" aria-hidden="true">
                <Icon size={20} strokeWidth={1.75} />
              </span>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ul>
      </section>
    </main>
  )
}

export default Home
