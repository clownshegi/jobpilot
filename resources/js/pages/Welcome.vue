<script setup lang="ts">
import AppLogoIcon from '@/components/AppLogoIcon.vue';
import { Button } from '@/components/ui/button';
import { Head, Link } from '@inertiajs/vue3';
import { KanbanSquare, Link2, Radio, Sparkles } from 'lucide-vue-next';

const features = [
    { icon: KanbanSquare, title: 'Kanban pipeline', text: 'Drag applications from wishlist to offer. Every status change is kept in the history.' },
    { icon: Link2, title: 'Import by link', text: 'Paste a vacancy URL and a background job reads the title, company, salary and description.' },
    { icon: Radio, title: 'Live updates', text: 'Import progress and board changes arrive over websockets, no page reloads.' },
    {
        icon: Sparkles,
        title: 'AI matching',
        text: 'A Python service scores how well a vacancy fits your CV, lists missing skills and drafts a cover letter.',
    },
];
</script>

<template>
    <Head title="Job-search tracker" />

    <div class="min-h-screen bg-background text-foreground">
        <header class="mx-auto flex max-w-5xl items-center justify-between px-6 py-6">
            <div class="flex items-center gap-2 font-semibold">
                <span class="flex size-8 items-center justify-center rounded-md bg-sidebar-primary text-sidebar-primary-foreground">
                    <AppLogoIcon class="size-5 fill-current text-white dark:text-black" />
                </span>
                JobPilot
            </div>

            <nav class="flex items-center gap-2">
                <Button v-if="$page.props.auth.user" as-child>
                    <Link :href="route('dashboard')">Open dashboard</Link>
                </Button>
                <template v-else>
                    <Button variant="ghost" as-child>
                        <Link :href="route('login')">Log in</Link>
                    </Button>
                    <Button v-if="$page.props.demo" as-child>
                        <Link :href="route('demo.start')" method="post" as="button">Try the demo</Link>
                    </Button>
                    <Button v-else as-child>
                        <Link :href="route('register')">Register</Link>
                    </Button>
                </template>
            </nav>
        </header>

        <main class="mx-auto max-w-5xl px-6 pb-16 pt-12 lg:pt-20">
            <h1 class="max-w-2xl text-4xl font-semibold tracking-tight lg:text-5xl">Your job search, on autopilot.</h1>
            <p class="mt-4 max-w-2xl text-lg text-muted-foreground">
                Track every vacancy and application in one place instead of a spreadsheet: a kanban board, import by link and AI matching against your
                CV, with cover letters from a local model or the AI API of your choice.
            </p>
            <div v-if="$page.props.demo && !$page.props.auth.user" class="mt-6">
                <Button size="lg" as-child>
                    <Link :href="route('demo.start')" method="post" as="button">Try the demo, no sign-up</Link>
                </Button>
                <p class="mt-2 text-sm text-muted-foreground">You get your own sample data. It is deleted after a day.</p>
            </div>

            <div class="mt-12 grid gap-4 sm:grid-cols-2">
                <div v-for="feature in features" :key="feature.title" class="rounded-xl border bg-card p-5">
                    <component :is="feature.icon" class="size-5 text-muted-foreground" />
                    <h2 class="mt-3 font-medium">{{ feature.title }}</h2>
                    <p class="mt-1 text-sm text-muted-foreground">{{ feature.text }}</p>
                </div>
            </div>
        </main>
    </div>
</template>
