import type { PageProps } from '@inertiajs/core';
import type { LucideIcon } from 'lucide-vue-next';
import type { VacancyImport } from './models';

export interface Auth {
    user: User | null;
}

export interface BreadcrumbItem {
    title: string;
    href: string;
}

export interface NavItem {
    title: string;
    href: string;
    icon?: LucideIcon;
    isActive?: boolean;
}

// Props shared with every page by HandleInertiaRequests, so usePage().props is typed everywhere.
declare module '@inertiajs/core' {
    interface PageProps {
        name: string;
        demo: boolean;
        quote: { message: string; author: string };
        auth: Auth;
        flash: { vacancyImport: VacancyImport | null };
        ziggy: {
            location: string;
            url: string;
            port: null | number;
            defaults: Record<string, unknown>;
            routes: Record<string, string>;
        };
    }
}

export type SharedData = PageProps;

export interface User {
    id: number;
    name: string;
    email: string;
    avatar?: string;
    email_verified_at: string | null;
    /** Set for temporary public-demo accounts. */
    demo_expires_at: string | null;
    created_at: string;
    updated_at: string;
}

export type BreadcrumbItemType = BreadcrumbItem;
