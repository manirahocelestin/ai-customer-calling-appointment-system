import type { AppState, Appointment, AssistantSettings, BusinessSettings, CallHistory, Reminder } from '../App'
import type { Customer } from '../App'

export const dataMode: 'mock' | 'api' = import.meta.env.VITE_DATA_MODE === 'api' ? 'api' : 'mock'
const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
export interface DataService {
  mode: 'mock' | 'api'
  load(fallback: AppState): Promise<AppState>
  getCustomer(id: string): Promise<Customer>
  createAppointment(value: Appointment): Promise<Appointment>
  updateAppointment(value: Appointment): Promise<Appointment>
  updateReminder(value: Reminder, status: Reminder['status']): Promise<Reminder>
  createCall(value: CallHistory): Promise<CallHistory>
  saveAssistant(value: AssistantSettings): Promise<AssistantSettings>
  saveBusiness(value: BusinessSettings): Promise<BusinessSettings>
}

export function createApiDataService(fetcher: typeof fetch = fetch, base = apiBase): DataService {
  async function request<T>(path: string, init?: RequestInit): Promise<T> {
    let response: Response
    try { response = await fetcher(`${base}${path}`, { ...init, credentials: 'include', headers: { 'Content-Type': 'application/json', ...init?.headers } }) }
    catch { throw new Error('The local API is unavailable. Start the FastAPI backend and retry.') }
    if (response.status === 401) window.dispatchEvent(new Event('callpilot:unauthorized'))
    if (!response.ok) {
      const detail = await response.json().catch(() => null)
      throw new Error(typeof detail?.detail === 'string' ? detail.detail : `Request failed (${response.status}).`)
    }
    return response.status === 204 ? undefined as T : response.json() as Promise<T>
  }

  return {
  mode: 'api',
  async load(fallback: AppState): Promise<AppState> {
    const [customers, appointments, reminders, calls, assistant, business] = await Promise.all([
      request<AppState['customers']>('/api/customers'), request<AppState['appointments']>('/api/appointments'),
      request<AppState['reminders']>('/api/reminders'), request<AppState['calls']>('/api/call-history'),
      request<AssistantSettings>('/api/assistant-settings'), request<BusinessSettings>('/api/business-settings'),
    ])
    return { ...fallback, customers, appointments, reminders, calls, assistant, business, activity: calls.map((call) => ({ id: call.id, text: `Call simulation completed · ${customers.find((customer) => customer.id === call.customerId)?.name ?? 'Customer'}`, date: call.date, icon: '◉' })) }
  },
  getCustomer: (id) => request<Customer>(`/api/customers/${encodeURIComponent(id)}`),
  createAppointment: (value: Appointment) => request<Appointment>('/api/appointments', { method: 'POST', body: JSON.stringify(value) }),
  updateAppointment: (value: Appointment) => request<Appointment>(`/api/appointments/${encodeURIComponent(value.id)}`, { method: 'PATCH', body: JSON.stringify(value) }),
  updateReminder: (value: Reminder, status: Reminder['status']) => request<Reminder>(`/api/reminders/${encodeURIComponent(value.id)}`, { method: 'PATCH', body: JSON.stringify({ status }) }),
  createCall: (value: CallHistory) => request<CallHistory>('/api/call-history', { method: 'POST', body: JSON.stringify(value) }),
  saveAssistant: (value: AssistantSettings) => request<AssistantSettings>('/api/assistant-settings', { method: 'PUT', body: JSON.stringify(value) }),
  saveBusiness: (value: BusinessSettings) => request<BusinessSettings>('/api/business-settings', { method: 'PUT', body: JSON.stringify(value) }),
  }
}

const apiDataService: DataService = createApiDataService()

const mockDataService: DataService = {
  mode: 'mock',
  load: async (fallback) => fallback,
  getCustomer: async (id) => { throw new Error(`Customer detail ${id} is available in the current mock state.`) },
  createAppointment: async (value) => value,
  updateAppointment: async (value) => value,
  updateReminder: async (value, status) => ({ ...value, status }),
  createCall: async (value) => value,
  saveAssistant: async (value) => value,
  saveBusiness: async (value) => value,
}

export const dataService: DataService = dataMode === 'api' ? apiDataService : mockDataService
