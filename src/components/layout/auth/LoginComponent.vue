<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { Mail, Send } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

import { Spinner } from '@/components/ui/spinner'
import FormTextField from '@/components/ui/FormTextField.vue'
import TaskerLogo from '@/components/shared/AppLogo.vue'
import type { LoginFieldErrors, LoginFieldKey, LoginFormData } from '@/types/auth.types'
import Separator from '@/components/ui/separator/Separator.vue'
import { authApi } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'
import { ApiError } from '@/api/client'

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

const getInitialForm = (): LoginFormData => ({
  email: '',
  password: '',
})

const form = reactive(getInitialForm())
const errors = ref<LoginFieldErrors>({})
const status = ref<'idle' | 'sending' | 'sent'>('idle')
const firstName = computed(() => form.email.split('@')[0])

function validate(): LoginFieldErrors {
  const result: LoginFieldErrors = {}

  if (!EMAIL_REGEX.test(form.email)) result.email = 'Enter a valid email address.'
  if (!form.password) result.password = 'Choose a password.'

  return result
}

function validateField(key: LoginFieldKey) {
  errors.value[key] = validate()[key]
}

const authStore = useAuthStore()

async function onSubmit() {
  errors.value = validate()
  if (Object.values(errors.value).some(Boolean)) return

  status.value = 'sending'

  try {
    const { access_token } = await authApi.login({
      email: form.email,
      password: form.password,
    })

    authStore.setSession(form, access_token)
    status.value = 'sent'
    alert(form.email)
  } catch (e) {
    if (e instanceof ApiError && e.status === 409) {
      errors.value = { email: 'Email or username already registered.' }
    }
    status.value = 'idle'
    alert(JSON.stringify(e))
  }
}

function reset() {
  Object.assign(form, getInitialForm())
  errors.value = {}
  status.value = 'idle'
}
</script>

<template>
  <Card class="relative isolate w-full max-w-160 overflow-hidden rounded-3xl shadow-none m-4">
    <CardHeader class="items-center px-6 pt-8 text-center sm:px-8">
      <RouterLink to="/">
        <TaskerLogo size="lg" />
      </RouterLink>
      <CardTitle class="mt-6 text-3xl">Login to Your Account</CardTitle>
      <CardDescription class="mt-2">
        Start organizing your tasks with AI assistance
      </CardDescription>
    </CardHeader>

    <CardContent class="px-6 pb-14 sm:px-8 sm:pb-16">
      <form class="mt-8 space-y-4" novalidate @submit.prevent="onSubmit">
        <FormTextField
          id="email"
          v-model="form.email"
          label="Email Address"
          type="email"
          autocomplete="email"
          :icon="Mail"
          :error="errors.email"
          @blur="validateField('email')"
        />

        <FormTextField
          id="password"
          v-model="form.password"
          label="Password"
          type="password"
          autocomplete="new-password"
          :icon="Mail"
          :error="errors.password"
          @blur="validateField('password')"
        />

        <Button
          type="submit"
          :disabled="status === 'sending'"
          class="h-12 w-full rounded-xl font-semibold bg-linear-to-r from-primary to-violet-600 hover:brightness-110 shadow-lg shadow-primary/30"
        >
          <Spinner v-if="status === 'sending'" class="size-5" />
          <Send v-else class="size-5" />
          {{ status === 'sending' ? 'Sending…' : 'Login' }}
        </Button>
      </form>
      <div class="flex items-center gap-4 text-sm text-muted-foreground mt-8" role="separator">
        <Separator class="flex-1 bg-accent" />
        <span>or</span>
        <Separator class="flex-1 bg-accent" />
      </div>
      <div class="mt-4 text-center text-md text-muted-foreground">
        Don't have an account?
        <RouterLink to="/register" class="text-primary hover:underline">Sign up</RouterLink>
      </div>
    </CardContent>

    <div
      class="absolute inset-x-0 bottom-0 -z-10 h-28 bg-linear-to-t from-primary/15 to-transparent"
      aria-hidden="true"
    />
  </Card>
</template>
