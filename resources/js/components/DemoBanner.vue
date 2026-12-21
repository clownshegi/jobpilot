<script setup lang="ts">
import type { SharedData } from '@/types';
import { usePage } from '@inertiajs/vue3';
import { computed } from 'vue';

const page = usePage<SharedData>();

const expiresAt = computed(() => page.props.auth.user?.demo_expires_at ?? null);
const hoursLeft = computed(() => (expiresAt.value ? Math.max(1, Math.round((Date.parse(expiresAt.value) - Date.now()) / 3_600_000)) : 0));
</script>

<template>
    <div v-if="expiresAt" class="border-b bg-muted/50 px-4 py-2 text-sm text-muted-foreground">
        Demo account: change anything you like. It is deleted in about {{ hoursLeft }} h.
    </div>
</template>
