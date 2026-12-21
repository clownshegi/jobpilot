<?php

namespace App\Services\Ai;

use App\Enums\MatchVerdict;

final readonly class MatchResult
{
    /**
     * @param  array{matched_required: list<string>, missing_required: list<string>, matched_optional: list<string>, missing_optional: list<string>}  $skills
     * @param  list<string>  $explanation
     */
    public function __construct(
        public int $score,
        public MatchVerdict $verdict,
        public array $skills,
        public array $explanation,
    ) {}

    /**
     * @param  array<string, mixed>  $data  the /v1/match response
     */
    public static function fromResponse(array $data): self
    {
        /** @var array<string, list<string>> $skills */
        $skills = $data['skills'] ?? [];

        return new self(
            score: (int) $data['score'],
            verdict: MatchVerdict::from((string) $data['verdict']),
            skills: [
                'matched_required' => $skills['matched_required'] ?? [],
                'missing_required' => $skills['missing_required'] ?? [],
                'matched_optional' => $skills['matched_optional'] ?? [],
                'missing_optional' => $skills['missing_optional'] ?? [],
            ],
            explanation: array_values(array_map('strval', (array) ($data['explanation'] ?? []))),
        );
    }
}
