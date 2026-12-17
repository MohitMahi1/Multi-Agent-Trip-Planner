/**
 * Validation and query helpers for the travel planning form.
 */

export const MAX_TRAVELLERS = 20
export const PREFERENCES_MAX_LENGTH = 500

export const FIELD_ORDER = [
  'origin',
  'destination',
  'departureDate',
  'returnDate',
  'travellers',
  'preferences',
]

export const INITIAL_VALUES = {
  origin: '',
  destination: '',
  departureDate: '',
  returnDate: '',
  travellers: '1',
  preferences: '',
}

// Today's date in local time as YYYY-MM-DD, used for date input `min` values.
export function getTodayString() {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function formatDate(dateString) {
  const [year, month, day] = dateString.split('-').map(Number)
  const date = new Date(Date.UTC(year, month - 1, day))
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(date)
}

export function validateTravelForm(values) {
  const errors = {}
  const origin = values.origin.trim()
  const destination = values.destination.trim()
  const preferences = values.preferences.trim()
  const today = getTodayString()

  if (!origin) {
    errors.origin = 'Enter your starting location.'
  }

  if (!destination) {
    errors.destination = 'Enter a destination.'
  } else if (origin && origin.toLowerCase() === destination.toLowerCase()) {
    errors.destination = 'Destination must be different from the starting location.'
  }

  if (!values.departureDate) {
    errors.departureDate = 'Choose a departure date.'
  } else if (values.departureDate < today) {
    errors.departureDate = 'Departure date cannot be in the past.'
  }

  if (!values.returnDate) {
    errors.returnDate = 'Choose a return date.'
  } else if (values.departureDate && values.returnDate < values.departureDate) {
    errors.returnDate = 'Return date must be on or after the departure date.'
  }

  const travellers = Number(values.travellers)

  if (values.travellers === '' || !Number.isInteger(travellers) || travellers < 1) {
    errors.travellers = 'Enter at least 1 traveller.'
  } else if (travellers > MAX_TRAVELLERS) {
    errors.travellers = `Enter ${MAX_TRAVELLERS} travellers or fewer.`
  }

  if (preferences.length > PREFERENCES_MAX_LENGTH) {
    errors.preferences = `Keep preferences under ${PREFERENCES_MAX_LENGTH} characters.`
  }

  return errors
}

// Builds a natural-language request for the backend from the form values.
export function buildTravelQuery(values) {
  const origin = values.origin.trim()
  const destination = values.destination.trim()
  const travellers = Number(values.travellers)
  const travellerLabel = travellers === 1 ? 'traveller' : 'travellers'
  const preferences = values.preferences.trim()

  let query =
    `Plan a trip from ${origin} to ${destination} for ${travellers} ${travellerLabel}, ` +
    `departing on ${formatDate(values.departureDate)} and returning on ${formatDate(values.returnDate)}.`

  if (preferences) {
    query += ` Additional preferences: ${preferences}`
    if (!preferences.endsWith('.')) {
      query += '.'
    }
  }

  return query
}
