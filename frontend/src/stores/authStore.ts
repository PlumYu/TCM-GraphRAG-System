import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export interface UserConstitution {
  name: string
  description?: string
}

const ROLE_LEVELS: Record<string, number> = {
  patient: 0,
  student: 1,
  doctor: 2,
  admin: 3,
}

export function hasRole(userRole: string, requiredRole: string): boolean {
  return (ROLE_LEVELS[userRole] ?? 0) >= (ROLE_LEVELS[requiredRole] ?? 0)
}

export const useAuthStore = defineStore('auth', () => {
  // State - persisted to localStorage
  const token = ref<string | null>(localStorage.getItem('token'))
  const username = ref<string | null>(localStorage.getItem('username'))
  const role = ref<string>(localStorage.getItem('role') || 'patient')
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
  const userRole = computed(() => role.value)

  // Actions
  function login(newToken: string, newUsername: string, newRole: string = 'patient') {
    token.value = newToken
    username.value = newUsername
    role.value = newRole
    localStorage.setItem('token', newToken)
    localStorage.setItem('username', newUsername)
    localStorage.setItem('role', newRole)
  }

  function logout() {
    token.value = null
    username.value = null
    role.value = 'patient'
    constitution.value = []
    preferences.value = {}
    localStorage.removeItem('token')
    localStorage.removeItem('username')
    localStorage.removeItem('role')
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
    role.value = 'patient'
    constitution.value = []
    preferences.value = {}
    localStorage.removeItem('token')
    localStorage.removeItem('username')
    localStorage.removeItem('role')
    localStorage.removeItem('constitution')
    localStorage.removeItem('preferences')
  }

  return {
    token,
    username,
    role,
    constitution,
    preferences,
    isAuthenticated,
    constitutionNames,
    userRole,
    login,
    logout,
    updateConstitution,
    updatePreferences,
    $reset
  }
})
