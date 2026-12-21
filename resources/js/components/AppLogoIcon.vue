<script setup lang="ts">
import type { HTMLAttributes } from 'vue';

defineOptions({
    inheritAttrs: false,
});

interface Props {
    className?: HTMLAttributes['class'];
}

defineProps<Props>();
</script>

<template>
    <!-- Paper plane: the "pilot" in JobPilot. Coloured via fill-current by the caller. -->
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" :class="className" v-bind="$attrs">
        <path d="M21.4 2.6c.6-.25 1.2.35.95.95l-7.7 18.3c-.3.7-1.3.65-1.55-.07l-2.3-6.63-6.63-2.3c-.72-.25-.77-1.25-.07-1.55l17.3-8.7Z" />
    </svg>
</template>
