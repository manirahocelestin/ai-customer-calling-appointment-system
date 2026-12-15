export type CustomerRecord = {
  id: string
  name: string
  phone: string
  email: string
  consent: 'Granted' | 'Pending' | 'Declined' | 'Revoked'
  status: 'Active' | 'Inactive'
}

export type AppointmentRecord = {
  id: string
  customerId: string
  service: string
  date: string
  time: string
  duration: number
  status: string
}

export type CallRecord = { customerId: string; appointmentId: string; date: string; outcome: string }
export type ReminderRecord = { appointmentId: string; scheduledAt: string; status: string }

export function filterCustomers<T extends CustomerRecord>(customers: T[], search: string, status: string, consent: string): T[] {
  const query = search.trim().toLocaleLowerCase()
  return customers.filter((customer) =>
    `${customer.name} ${customer.phone} ${customer.email}`.toLocaleLowerCase().includes(query)
    && (status === 'All statuses' || customer.status === status)
    && (consent === 'All consent' || customer.consent === consent),
  )
}

export function findAppointmentConflict(
  appointments: AppointmentRecord[], date: string, time: string, duration: number, excludeId?: string,
): AppointmentRecord | undefined {
  const start = timeToMinutes(time)
  return appointments.find((appointment) => {
    if (appointment.id === excludeId || appointment.date !== date || appointment.status === 'Cancelled') return false
    const otherStart = timeToMinutes(appointment.time)
    return start < otherStart + appointment.duration && otherStart < start + duration
  })
}

function timeToMinutes(value: string): number {
  const [hours, minutes] = value.split(':').map(Number)
  return hours * 60 + minutes
}

export function validateAppointmentDraft(input: {
  customerId: string; service: string; date: string; time: string; duration: number
  isNew: boolean; replacementRequired?: boolean; now: Date
}): string | undefined {
  if (!input.customerId) return 'Please select a customer.'
  if (!input.service.trim()) return 'Service is required.'
  if (!input.date || !/^([01]\d|2[0-3]):[0-5]\d$/.test(input.time)) return 'Enter a valid date and start time.'
  if ((input.isNew || input.replacementRequired) && `${input.date}T${input.time}` < `${input.now.toISOString().slice(0, 10)}T${input.now.toTimeString().slice(0, 5)}`) return 'Choose a future date and time.'
  if (!Number.isFinite(input.duration) || input.duration <= 0) return 'Duration must be a positive number.'
}

export function canSimulateCall(customer: CustomerRecord | undefined, appointment: AppointmentRecord | undefined): boolean {
  return Boolean(customer && customer.status === 'Active' && customer.consent === 'Granted' && appointment && appointment.customerId === customer.id && appointment.status !== 'Cancelled')
}

export function dashboardStatistics(input: {
  appointments: AppointmentRecord[]; reminders: ReminderRecord[]; calls: CallRecord[]; today: string
}) {
  const { appointments, reminders, calls, today } = input
  const current = appointments.filter((appointment) => appointment.date === today && appointment.status !== 'Cancelled')
  const upcoming = appointments.filter((appointment) => appointment.date >= today && appointment.status !== 'Cancelled')
    .slice().sort((a, b) => `${a.date}${a.time}`.localeCompare(`${b.date}${b.time}`)).slice(0, 6)
  return {
    appointmentsToday: current.length,
    confirmedToday: current.filter((appointment) => appointment.status === 'Confirmed').length,
    pendingReminders: reminders.filter((reminder) => reminder.status === 'Scheduled' && (appointments.find((appointment) => appointment.id === reminder.appointmentId)?.date ?? '') >= today).length,
    callsToday: calls.filter((call) => call.date.slice(0, 10) === today).length,
    upcoming,
  }
}

export function reportStatistics(input: {
  appointments: AppointmentRecord[]; calls: CallRecord[]; reminders: ReminderRecord[]; dateFrom: string; dateTo: string
}) {
  const { appointments, calls, reminders, dateFrom, dateTo } = input
  const within = (date: string) => date >= dateFrom && date <= dateTo
  const selectedAppointments = appointments.filter((appointment) => within(appointment.date))
  const selectedCalls = calls.filter((call) => within(call.date.slice(0, 10)))
  const completedReminders = reminders.filter((reminder) => reminder.status === 'Simulation completed' && within(reminder.scheduledAt.slice(0, 10)))
  return {
    totalAppointments: selectedAppointments.length,
    confirmedAppointments: selectedAppointments.filter((appointment) => appointment.status === 'Confirmed').length,
    totalCalls: selectedCalls.length,
    completedReminders: completedReminders.length,
    appointmentStatuses: ['Scheduled', 'Confirmed', 'Completed', 'Cancelled', 'No-show'].map((name) => ({ name, count: selectedAppointments.filter((appointment) => appointment.status === name).length })),
    callOutcomes: ['Appointment confirmed', 'Rescheduling requested', 'Appointment cancelled', 'No answer', 'Customer unavailable'].map((name) => ({ name, count: selectedCalls.filter((call) => call.outcome === name).length })),
  }
}

export function applyCallOutcome<T extends AppointmentRecord>(appointments: T[], appointmentId: string, outcome: string): T[] {
  if (outcome !== 'Appointment confirmed') return appointments
  return appointments.map((appointment) => appointment.id === appointmentId ? { ...appointment, status: 'Confirmed' } : appointment) as T[]
}
