<script setup lang="ts">
import type { VacancyMatch } from '@/types/models';
import { LoaderCircle } from 'lucide-vue-next';
import { computed } from 'vue';

const props = defineProps<{
    match: VacancyMatch | null;
    /** Just the number, for places that already say "Match" (a table column). */
    compact?: boolean;
}>();

const tone = computed(
    () =>
        ({
            strong: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300',
            partial: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300',
            weak: 'bg-muted text-muted-foreground',
        })[props.match?.verdict ?? 'weak'],
);
</script>

<template>
    <span v-if="match?.status === 'pending'" class="inline-flex items-center gap-1 text-xs text-muted-foreground" title="Scoring against your CV…">
        <LoaderCircle class="size-3 animate-spin" /> Scoring
    </span>
    <span
        v-else-if="match?.status === 'done'"
        :class="['inline-flex items-center rounded-md px-1.5 py-0.5 text-xs font-semibold tabular-nums', tone]"
        :title="`${match.verdict_label}: ${match.score} / 100`"
    >
        {{ match.score }}%<template v-if="!compact"> match</template>
    </span>
    <span v-else-if="match?.status === 'failed'" class="text-xs text-muted-foreground" :title="match.message ?? ''">Not scored</span>
</template>
