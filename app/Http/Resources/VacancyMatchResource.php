<?php

namespace App\Http\Resources;

use App\Models\VacancyMatch;
use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

/**
 * @mixin VacancyMatch
 */
class VacancyMatchResource extends JsonResource
{
    /**
     * @return array<string, mixed>
     */
    public function toArray(Request $request): array
    {
        return [
            'vacancy_id' => $this->vacancy_id,
            'status' => $this->status->value,
            'score' => $this->score,
            'verdict' => $this->verdict?->value,
            'verdict_label' => $this->verdict?->label(),
            'skills' => $this->skills,
            'explanation' => $this->explanation ?? [],
            'message' => $this->message,
            'updated_at' => $this->updated_at?->toIso8601String(),
        ];
    }
}
