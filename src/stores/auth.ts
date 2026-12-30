import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { User } from '@/types/auth.types'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const token = ref<string | null>(null)
  
  function setSession(newUser: User, newToken: string) {
    user.value = newUser
    token.value = newToken
  }
  
  return {
    user,
    token,
    setSession,
  }
})
