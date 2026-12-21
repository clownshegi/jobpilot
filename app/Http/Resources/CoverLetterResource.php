<?php

namespace App\Http\Resources;

use App\Models\CoverLetter;
use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

/**
 * @mixin CoverLetter
 */
class CoverLetterResource extends JsonResource
{
    /**
     * @return array<string, mixed>
     */
    public function toArray(Request $request): array
    {
        return [
            'id' => $this->id,
            'vacancy_id' => $this->vacancy_id,
            'status' => $this->status->value,
            'language' => $this->language->value,
            'body' => $this->body,
            'model' => $this->model,
            'message' => $this->message,
            'created_at' => $this->created_at?->toIso8601String(),
        ];
    }
}
