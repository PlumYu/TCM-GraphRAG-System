import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useAuthStore } from '../authStore'

// Mock localStorage
const localStorageMock = (() => {
  let store: Record<string, string> = {}
  return {
    getItem: vi.fn((key: string) => store[key] || null),
    setItem: vi.fn((key: string, value: string) => { store[key] = value }),
    removeItem: vi.fn((key: string) => { delete store[key] }),
    clear: vi.fn(() => { store = {} }),
  }
})()

Object.defineProperty(global, 'localStorage', { value: localStorageMock })

describe('authStore', () => {
  beforeEach(() => {
    localStorageMock.clear()
    vi.clearAllMocks()
    setActivePinia(createPinia())
  })

  it('initializes with token from localStorage', () => {
    localStorageMock.setItem('token', 'test-token')
    localStorageMock.setItem('username', 'test-user')

    // Re-create pinia to trigger store initialization
    setActivePinia(createPinia())
    const store = useAuthStore()

    expect(store.token).toBe('test-token')
    expect(store.username).toBe('test-user')
  })

  it('initializes with null when localStorage is empty', () => {
    const store = useAuthStore()

    expect(store.token).toBeNull()
    expect(store.username).toBeNull()
    expect(store.isAuthenticated).toBe(false)
  })

  it('login action sets token and persists to localStorage', () => {
    const store = useAuthStore()

    store.login('new-token', 'new-user')

    expect(store.token).toBe('new-token')
    expect(store.username).toBe('new-user')
    expect(store.isAuthenticated).toBe(true)
    expect(localStorageMock.setItem).toHaveBeenCalledWith('token', 'new-token')
    expect(localStorageMock.setItem).toHaveBeenCalledWith('username', 'new-user')
  })

  it('logout action clears token and localStorage', () => {
    localStorageMock.setItem('token', 'existing-token')
    localStorageMock.setItem('username', 'existing-user')
    localStorageMock.setItem('constitution', JSON.stringify([{ name: '气虚质' }]))

    setActivePinia(createPinia())
    const store = useAuthStore()

    store.logout()

    expect(store.token).toBeNull()
    expect(store.username).toBeNull()
    expect(store.constitution).toEqual([])
    expect(store.isAuthenticated).toBe(false)
    expect(localStorageMock.removeItem).toHaveBeenCalledWith('token')
    expect(localStorageMock.removeItem).toHaveBeenCalledWith('username')
    expect(localStorageMock.removeItem).toHaveBeenCalledWith('constitution')
  })

  it('updateConstitution action updates constitution array', () => {
    const store = useAuthStore()
    const newConstitution = [{ name: '阳虚质', description: '手脚冰凉' }]

    store.updateConstitution(newConstitution)

    expect(store.constitution).toEqual(newConstitution)
    expect(store.constitutionNames).toEqual(['阳虚质'])
    expect(localStorageMock.setItem).toHaveBeenCalledWith(
      'constitution',
      JSON.stringify(newConstitution)
    )
  })

  it('updatePreferences action updates preferences object', () => {
    const store = useAuthStore()
    const newPreferences = { theme: 'dark', fontSize: 16 }

    store.updatePreferences(newPreferences)

    expect(store.preferences).toEqual(newPreferences)
    expect(localStorageMock.setItem).toHaveBeenCalledWith(
      'preferences',
      JSON.stringify(newPreferences)
    )
  })

  it('$reset clears all state', () => {
    const store = useAuthStore()
    store.login('token', 'user')
    store.updateConstitution([{ name: '气虚质' }])

    store.$reset()

    expect(store.token).toBeNull()
    expect(store.username).toBeNull()
    expect(store.constitution).toEqual([])
    expect(store.preferences).toEqual({})
  })
})