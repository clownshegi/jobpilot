<?php

namespace App\Jobs;

use App\Services\Ai\AiClient;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

/**
 * Removes a deleted vacancy's vector from the AI service. Takes the id: the model is already gone.
 */
class ForgetVacancyEmbedding implements ShouldQueue
{
    use Queueable;

    public int $tries = 5;

    /** @var list<int> */
    public array $backoff = [30, 120, 600];

    public function __construct(public int $vacancyId)
    {
        $this->onQueue('ai');
    }

    public function handle(AiClient $ai): void
    {
        $ai->forgetVacancy($this->vacancyId);
    }
}
