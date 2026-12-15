import { describe, expect, it } from 'vitest'
import {
  applyCallOutcome, canSimulateCall, dashboardStatistics, filterCustomers,
  findAppointmentConflict, reportStatistics, validateAppointmentDraft,
  type AppointmentRecord, type CustomerRecord,
} from './business'

const customers: CustomerRecord[] = [
  { id: 'c1', name: 'Alex Morgan', phone: '555-0100', email: 'alex@example.test', consent: 'Granted', status: 'Active' },
  { id: 'c2', name: 'Jordan Lee', phone: '555-0101', email: 'jordan@example.test', consent: 'Pending', status: 'Active' },
  { id: 'c3', name: 'Inactive Person', phone: '555-0102', email: 'inactive@example.test', consent: 'Granted', status: 'Inactive' },
]
const appointment = (id: string, time: string, duration = 30, status = 'Scheduled', date = '2030-01-10'): AppointmentRecord => ({ id, customerId: 'c1', service: 'Consultation', date, time, duration, status })

describe('customer list management', () => {
  it('searches names, phone numbers, and email without case sensitivity', () => {
    expect(filterCustomers(customers, 'ALEX', 'All statuses', 'All consent').map((c) => c.id)).toEqual(['c1'])
    expect(filterCustomers(customers, '555-0101', 'All statuses', 'All consent').map((c) => c.id)).toEqual(['c2'])
    expect(filterCustomers(customers, 'inactive@', 'All statuses', 'All consent').map((c) => c.id)).toEqual(['c3'])
  })
  it('combines status and consent filters and treats blank search as all customers', () => {
    expect(filterCustomers(customers, '  ', 'Active', 'Granted').map((c) => c.id)).toEqual(['c1'])
  })
  it('returns no rows for an unmatched query', () => {
    expect(filterCustomers(customers, 'missing', 'All statuses', 'All consent')).toEqual([])
  })
})

describe('appointment scheduling and conflict boundaries', () => {
  const existing = [appointment('a1', '10:00', 30), appointment('a2', '11:00', 30, 'Cancelled')]
  it('detects overlap at the first minute and nested appointments', () => {
    expect(findAppointmentConflict(existing, '2030-01-10', '10:29', 30)?.id).toBe('a1')
    expect(findAppointmentConflict(existing, '2030-01-10', '10:05', 5)?.id).toBe('a1')
  })
  it('allows slots that start when the prior appointment ends and ignores cancelled slots', () => {
    expect(findAppointmentConflict(existing, '2030-01-10', '10:30', 30)).toBeUndefined()
    expect(findAppointmentConflict(existing, '2030-01-10', '11:00', 30)).toBeUndefined()
  })
  it('ignores appointments on another date and excludes the appointment being edited', () => {
    expect(findAppointmentConflict(existing, '2030-01-11', '10:00', 30)).toBeUndefined()
    expect(findAppointmentConflict(existing, '2030-01-10', '10:00', 30, 'a1')).toBeUndefined()
  })
  it('validates required values, time format, future scheduling, and positive duration at boundaries', () => {
    const common = { customerId: 'c1', service: 'Checkup', date: '2030-01-10', time: '10:00', duration: 1, isNew: true, now: new Date('2030-01-10T09:59:00') }
    expect(validateAppointmentDraft(common)).toBeUndefined()
    expect(validateAppointmentDraft({ ...common, duration: 0 })).toBe('Duration must be a positive number.')
    expect(validateAppointmentDraft({ ...common, time: '24:00' })).toBe('Enter a valid date and start time.')
    expect(validateAppointmentDraft({ ...common, customerId: '' })).toBe('Please select a customer.')
    expect(validateAppointmentDraft({ ...common, service: '  ' })).toBe('Service is required.')
    expect(validateAppointmentDraft({ ...common, date: '2030-01-09' })).toBe('Choose a future date and time.')
    expect(validateAppointmentDraft({ ...common, time: '09:58' })).toBe('Choose a future date and time.')
    expect(validateAppointmentDraft({ ...common, duration: Number.NaN })).toBe('Duration must be a positive number.')
    expect(validateAppointmentDraft({ ...common, date: '2029-12-31', isNew: false })).toBeUndefined()
    expect(validateAppointmentDraft({ ...common, date: '2029-12-31', replacementRequired: true })).toBe('Choose a future date and time.')
  })
})

