<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { CheckCircle2, Mail, Send, UserRound } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Spinner } from '@/components/ui/spinner'
import Separator from '@/components/ui/separator/Separator.vue'
import FormTextField from '@/components/ui/FormTextField.vue'
import TaskerLogo from '@/components/shared/AppLogo.vue'
import type { RegisterFieldErrors, RegisterFieldKey, RegisterFormData } from '@/types/auth.types'
import { authApi } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'
import { ApiError } from '@/api/client'

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

const getInitialForm = (): RegisterFormData => ({
  username: '',
  email: '',
  password: '',
  confirmPassword: '',
})

const form = reactive(getInitialForm())
const errors = ref<RegisterFieldErrors>({})
const status = ref<'idle' | 'sending' | 'sent'>('idle')
const firstName = computed(() => form.username.trim().split(' ')[0] ?? '')

function validate(): RegisterFieldErrors {
  const result: RegisterFieldErrors = {}

  if (form.username.trim().length < 2) result.username = 'Enter your full name.'
  if (!EMAIL_REGEX.test(form.email)) result.email = 'Enter a valid email address.'
  if (!form.password) result.password = 'Choose a password.'
  if (form.password !== form.confirmPassword) result.confirmPassword = 'Passwords do not match.'

  return result
}

function validateField(key: RegisterFieldKey) {
  errors.value[key] = validate()[key]
}

const authStore = useAuthStore()

async function onSubmit() {
  errors.value = validate()
  if (Object.values(errors.value).some(Boolean)) return

  status.value = 'sending'

  try {
    const user = await authApi.register(form)
    const { access_token } = await authApi.login({
      email: user.email,
      password: form.password,
    })

    authStore.setSession(user, access_token)
    status.value = 'sent'
    alert(user.username)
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
    <CardHeader class="items-center px-6 pt-8 text-center sm:px-8" v-if="status != 'sent'">
      <RouterLink to="/">
        <TaskerLogo size="lg" />
      </RouterLink>
      <CardTitle class="mt-6 text-3xl">Create Your Account</CardTitle>
      <CardDescription class="mt-2">
        Start organizing your tasks with AI assistance
      </CardDescription>
    </CardHeader>

    <CardContent class="px-6 pb-14 sm:px-8 sm:pb-16">
      <div v-if="status === 'sent'" class="mt-10 text-center" role="status">
        <span
          class="mx-auto grid size-16 place-items-center rounded-full bg-success/15 text-success ring-1 ring-success/30"
          aria-hidden="true"
        >
          <CheckCircle2 class="size-8" />
        </span>

        <h3 class="mt-5 text-xl font-semibold">Registration sent</h3>
        <p class="mx-auto mt-2 max-w-xs text-muted-foreground">
          Thanks, {{ firstName }}. We’ve sent a verification token to {{ form.email }}. please reply
          to the token within 24 hours.
        </p>

        <Button variant="outline" class="mx-auto mt-6 h-11 w-full max-w-xs" @click="reset">
          Send another token
        </Button>
      </div>

      <form v-else class="mt-8 space-y-4" novalidate @submit.prevent="onSubmit">
        <FormTextField
          id="username"
          v-model="form.username"
          label="Username"
          autocomplete="username"
          :icon="UserRound"
          :error="errors.username"
          @blur="validateField('username')"
        />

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
        <FormTextField
          id="confirmPassword"
          v-model="form.confirmPassword"
          label="Confirm Password"
          type="password"
          autocomplete="new-password"
          :icon="Mail"
          :error="errors.confirmPassword"
          @blur="validateField('confirmPassword')"
        />

        <Button
          type="submit"
          :disabled="status === 'sending'"
          class="h-12 w-full rounded-xl font-semibold bg-linear-to-r from-primary to-violet-600 hover:brightness-110 shadow-lg shadow-primary/30"
        >
          <Spinner v-if="status === 'sending'" class="size-5" />
          <Send v-else class="size-5" />
          {{ status === 'sending' ? 'Sending…' : 'Register' }}
        </Button>
      </form>
      <div v-if="status != 'sent'">
        <div class="flex items-center gap-4 text-sm text-muted-foreground mt-8" role="separator">
          <Separator class="flex-1 bg-accent" />
          <span>or</span>
          <Separator class="flex-1 bg-accent" />
        </div>
        <div class="mt-4 text-center text-md text-muted-foreground">
          Already have an account?
          <RouterLink to="/login" class="text-primary hover:underline">Sign in</RouterLink>
        </div>
      </div>
    </CardContent>

    <div
      class="absolute inset-x-0 bottom-0 -z-10 h-28 bg-linear-to-t from-primary/15 to-transparent"
      aria-hidden="true"
    />
  </Card>
</template>
