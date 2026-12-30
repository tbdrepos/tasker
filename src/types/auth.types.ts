export interface RegisterFormData {
  username: string
  email: string
  password: string
  confirmPassword: string
}

export type RegisterFieldKey = keyof RegisterFormData
export type RegisterFieldErrors = Partial<Record<RegisterFieldKey, string>>

export interface LoginFormData {
  email: string
  password: string
}

export type LoginFieldKey = keyof LoginFormData
export type LoginFieldErrors = Partial<Record<LoginFieldKey, string>>

export interface User {
  email: string
  username: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
}
