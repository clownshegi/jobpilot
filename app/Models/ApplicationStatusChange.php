<?php

namespace App\Models;

use App\Enums\ApplicationStatus;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

/**
 * The foreign key is NOT NULL, so this relation is never null:
 *
 * @property-read JobApplication $jobApplication
 */
class ApplicationStatusChange extends Model
{
    public const UPDATED_AT = null;

    protected $fillable = [
        'from_status',
        'to_status',
    ];

    protected function casts(): array
    {
        return [
            'from_status' => ApplicationStatus::class,
            'to_status' => ApplicationStatus::class,
        ];
    }

    /**
     * @return BelongsTo<JobApplication, $this>
     */
    public function jobApplication(): BelongsTo
    {
        return $this->belongsTo(JobApplication::class);
    }
}
