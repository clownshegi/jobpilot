<script setup lang="ts">
import HeadingSmall from '@/components/HeadingSmall.vue';
import InputError from '@/components/InputError.vue';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { NativeSelect } from '@/components/ui/native-select';
import AppLayout from '@/layouts/AppLayout.vue';
import SettingsLayout from '@/layouts/settings/Layout.vue';
import { type BreadcrumbItem } from '@/types';
import type { Option } from '@/types/models';
import { Head, useForm } from '@inertiajs/vue3';
import { computed } from 'vue';

type Provider = 'server' | 'openai' | 'anthropic';

const props = defineProps<{
    settings: { provider: Provider; model: string; base_url: string; key_hint: string | null };
    providers: Option[];
}>();

const breadcrumbs: BreadcrumbItem[] = [{ title: 'AI', href: '/settings/ai' }];

const form = useForm({
    provider: props.settings.provider,
    model: props.settings.model,
    base_url: props.settings.base_url,
    api_key: '',
});

const modelPlaceholder = computed(() => (form.provider === 'anthropic' ? 'claude-sonnet-5-5' : 'gpt-4o-mini'));
// A saved key is only reused for the provider it was saved for.
const keySaved = computed(() => props.settings.key_hint !== null && form.provider === props.settings.provider);

const save = () =>
    form.put(route('ai-settings.update'), {
        preserveScroll: true,
        onSuccess: () => {
            form.reset('api_key');
            form.defaults();
        },
    });
</script>

<template>
    <AppLayout :breadcrumbs="breadcrumbs">
        <Head title="AI settings" />

        <SettingsLayout>
            <div class="space-y-6">
                <HeadingSmall
                    title="Cover letters"
                    description="JobPilot writes letters with its own model. You can use your own API key instead, for example to get letters from a larger hosted model."
                />

                <form class="space-y-5" @submit.prevent="save">
                    <div class="grid gap-2">
                        <Label for="provider">Written by</Label>
                        <NativeSelect id="provider" v-model="form.provider" :options="providers" />
                        <InputError :message="form.errors.provider" />
                    </div>

                    <template v-if="form.provider !== 'server'">
                        <div v-if="form.provider === 'openai'" class="grid gap-2">
                            <Label for="base_url">API address</Label>
                            <Input id="base_url" v-model="form.base_url" placeholder="https://api.openai.com/v1" />
                            <p class="text-xs text-muted-foreground">
                                Any OpenAI-compatible API, e.g. https://openrouter.ai/api/v1 or https://api.groq.com/openai/v1.
                            </p>
                            <InputError :message="form.errors.base_url" />
                        </div>

                        <div class="grid gap-2">
                            <Label for="model">Model</Label>
                            <Input id="model" v-model="form.model" :placeholder="modelPlaceholder" />
                            <InputError :message="form.errors.model" />
                        </div>

                        <div class="grid gap-2">
                            <Label for="api_key">API key</Label>
                            <Input
                                id="api_key"
                                v-model="form.api_key"
                                type="password"
                                autocomplete="off"
                                :placeholder="keySaved ? `Saved (${settings.key_hint}). Leave empty to keep it.` : 'Paste your key'"
                            />
                            <InputError :message="form.errors.api_key" />
                        </div>

                        <p class="rounded-lg border bg-muted/40 p-3 text-xs text-muted-foreground">
                            The key is stored encrypted and is never shown again. When you ask for a letter, your CV and the vacancy are sent to this
                            provider and it bills your account.
                        </p>
                    </template>

                    <p v-else-if="settings.key_hint" class="text-xs text-muted-foreground">Saving removes your stored API key.</p>

                    <div class="flex items-center gap-4">
                        <Button :disabled="form.processing || !form.isDirty">Save</Button>
                        <p v-if="form.recentlySuccessful" class="text-sm text-muted-foreground">Saved.</p>
                    </div>
                </form>
            </div>
        </SettingsLayout>
    </AppLayout>
</template>
