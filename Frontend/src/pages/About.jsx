import { Link } from 'react-router-dom'
import { ArrowRight, CircleAlert } from 'lucide-react'
import '../styles/about.css'

const STEPS = [
  {
    title: 'Share your trip details',
    text: 'Enter your starting point, destination, dates, number of travellers and any preferences.',
  },
  {
    title: 'TripMate works through the plan',
    text: 'The planning service uses AI agents to look at flights, hotels, weather and a daily route for your dates.',
  },
  {
    title: 'Read your travel plan',
    text: 'You get one page with a trip overview, each topic in its own section, and a short AI summary.',
  },
]

function About() {
  return (
    <main className="page about">
      <div className="container about-inner">
        <header className="about-intro">
          <p className="eyebrow">About TripMate</p>
          <h1>Travel planning without the tab overload.</h1>
          <p className="text-soft">
            TripMate brings your trip research into one place. Instead of opening many
            tabs for flights, stays and weather, you describe the trip once and read a
            single plan.
          </p>
        </header>

        <section className="about-section" aria-labelledby="how-heading">
          <h2 id="how-heading">How it works</h2>
          <ol className="about-steps">
            {STEPS.map((step, index) => (
              <li key={step.title} className="about-step">
                <span className="about-step-number" aria-hidden="true">
                  {String(index + 1).padStart(2, '0')}
                </span>
                <div>
                  <h3>{step.title}</h3>
                  <p>{step.text}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>

        <section className="about-section" aria-labelledby="note-heading">
          <div className="alert">
            <CircleAlert size={18} aria-hidden="true" />
            <div>
              <p className="alert-title" id="note-heading">
                A note on accuracy
              </p>
              <p>
                TripMate uses AI to summarise information. Details such as prices,
                schedules, availability and weather can change. Always confirm them with
                the airline, hotel or official source before you book or travel.
              </p>
            </div>
          </div>
        </section>

        <div className="about-actions">
          <Link to="/#plan" className="btn btn-primary">
            Plan your trip
            <ArrowRight size={16} aria-hidden="true" />
          </Link>
        </div>
      </div>
    </main>
  )
}

export default About
