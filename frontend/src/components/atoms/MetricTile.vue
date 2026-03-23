<script setup lang="ts">
defineProps<{
  label: string
  value: string | number
  unit?: string
}>()
</script>

<template>
  <div class="bg-card rounded-lg px-3 py-2 min-w-[80px]">
    <div class="text-[10px] font-medium uppercase tracking-[0.05em] text-muted-foreground">
      {{ label }}
    </div>
    <div class="text-[16px] font-medium text-foreground mt-0.5">
      {{ value }}
      <span v-if="unit" class="text-[11px] text-muted-foreground">{{ unit }}</span>
    </div>
  </div>
</template>
