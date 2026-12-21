<?php

namespace App\Actions;

use App\Enums\AiStatus;
use App\Events\VacancyMatchUpdated;
use App\Models\Vacancy;
use App\Services\Ai\AiClient;

/**
 * Asks the AI service how well the user's CV fits the vacancy and stores the answer. Runs in a queued job.
 */
class ScoreVacancy
{
    public function __construct(private AiClient $ai) {}

    public function handle(Vacancy $vacancy): void
    {
        $cv = $vacancy->user->cv;
        if (blank($cv)) {
            return;
        }

        $result = $this->ai->match($cv, $vacancy);

        $match = $vacancy->match()->updateOrCreate([], [
            'status' => AiStatus::Done,
            'score' => $result->score,
            'verdict' => $result->verdict,
            'skills' => $result->skills,
            'explanation' => $result->explanation,
            'message' => null,
        ]);

        VacancyMatchUpdated::dispatch($match);
    }

    public function fail(Vacancy $vacancy, string $message): void
    {
        $match = $vacancy->match()->updateOrCreate([], ['status' => AiStatus::Failed, 'message' => $message]);

        VacancyMatchUpdated::dispatch($match);
    }
}
