import { useUserEvent } from '@/composables/useUserEvent';
import type { Vacancy, VacancyMatch } from '@/types/models';
import { reactive } from 'vue';

/**
 * Match scores as they arrive over the websocket. Scoring runs in the background,
 * so a list rendered with "pending" fills in without a reload.
 */
export function useLiveMatches() {
    const updates = reactive(new Map<number, VacancyMatch>());

    useUserEvent<VacancyMatch>('vacancy-match.updated', (match) => updates.set(match.vacancy_id, match));

    const matchOf = (vacancy: Pick<Vacancy, 'id' | 'match'>): VacancyMatch | null => updates.get(vacancy.id) ?? vacancy.match ?? null;

    return { matchOf };
}
