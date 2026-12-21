<?php

namespace App\Jobs;

use App\Actions\WriteCoverLetter;
use App\Models\CoverLetter;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Throwable;

class GenerateCoverLetter implements ShouldQueue
{
    use Queueable;

    public int $tries = 2;

    /** @var list<int> */
    public array $backoff = [30];

    /** A local LLM writing ~200 words; keep below the queue's retry_after (330 s). */
    public int $timeout = 300;

    public bool $deleteWhenMissingModels = true;

    public function __construct(public CoverLetter $letter)
    {
        $this->onQueue('ai');
    }

    public function handle(WriteCoverLetter $writeCoverLetter): void
    {
        $writeCoverLetter->handle($this->letter);
    }

    public function failed(?Throwable $exception): void
    {
        app(WriteCoverLetter::class)->fail($this->letter, "Couldn't write the letter: the AI service is unavailable.");
    }
}
