<?php

namespace App\Jobs;

use App\Actions\ScoreVacancy;
use App\Models\Vacancy;
use Illuminate\Contracts\Queue\ShouldBeUniqueUntilProcessing;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Throwable;

/**
 * One pending score per vacancy: saving a vacancy twice in a row queues one AI call, not two.
 * The CV is read when the job runs, so the latest version is always used.
 */
class MatchVacancy implements ShouldBeUniqueUntilProcessing, ShouldQueue
{
    use Queueable;

    /** The AI service may be restarting or busy with a long cover letter. */
    public int $tries = 3;

    /** @var list<int> */
    public array $backoff = [15, 60];

    public int $timeout = 120;

    /** The vacancy may be deleted before the job runs; then there is nothing to do. */
    public bool $deleteWhenMissingModels = true;

    public function __construct(public Vacancy $vacancy)
    {
        $this->onQueue('ai');
    }

    public function uniqueId(): string
    {
        return (string) $this->vacancy->id;
    }

    public function handle(ScoreVacancy $scoreVacancy): void
    {
        $scoreVacancy->handle($this->vacancy);
    }

    public function failed(?Throwable $exception): void
    {
        app(ScoreVacancy::class)->fail($this->vacancy, "Couldn't calculate the match: the AI service is unavailable.");
    }
}