describe('calling consent and outcome status', () => {
  const related = appointment('a1', '10:00')
  it('allows only an active customer with granted consent and their own appointment', () => {
    expect(canSimulateCall(customers[0], related)).toBe(true)
    expect(canSimulateCall(customers[1], related)).toBe(false)
    expect(canSimulateCall(customers[2], related)).toBe(false)
    expect(canSimulateCall(customers[0], { ...related, customerId: 'other' })).toBe(false)
    expect(canSimulateCall(customers[0], { ...related, status: 'Cancelled' })).toBe(false)
    expect(canSimulateCall(undefined, related)).toBe(false)
    expect(canSimulateCall(customers[0], undefined)).toBe(false)
  })
  it('confirms the related appointment only for a confirmed outcome', () => {
    const rows = [related, appointment('a2', '12:00')]
    expect(applyCallOutcome(rows, 'a1', 'Appointment confirmed')[0].status).toBe('Confirmed')
    expect(applyCallOutcome(rows, 'a1', 'No answer')).toEqual(rows)
  })
})

describe('dashboard metrics', () => {
  it('counts today, excludes cancelled appointments, and sorts upcoming appointments', () => {
    const rows = [appointment('late', '11:00', 30, 'Scheduled', '2030-01-10'), appointment('early', '09:00', 30, 'Confirmed', '2030-01-10'), appointment('cancel', '08:00', 30, 'Cancelled', '2030-01-10'), appointment('future', '08:00', 30, 'Scheduled', '2030-01-11')]
    const stats = dashboardStatistics({ appointments: rows, reminders: [{ appointmentId: 'early', scheduledAt: '', status: 'Scheduled' }, { appointmentId: 'cancel', scheduledAt: '', status: 'Scheduled' }, { appointmentId: 'missing', scheduledAt: '', status: 'Scheduled' }], calls: [{ customerId: 'c1', appointmentId: 'early', date: '2030-01-10T12:00:00Z', outcome: 'No answer' }], today: '2030-01-10' })
    expect(stats).toMatchObject({ appointmentsToday: 2, confirmedToday: 1, pendingReminders: 2, callsToday: 1 })
    expect(stats.upcoming.map((row) => row.id)).toEqual(['early', 'late', 'future'])
  })
  it('returns zero counts and an empty upcoming list for empty data', () => {
    expect(dashboardStatistics({ appointments: [], reminders: [], calls: [], today: '2030-01-10' })).toMatchObject({ appointmentsToday: 0, confirmedToday: 0, pendingReminders: 0, callsToday: 0, upcoming: [] })
  })
})

describe('date-range reporting', () => {
  const input = {
    appointments: [appointment('inside', '10:00', 30, 'Confirmed', '2030-01-10'), appointment('outside', '10:00', 30, 'Scheduled', '2030-01-11')],
    calls: [{ customerId: 'c1', appointmentId: 'inside', date: '2030-01-10T23:59:00Z', outcome: 'No answer' }],
    reminders: [{ appointmentId: 'inside', scheduledAt: '2030-01-10T09:00:00Z', status: 'Simulation completed' }, { appointmentId: 'inside', scheduledAt: '2030-01-10T09:00:00Z', status: 'Scheduled' }],
    dateFrom: '2030-01-10', dateTo: '2030-01-10',
  }
  it('includes both range endpoints and counts only completed reminder simulations', () => {
    const result = reportStatistics(input)
    expect(result).toMatchObject({ totalAppointments: 1, confirmedAppointments: 1, totalCalls: 1, completedReminders: 1 })
    expect(result.appointmentStatuses.find((row) => row.name === 'Confirmed')?.count).toBe(1)
    expect(result.callOutcomes.find((row) => row.name === 'No answer')?.count).toBe(1)
  })
  it('returns zero counts for a range with no matching activity', () => {
    expect(reportStatistics({ ...input, dateFrom: '2030-01-20', dateTo: '2030-01-21' })).toMatchObject({ totalAppointments: 0, totalCalls: 0, completedReminders: 0 })
  })
})
