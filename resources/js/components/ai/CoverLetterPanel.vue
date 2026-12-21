<script setup lang="ts">
import InputError from '@/components/InputError.vue';
import { Button } from '@/components/ui/button';
import { NativeSelect } from '@/components/ui/native-select';
import { useUserEvent } from '@/composables/useUserEvent';
import type { CoverLetter, Option } from '@/types/models';
import { Link, useForm } from '@inertiajs/vue3';
import { useClipboard } from '@vueuse/core';
import { Copy, LoaderCircle, Sparkles } from 'lucide-vue-next';
import { ref, watch } from 'vue';

const props = defineProps<{
    vacancyId: number;
    letter: CoverLetter | null;
    hasCv: boolean;
    languages: Option[];
    /** Set when the user's own API key writes the letters. */
    ownModel?: string | null;
}>();

const current = ref<CoverLetter | null>(props.letter);
watch(
    () => props.letter,
    (letter) => (current.value = letter),
);

useUserEvent<CoverLetter>('cover-letter.updated', (letter) => {
    if (letter.vacancy_id === props.vacancyId && (!current.value || letter.id >= current.value.id)) {
        current.value = letter;
    }
});

const form = useForm({ language: props.letter?.language ?? 'English' });
const generate = () => form.post(route('cover-letters.store', { vacancy: props.vacancyId }), { preserveScroll: true, only: ['coverLetter'] });

const { copy, copied } = useClipboard({ legacy: true });
</script>

<template>
    <section class="space-y-3 rounded-xl border p-4">
        <div class="flex items-center justify-between gap-2">
            <h2 class="font-medium">Cover letter</h2>
            <span v-if="current?.status === 'done' && current.model" class="text-xs text-muted-foreground">{{ current.model }}</span>
        </div>

        <p v-if="!hasCv" class="text-sm text-muted-foreground">
            <Link :href="route('cv.edit')" class="font-medium text-foreground underline underline-offset-4">Add your CV</Link>
            first: the letter is written only from facts in it.
        </p>

        <template v-else>
            <div v-if="current?.status === 'pending'" class="flex items-center gap-2 text-sm text-muted-foreground">
                <LoaderCircle class="size-4 animate-spin" /> Writing a draft in {{ current.language }}. This can take up to a minute.
            </div>

            <p v-else-if="current?.status === 'failed'" class="text-sm text-destructive">{{ current.message }}</p>

            <div v-else-if="current?.body" class="space-y-2">
                <p class="max-h-96 overflow-y-auto whitespace-pre-line rounded-lg bg-muted/40 p-3 text-sm leading-relaxed">{{ current.body }}</p>
                <Button size="sm" variant="outline" @click="copy(current.body)"><Copy /> {{ copied ? 'Copied' : 'Copy' }}</Button>
            </div>

            <form class="flex flex-wrap items-center gap-2" @submit.prevent="generate">
                <NativeSelect v-model="form.language" :options="languages" class="w-36" aria-label="Language" />
                <Button size="sm" :disabled="form.processing || current?.status === 'pending'">
                    <Sparkles /> {{ current?.body ? 'Write another' : 'Write a draft' }}
                </Button>
            </form>
            <InputError :message="form.errors.language" />
            <p class="text-xs text-muted-foreground">
                <template v-if="ownModel">Written by {{ ownModel }} with your API key.</template>
                <template v-else>Written by JobPilot's model.</template>
                <Link :href="route('ai-settings.edit')" class="underline underline-offset-4">Change</Link>
            </p>
        </template>
    </section>
</template>
