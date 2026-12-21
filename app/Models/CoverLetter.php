<?php

namespace App\Models;

use App\Enums\AiStatus;
use App\Enums\LetterLanguage;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

/**
 * A cover-letter draft for a vacancy. Drafts are kept, so regenerating never loses an earlier one.
 *
 * The foreign key is NOT NULL, so this relation is never null:
 *
 * @property-read Vacancy $vacancy
 */
class CoverLetter extends Model
{
    protected $fillable = [
        'status',
        'language',
        'body',
        'model',
        'message',
    ];

    protected $attributes = [
        'status' => 'pending',
    ];

    protected function casts(): array
    {
        return [
            'status' => AiStatus::class,
            'language' => LetterLanguage::class,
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
