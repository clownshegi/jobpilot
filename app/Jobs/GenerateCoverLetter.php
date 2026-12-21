<?php

namespace App\Jobs;

use App\Actions\WriteCoverLetter;
use App\Exceptions\AiServiceException;
use App\Models\CoverLetter;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Support\Str;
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
        // A provider's own message ("invalid API key", "model not found") tells the user what to fix.
        $reason = $exception instanceof AiServiceException ? $exception->getMessage() : 'the AI service is unavailable.';

        app(WriteCoverLetter::class)->fail($this->letter, Str::limit("Couldn't write the letter. {$reason}", 250));
    }
}
