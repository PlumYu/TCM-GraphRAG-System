import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export interface UserConstitution {
  name: string
  description?: string
}

export const useAuthStore = defineStore('auth', () => {
  // State - persisted to localStorage
  const token = ref<string | null>(localStorage.getItem('token'))
  const username = ref<string | null>(localStorage.getItem('username'))
  const constitution = ref<UserConstitution[]>(
    JSON.parse(localStorage.getItem('constitution') || '[]')
  )
  const preferences = ref<Record<string, unknown>>(
    JSON.parse(localStorage.getItem('preferences') || '{}')
  )

  // Getters
  const isAuthenticated = computed(() => !!token.value)
  const constitutionNames = computed(() =>
    constitution.value.map(c => c.name)
  )

  // Actions
  function login(newToken: string, newUsername: string) {
    token.value = newToken
    username.value = newUsername
    localStorage.setItem('token', newToken)
    localStorage.setItem('username', newUsername)
  }

  function logout() {
    token.value = null
    username.value = null
    constitution.value = []
    preferences.value = {}
    localStorage.removeItem('token')
    localStorage.removeItem('username')
    localStorage.removeItem('constitution')
    localStorage.removeItem('preferences')
  }

  function updateConstitution(newConstitution: UserConstitution[]) {
    constitution.value = newConstitution
    localStorage.setItem('constitution', JSON.stringify(newConstitution))
  }

  function updatePreferences(newPreferences: Record<string, unknown>) {
    preferences.value = newPreferences
    localStorage.setItem('preferences', JSON.stringify(newPreferences))
  }

  function $reset() {
    token.value = null
    username.value = null
    constitution.value = []
    preferences.value = {}
    localStorage.removeItem('token')
    localStorage.removeItem('username')
    localStorage.removeItem('constitution')
    localStorage.removeItem('preferences')
  }

  return {
    token,
    username,
    constitution,
    preferences,
    isAuthenticated,
    constitutionNames,
    login,
    logout,
    updateConstitution,
    updatePreferences,
    $reset
  }
})