<?php

namespace App\Models;

use App\Enums\AiStatus;
use App\Enums\MatchVerdict;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

/**
 * How well the user's CV fits a vacancy, as scored by the AI service.
 *
 * The foreign key is NOT NULL, so this relation is never null:
 *
 * @property-read Vacancy $vacancy
 */
class VacancyMatch extends Model
{
    protected $fillable = [
        'status',
        'score',
        'verdict',
        'skills',
        'explanation',
        'message',
    ];

    protected $attributes = [
        'status' => 'pending',
    ];

    protected function casts(): array
    {
        return [
            'status' => AiStatus::class,
            'verdict' => MatchVerdict::class,
            'score' => 'integer',
            'skills' => 'array',
            'explanation' => 'array',
        ];
    }

    /**
     * @return BelongsTo<Vacancy, $this>
     */
    public function vacancy(): BelongsTo
    {
        return $this->belongsTo(Vacancy::class);
    }
}
