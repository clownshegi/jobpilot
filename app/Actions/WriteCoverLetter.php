<?php

namespace App\Actions;

use App\Enums\AiStatus;
use App\Events\CoverLetterUpdated;
use App\Models\CoverLetter;
use App\Services\Ai\AiClient;

/**
 * Has the AI service draft the letter from the user's CV. Runs in a queued job.
 */
class WriteCoverLetter
{
    public function __construct(private AiClient $ai) {}

    public function handle(CoverLetter $letter): void
    {
        $vacancy = $letter->vacancy;
        $cv = $vacancy->user->cv;

        if (blank($cv)) {
            $this->fail($letter, 'Add your CV first: the letter is written from it.');

            return;
        }

        $draft = $this->ai->coverLetter($cv, $vacancy, $letter->language->value, $vacancy->user->aiSettings);

        $letter->update(['status' => AiStatus::Done, 'body' => $draft['text'], 'model' => $draft['model']]);
        CoverLetterUpdated::dispatch($letter);
    }

    public function fail(CoverLetter $letter, string $message): void
    {
        $letter->update(['status' => AiStatus::Failed, 'message' => $message]);
        CoverLetterUpdated::dispatch($letter);
    }
}
