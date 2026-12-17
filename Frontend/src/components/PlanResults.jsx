import { CloudSun, Compass, Hotel, Plane, Printer, Route, Sparkles } from 'lucide-react'
import MarkdownBlock from './MarkdownBlock.jsx'
import { findSection, splitSections } from '../utils/planSections.js'
import '../styles/plan-results.css'

function PlanSection({ id, icon: Icon, title, children }) {
  return (
    <section className="card plan-section" aria-labelledby={id}>
      <div className="section-heading">
        <span className="section-heading-icon" aria-hidden="true">
          <Icon size={20} strokeWidth={1.75} />
        </span>
        <h2 id={id}>{title}</h2>
      </div>
      <div className="plan-section-body">{children}</div>
    </section>
  )
}

function RawData({ label, text }) {
  if (!text) {
    return null
  }

  return (
    <details className="raw-data">
      <summary>{label}</summary>
      <pre>{text}</pre>
    </details>
  )
}

function EmptyNote({ children }) {
  return <p className="text-muted plan-empty">{children}</p>
}

function PlanResults({ plan, query }) {
  const planText = plan.answer || plan.itinerary || ''
  const sections = splitSections(planText)

  const summarySection = findSection(sections, ['trip summary', 'overview', 'summary'])
  const flightSection = findSection(sections, ['flight'])
  const hotelSection = findSection(sections, ['hotel', 'accommodation', 'stay'])
  const weatherSection = findSection(sections, ['weather'])
  const itinerarySection = findSection(sections, ['itinerary', 'day-by-day'])
  const budgetSection = findSection(sections, ['budget', 'cost'])
  const tipsSection = findSection(sections, ['tips', 'final recommendations'])

  const hasSummaryContent = Boolean(budgetSection || tipsSection)

  return (
    <div className="plan-results">
      <div className="card plan-header">
        <div className="plan-header-top">
          <div>
            <p className="eyebrow">Plan received</p>
            <h2>Your travel plan</h2>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm no-print"
            onClick={() => window.print()}
          >
            <Printer size={16} aria-hidden="true" />
            Print or save PDF
          </button>
        </div>
        <p className="plan-query">{query}</p>
        {!planText && <EmptyNote>The service did not send any plan text.</EmptyNote>}
      </div>

      <PlanSection id="plan-overview" icon={Compass} title="Trip Overview">
        {summarySection ? (
          <MarkdownBlock text={summarySection.body} />
        ) : (
          <EmptyNote>The plan has no trip overview section.</EmptyNote>
        )}
      </PlanSection>

      <PlanSection id="plan-flights" icon={Plane} title="Flight Information">
        {flightSection ? (
          <MarkdownBlock text={flightSection.body} />
        ) : (
          <EmptyNote>The plan has no flight section.</EmptyNote>
        )}
        <RawData label="Airport reference data from the service" text={plan.flightResults} />
      </PlanSection>

      <PlanSection id="plan-hotels" icon={Hotel} title="Hotel Recommendations">
        {hotelSection ? (
          <MarkdownBlock text={hotelSection.body} />
        ) : (
          <EmptyNote>The plan has no hotel section.</EmptyNote>
        )}
        <RawData label="Hotel search results from the service" text={plan.hotelResults} />
      </PlanSection>

      <PlanSection id="plan-weather" icon={CloudSun} title="Weather Information">
        {weatherSection ? (
          <MarkdownBlock text={weatherSection.body} />
        ) : (
          <EmptyNote>The plan has no weather section.</EmptyNote>
        )}
        <RawData label="Weather data from the service" text={plan.weatherResults} />
      </PlanSection>

      <PlanSection id="plan-itinerary" icon={Route} title="Suggested Itinerary">
        {itinerarySection ? (
          <MarkdownBlock text={itinerarySection.body} />
        ) : plan.itinerary ? (
          <MarkdownBlock text={plan.itinerary} />
        ) : (
          <EmptyNote>The plan has no itinerary section.</EmptyNote>
        )}
      </PlanSection>

      <PlanSection id="plan-summary" icon={Sparkles} title="AI Travel Summary">
        {hasSummaryContent ? (
          <>
            {budgetSection && <MarkdownBlock text={budgetSection.body} />}
            {tipsSection && <MarkdownBlock text={tipsSection.body} />}
            <details className="raw-data">
              <summary>Show the full AI answer</summary>
              <div className="full-answer">
                <MarkdownBlock text={planText} />
              </div>
            </details>
          </>
        ) : planText ? (
          <MarkdownBlock text={planText} />
        ) : (
          <EmptyNote>The service did not send a summary.</EmptyNote>
        )}
      </PlanSection>
    </div>
  )
}

export default PlanResults
