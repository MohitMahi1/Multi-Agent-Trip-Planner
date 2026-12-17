import { useState } from 'react'
import { ArrowRight, CircleAlert } from 'lucide-react'
import {
  FIELD_ORDER,
  INITIAL_VALUES,
  MAX_TRAVELLERS,
  PREFERENCES_MAX_LENGTH,
  buildTravelQuery,
  getTodayString,
  validateTravelForm,
} from '../utils/travelForm.js'
import '../styles/travel-form.css'

function Field({ id, label, error, hint, children }) {
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined

  return (
    <div className="field">
      <label className="field-label" htmlFor={id}>
        {label}
      </label>
      {children({ 'aria-describedby': describedBy })}
      {error ? (
        <p className="field-error" id={`${id}-error`} role="alert">
          <CircleAlert size={12} aria-hidden="true" />
          {error}
        </p>
      ) : hint ? (
        <p className="field-hint" id={`${id}-hint`}>
          {hint}
        </p>
      ) : null}
    </div>
  )
}

function TravelForm({ onSubmit, isSubmitting = false }) {
  const [values, setValues] = useState(INITIAL_VALUES)
  const [errors, setErrors] = useState({})

  const today = getTodayString()

  function handleChange(event) {
    const { name, value } = event.target
    const nextValues = { ...values, [name]: value }
    setValues(nextValues)

    // After the first submit, keep errors in sync with the current input.
    if (errors[name]) {
      setErrors(validateTravelForm(nextValues))
    }
  }

  function handleSubmit(event) {
    event.preventDefault()

    if (isSubmitting) {
      return
    }

    const nextErrors = validateTravelForm(values)
    setErrors(nextErrors)

    const firstInvalidField = FIELD_ORDER.find((field) => nextErrors[field])
    if (firstInvalidField) {
      document.getElementById(firstInvalidField)?.focus()
      return
    }

    onSubmit(buildTravelQuery(values), values)
  }

  const invalidProps = (field) => ({
    'aria-invalid': errors[field] ? 'true' : undefined,
  })

  return (
    <form className="card travel-form" onSubmit={handleSubmit} noValidate>
      <div className="travel-form-grid">
        <Field id="origin" label="Starting location" error={errors.origin}>
          {(aria) => (
            <input
              {...aria}
              {...invalidProps('origin')}
              id="origin"
              name="origin"
              type="text"
              className="input"
              placeholder="e.g. Mumbai, India"
              value={values.origin}
              onChange={handleChange}
              autoComplete="off"
              disabled={isSubmitting}
            />
          )}
        </Field>

        <Field id="destination" label="Destination" error={errors.destination}>
          {(aria) => (
            <input
              {...aria}
              {...invalidProps('destination')}
              id="destination"
              name="destination"
              type="text"
              className="input"
              placeholder="e.g. Kyoto, Japan"
              value={values.destination}
              onChange={handleChange}
              autoComplete="off"
              disabled={isSubmitting}
            />
          )}
        </Field>

        <Field id="departureDate" label="Departure date" error={errors.departureDate}>
          {(aria) => (
            <input
              {...aria}
              {...invalidProps('departureDate')}
              id="departureDate"
              name="departureDate"
              type="date"
              className="input"
              min={today}
              value={values.departureDate}
              onChange={handleChange}
              disabled={isSubmitting}
            />
          )}
        </Field>

        <Field id="returnDate" label="Return date" error={errors.returnDate}>
          {(aria) => (
            <input
              {...aria}
              {...invalidProps('returnDate')}
              id="returnDate"
              name="returnDate"
              type="date"
              className="input"
              min={values.departureDate || today}
              value={values.returnDate}
              onChange={handleChange}
              disabled={isSubmitting}
            />
          )}
        </Field>

        <Field id="travellers" label="Number of travellers" error={errors.travellers}>
          {(aria) => (
            <input
              {...aria}
              {...invalidProps('travellers')}
              id="travellers"
              name="travellers"
              type="number"
              className="input"
              min="1"
              max={MAX_TRAVELLERS}
              step="1"
              inputMode="numeric"
              value={values.travellers}
              onChange={handleChange}
              disabled={isSubmitting}
            />
          )}
        </Field>

        <div className="field field-full">
          <Field
            id="preferences"
            label={
              <>
                Additional preferences <span className="optional">(optional)</span>
              </>
            }
            error={errors.preferences}
            hint="Tell us about budget, pace, food, stay type, accessibility needs or anything else."
          >
            {(aria) => (
              <textarea
                {...aria}
                {...invalidProps('preferences')}
                id="preferences"
                name="preferences"
                className="textarea"
                rows="3"
                maxLength={PREFERENCES_MAX_LENGTH}
                placeholder="e.g. Mid-range hotels near the city centre, vegetarian food, slow pace"
                value={values.preferences}
                onChange={handleChange}
                disabled={isSubmitting}
              />
            )}
          </Field>
        </div>
      </div>

      <div className="travel-form-actions">
        <button type="submit" className="btn btn-primary" disabled={isSubmitting}>
          {isSubmitting ? 'Planning your trip…' : 'Create my travel plan'}
          {!isSubmitting && <ArrowRight size={16} aria-hidden="true" />}
        </button>
        <p className="travel-form-note">
          Trip planning can take a little time. Please keep this page open.
        </p>
      </div>
    </form>
  )
}

export default TravelForm
