<script setup lang="ts">
defineProps<{
  color?: 'purple' | 'teal' | 'gray' | 'blue'
}>()

const colorClasses: Record<string, string> = {
  purple: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300',
  teal: 'bg-teal-100 text-teal-700 dark:bg-teal-900/30 dark:text-teal-300',
  gray: 'bg-gray-100 text-gray-600 dark:bg-gray-800/50 dark:text-gray-400',
  blue: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
}
</script>

<template>
  <span
    class="inline-flex items-center px-1.5 py-0.5 rounded-md text-[11px] font-medium"
    :class="colorClasses[color ?? 'gray']"
  >
    <slot />
  </span>
</template>
