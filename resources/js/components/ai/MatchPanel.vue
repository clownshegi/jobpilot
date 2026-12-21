<script setup lang="ts">
import MatchBadge from '@/components/ai/MatchBadge.vue';
import type { VacancyMatch } from '@/types/models';
import { Link } from '@inertiajs/vue3';
import { Check, X } from 'lucide-vue-next';
import { computed } from 'vue';

const props = defineProps<{
    match: VacancyMatch | null;
    hasCv: boolean;
    hasDescription: boolean;
}>();

const skillRows = computed(() => {
    const skills = props.match?.skills;
    if (!skills) {
        return [];
    }

    return [
        { title: 'Required', have: skills.matched_required, missing: skills.missing_required },
        { title: 'Nice to have', have: skills.matched_optional, missing: skills.missing_optional },
    ].filter((row) => row.have.length + row.missing.length > 0);
});
</script>

<template>
    <section class="space-y-3 rounded-xl border p-4">
        <div class="flex items-center justify-between gap-2">
            <h2 class="font-medium">Match with your CV</h2>
            <MatchBadge :match="match" />
        </div>

        <p v-if="!hasCv" class="text-sm text-muted-foreground">
            <Link :href="route('cv.edit')" class="font-medium text-foreground underline underline-offset-4">Add your CV</Link>
            to see how well you fit this vacancy and which skills are missing.
        </p>

        <p v-else-if="!match" class="text-sm text-muted-foreground">Not scored yet. Save the vacancy to score it.</p>

        <p v-else-if="match.status === 'pending'" class="text-sm text-muted-foreground">
            Comparing the vacancy with your CV. This takes a few seconds.
        </p>

        <p v-else-if="match.status === 'failed'" class="text-sm text-destructive">{{ match.message }}</p>

        <template v-else>
            <ul class="space-y-1 text-sm">
                <li v-for="line in match.explanation" :key="line">{{ line }}</li>
            </ul>

            <div v-for="row in skillRows" :key="row.title" class="space-y-1.5">
                <h3 class="text-xs font-medium uppercase tracking-wide text-muted-foreground">{{ row.title }}</h3>
                <div class="flex flex-wrap gap-1.5">
                    <span
                        v-for="skill in row.have"
                        :key="`have-${skill}`"
                        class="inline-flex items-center gap-1 rounded-md bg-emerald-100 px-1.5 py-0.5 text-xs text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300"
                    >
                        <Check class="size-3" />{{ skill }}
                    </span>
                    <span
                        v-for="skill in row.missing"
                        :key="`missing-${skill}`"
                        class="inline-flex items-center gap-1 rounded-md border border-dashed px-1.5 py-0.5 text-xs text-muted-foreground"
                    >
                        <X class="size-3" />{{ skill }}
                    </span>
                </div>
            </div>

            <p v-if="!hasDescription" class="text-xs text-muted-foreground">
                Scored from the title only. Paste the description for a more accurate result.
            </p>
        </template>
    </section>
</template>
