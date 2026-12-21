<?php

namespace App\Observers;

use App\Actions\RequestVacancyMatch;
use App\Jobs\ForgetVacancyEmbedding;
use App\Models\Vacancy;
use Illuminate\Contracts\Events\ShouldHandleEventsAfterCommit;

/**
 * Keeps match scores in step with vacancies, however a vacancy is created or edited
 * (the form, an import by link, the seeder).
 */
class VacancyObserver implements ShouldHandleEventsAfterCommit
{
    public function __construct(private RequestVacancyMatch $requestMatch) {}

    public function created(Vacancy $vacancy): void
    {
        $this->requestMatch->handle($vacancy);
    }

    public function updated(Vacancy $vacancy): void
    {
        if ($vacancy->wasChanged(Vacancy::matchedAttributes())) {
            $this->requestMatch->handle($vacancy);
        }
    }

    public function deleted(Vacancy $vacancy): void
    {
        // Without a CV the vacancy is never sent to the AI service. A vector left behind after a CV was
        // removed is harmless: ranking only looks at the vacancy ids Laravel passes in.
        if (filled($vacancy->user->cv)) {
            ForgetVacancyEmbedding::dispatch($vacancy->id);
        }
    }
}
