import { describe, expect, it, vi } from 'vitest'
import { createApiDataService } from './dataService'
import type { AppState, Appointment } from '../App'

const fallback = { customers: [], appointments: [], reminders: [], calls: [], activity: [], assistant: {}, business: {} } as unknown as AppState
const jsonResponse = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

describe('API data service', () => {
  it('loads all API collections and retains fallback fields', async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValueOnce(jsonResponse([{ id: 'c1', name: 'Fictional Customer' }]))
      .mockResolvedValueOnce(jsonResponse([])).mockResolvedValueOnce(jsonResponse([])).mockResolvedValueOnce(jsonResponse([]))
      .mockResolvedValueOnce(jsonResponse({ name: 'Assistant' })).mockResolvedValueOnce(jsonResponse({ name: 'Business' }))
    const result = await createApiDataService(fetcher, 'http://api.test').load(fallback)
    expect(result.customers).toHaveLength(1)
    expect(result.assistant).toEqual({ name: 'Assistant' })
    expect(result.business).toEqual({ name: 'Business' })
    expect(result.activity).toEqual([])
    expect(fetcher).toHaveBeenCalledTimes(6)
    expect(fetcher.mock.calls[0][1]).toMatchObject({ credentials: 'include', headers: { 'Content-Type': 'application/json' } })
  })

  it('sends appointment mutations with JSON bodies and encoded identifiers', async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(jsonResponse({ id: 'APT-1' }))
    const service = createApiDataService(fetcher, 'http://api.test')
    const draft = { id: 'APT/1', customerId: 'c1', service: 'Consultation', date: '2030-01-10', time: '10:00', duration: 30, status: 'Scheduled', notes: '' } as Appointment
    await service.updateAppointment(draft)
    expect(fetcher).toHaveBeenCalledWith('http://api.test/api/appointments/APT%2F1', expect.objectContaining({ method: 'PATCH', body: JSON.stringify(draft) }))
  })

  it('surfaces API detail errors and dispatches unauthorized events', async () => {
    const unauthorized = new EventTarget()
    const eventHandler = vi.fn()
    unauthorized.addEventListener('callpilot:unauthorized', eventHandler)
    vi.stubGlobal('window', unauthorized)
    const service = createApiDataService(vi.fn<typeof fetch>().mockResolvedValue(jsonResponse({ detail: 'Sign in to continue' }, 401)), 'http://api.test')
    await expect(service.createAppointment({} as Appointment)).rejects.toThrow('Sign in to continue')
    expect(eventHandler).toHaveBeenCalledOnce()
    vi.unstubAllGlobals()
  })

  it('reports network failures and generic HTTP errors without leaking response parsing failures', async () => {
    const offline = createApiDataService(vi.fn<typeof fetch>().mockRejectedValue(new TypeError('offline')), 'http://api.test')
    await expect(offline.getCustomer('c1')).rejects.toThrow('The local API is unavailable')
    const failed = createApiDataService(vi.fn<typeof fetch>().mockResolvedValue(new Response('', { status: 503 })), 'http://api.test')
    await expect(failed.getCustomer('c1')).rejects.toThrow('Request failed (503).')
  })
})
