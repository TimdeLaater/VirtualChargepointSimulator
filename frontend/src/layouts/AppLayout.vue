<script setup lang="ts">
import AppSidebar from '@/components/organisms/AppSidebar.vue'
import { RouterView } from 'vue-router'
</script>

<template>
  <div class="flex h-screen min-w-[1024px]">
    <AppSidebar />
    <main class="flex-1 overflow-auto">
      <RouterView />
    </main>
  </div>
</template>
