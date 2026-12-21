<?php

namespace App\Models;

use App\Enums\WorkMode;
use App\Observers\VacancyObserver;
use Database\Factories\VacancyFactory;
use Illuminate\Database\Eloquent\Attributes\ObservedBy;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Database\Eloquent\Relations\HasOne;

/**
 * Required foreign keys (NOT NULL), so these relations are never null:
 *
 * @property-read User $user
 * @property-read Company $company
 */
#[ObservedBy(VacancyObserver::class)]
class Vacancy extends Model
{
    /** @use HasFactory<VacancyFactory> */
    use HasFactory;

    protected $fillable = [
        'company_id',
        'title',
        'url',
        'location',
        'work_mode',
        'salary_min',
        'salary_max',
        'salary_currency',
        'source',
        'description',
    ];

    protected function casts(): array
    {
        return [
            'work_mode' => WorkMode::class,
            'salary_min' => 'integer',
            'salary_max' => 'integer',
        ];
    }

    /**
     * @return BelongsTo<User, $this>
     */
    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }

    /**
     * @return BelongsTo<Company, $this>
     */
    public function company(): BelongsTo
    {
        return $this->belongsTo(Company::class);
    }

    /**
     * @return HasOne<JobApplication, $this>
     */
    public function application(): HasOne
    {
        return $this->hasOne(JobApplication::class);
    }

    /**
     * @return HasOne<VacancyMatch, $this>
     */
    public function match(): HasOne
    {
        return $this->hasOne(VacancyMatch::class);
    }

    /**
     * @return HasMany<CoverLetter, $this>
     */
    public function coverLetters(): HasMany
    {
        return $this->hasMany(CoverLetter::class);
    }

    /**
     * @return HasOne<CoverLetter, $this>
     */
    public function latestCoverLetter(): HasOne
    {
        return $this->hasOne(CoverLetter::class)->latestOfMany();
    }

    /**
     * What the AI service reads. Changing any of these makes the match score stale.
     *
     * @return list<string>
     */
    public static function matchedAttributes(): array
    {
        return ['title', 'company_id', 'description'];
    }
}
