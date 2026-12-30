<script setup lang="ts">
import { Button } from '@/components/ui/button'
</script>

<template>
  <section class="py-20 bg-(image:--wavy-img) bg-no-repeat bg-cover text-primary-foreground">
    <div class="container mx-auto px-4 text-center">
      <h2 class="text-4xl font-bold mb-4">Ready to Get Started?</h2>
      <p class="text-xl mb-8">Join thousands of users who never miss a task</p>
      <RouterLink to="/register">
        <Button size="lg"> Create Free Account </Button>
      </RouterLink>
    </div>
  </section>
</template>
<style lang="css" scoped></style>
