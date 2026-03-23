import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      component: () => import('@/layouts/AppLayout.vue'),
      children: [
        { path: '', name: 'home', component: () => import('@/pages/HomePage.vue') },
        { path: 'charger-configs', name: 'charger-configs', component: () => import('@/pages/ChargerConfigsPage.vue') },
        { path: 'charger-configs/new', name: 'new-charger-config', component: () => import('@/pages/NewChargerConfigPage.vue') },
        { path: 'backoffice-configs', name: 'backoffice-configs', component: () => import('@/pages/BackofficeConfigsPage.vue') },
        { path: 'connections/new', name: 'new-connection', component: () => import('@/pages/NewConnectionPage.vue') },
        { path: 'connections/:id', name: 'live-connection', component: () => import('@/pages/LiveConnectionPage.vue'), props: true },
      ],
    },
  ],
})

export default router
