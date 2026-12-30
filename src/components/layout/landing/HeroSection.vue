<script setup lang="ts">
import Button from '@/components/ui/button/Button.vue'
import { Badge } from '@/components/ui/badge'
</script>
<template>
  <section class="flex items-center justify-between px-4 py-8 lg:p-12 lg:w-fit mx-auto">
    <div
      class="pointer-events-none absolute lg:hidden right-0 top-30 h-60 w-40 rounded-full bg-primary/40 blur-3xl"
      aria-hidden="true"
    />
    <div
      class="w-full lg:w-3xl flex flex-col items-center text-center lg:text-start lg:items-start justify-center gap-8"
    >
      <Badge
        variant="outline"
        class="rounded-full border-secondary-foreground/20 bg-secondary px-3.5 py-1.5 font-normal text-secondary-foreground/80"
      >
        Smarter Tasks. More Focus.
      </Badge>
      <div class="flex flex-col items-center lg:items-start gap-1">
        <h1 class="text-6xl font-bold">
          Organize Your Work with
          <span class="bg-linear-to-r from-primary to-violet-600 bg-clip-text text-transparent"
            >AI Assistant</span
          >
        </h1>
      </div>
      <p class="text-muted-foreground text-xl">
        A modern Kanban task manager with an integrated AI chatbot to help you stay productive.
      </p>
      <div class="flex gap-6">
        <RouterLink to="/register">
          <Button>Get Started</Button>
        </RouterLink>
        <RouterLink to="/about">
          <Button variant="outline" as-child>
            <RouterLink to="/about">Learn More</RouterLink>
          </Button>
        </RouterLink>
      </div>
    </div>
    <div class="hidden lg:block lg:max-w-2xl 2xl:max-w-3xl">
      <img src="@/images/landing-bg.png" alt="Hero Image" class="fade-all-edges" />
    </div>
  </section>
</template>
<style lang="css" scoped>
.fade-all-edges {
  /* Standard syntax */
  mask-image:
    linear-gradient(to right, transparent, black 15%, black 85%, transparent),
    linear-gradient(to bottom, transparent, black 15%, black 85%, transparent);
  mask-composite: intersect;

  /* Safari & older WebKit support */
  -webkit-mask-image:
    linear-gradient(to right, transparent, black 15%, black 85%, transparent),
    linear-gradient(to bottom, transparent, black 15%, black 85%, transparent);
  -webkit-mask-composite: source-in;
}
</style>
