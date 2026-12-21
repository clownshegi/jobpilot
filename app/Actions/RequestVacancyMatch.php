<?php

namespace App\Actions;

use App\Enums\AiStatus;
use App\Events\VacancyMatchUpdated;
use App\Jobs\MatchVacancy;
use App\Models\Vacancy;

/**
 * Marks a vacancy's match score as being recalculated and queues the AI call.
 * Without a CV there is nothing to match against, so any old score is removed instead.
 */
class RequestVacancyMatch
{
    public function handle(Vacancy $vacancy): void
    {
        if (blank($vacancy->user->cv)) {
            $vacancy->match()->delete();

            return;
        }

        $match = $vacancy->match()->updateOrCreate([], ['status' => AiStatus::Pending, 'message' => null]);

        MatchVacancy::dispatch($vacancy);
        VacancyMatchUpdated::dispatch($match);
    }
}
