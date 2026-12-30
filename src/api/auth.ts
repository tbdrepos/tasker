import { api } from './client'
import type { RegisterFormData, TokenResponse, User } from '@/types/auth.types'

export const authApi = {
  register: ({ username, email, password }: RegisterFormData) =>
    api<User>('/auth/register', { method: 'POST', json: { username, email, password } }),
  login: ({ email, password }: { email: string; password: string }) =>
    api<TokenResponse>('/auth/login', {
      method: 'POST',
      body: new URLSearchParams({ username: email, password }),
    }),
  me: () => api<User>('/auth/me', { method: 'GET' }),
}
