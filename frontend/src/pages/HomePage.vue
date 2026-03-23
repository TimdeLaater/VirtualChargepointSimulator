<script setup lang="ts">
import { onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useConnectionsStore } from '@/stores/connections'
import ConnectionListItem from '@/components/molecules/ConnectionListItem.vue'
import { Button } from '@/components/ui/button'

const router = useRouter()
const connectionsStore = useConnectionsStore()

const recentConnections = computed(() =>
  [...connectionsStore.connections]
    .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    .slice(0, 5)
)

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
})

onMounted(() => {
  connectionsStore.fetchConnections()
})
</script>

<template>
  <div class="p-6 max-w-3xl mx-auto">
    <h1 class="text-[19px] font-medium text-foreground">{{ greeting }}</h1>

    <!-- Recent connections -->
    <section class="mt-6">
      <h2 class="text-[14px] font-medium text-foreground mb-3">Recent connections</h2>

      <div v-if="recentConnections.length" class="border border-border rounded-xl overflow-hidden divide-y divide-border">
        <ConnectionListItem
          v-for="conn in recentConnections"
          :key="conn.id"
          :connection="conn"
        />
      </div>

      <div
        v-else
        class="border border-dashed border-border rounded-xl p-8 text-center cursor-pointer hover:border-muted-foreground transition-colors"
        @click="router.push('/connections/new')"
      >
        <p class="text-[13px] text-muted-foreground">No connections yet</p>
        <p class="text-[12px] text-muted-foreground mt-1">Set up your first connection to get started</p>
      </div>
    </section>

    <!-- Quick start -->
    <section class="mt-8">
      <div class="flex items-center justify-between mb-3">
        <h2 class="text-[14px] font-medium text-foreground">Quick start</h2>
      </div>
      <div class="flex gap-3">
        <Button variant="outline" @click="router.push('/connections/new')">
          + New connection
        </Button>
      </div>
    </section>
  </div>
</template>
