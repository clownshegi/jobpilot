<script setup lang="ts">
import HeadingSmall from '@/components/HeadingSmall.vue';
import InputError from '@/components/InputError.vue';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import AppLayout from '@/layouts/AppLayout.vue';
import SettingsLayout from '@/layouts/settings/Layout.vue';
import { type BreadcrumbItem } from '@/types';
import { Head, useForm } from '@inertiajs/vue3';

const props = defineProps<{
    cv: string;
    status?: string;
}>();

const breadcrumbs: BreadcrumbItem[] = [{ title: 'CV', href: '/settings/cv' }];

const form = useForm({ cv: props.cv });

const save = () => form.put(route('cv.update'), { preserveScroll: true, onSuccess: () => form.defaults() });
</script>

<template>
    <AppLayout :breadcrumbs="breadcrumbs">
        <Head title="CV" />

        <SettingsLayout>
            <div class="space-y-6">
                <HeadingSmall
                    title="Your CV"
                    description="Paste it as plain text. Every vacancy gets a match score against it, and cover letters are written from it."
                />

                <form class="space-y-4" @submit.prevent="save">
                    <div class="grid gap-2">
                        <Label for="cv">CV</Label>
                        <Textarea
                            id="cv"
                            v-model="form.cv"
                            rows="18"
                            class="font-mono text-xs leading-relaxed"
                            placeholder="Laravel developer with 3 years of experience. Skills: PHP, Laravel, PostgreSQL, Redis, Docker…"
                        />
                        <InputError :message="form.errors.cv" />
                        <p class="text-xs text-muted-foreground">
                            Your CV goes only to JobPilot's AI service. With its default local models it never leaves your machine; if the service is
                            set up with a hosted AI API, that provider receives it too.
                        </p>
                    </div>

                    <div class="flex items-center gap-4">
                        <Button :disabled="form.processing || !form.isDirty">Save CV</Button>
                        <p v-if="status" class="text-sm text-muted-foreground">{{ status }}</p>
                    </div>
                </form>
            </div>
        </SettingsLayout>
    </AppLayout>
</template>
