<?php

namespace App\Models;

use App\Enums\LetterProvider;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

/**
 * A user's choice of model for cover letters, with their own API key (encrypted at rest).
 *
 * @property-read User $user
 */
class AiSettings extends Model
{
    protected $table = 'ai_settings';

    protected $fillable = [
        'letter_provider',
        'letter_model',
        'letter_base_url',
        'letter_api_key',
    ];

    protected $attributes = [
        'letter_provider' => 'server',
    ];

    /** The key goes to the AI service only, never back to a browser. */
    protected $hidden = [
        'letter_api_key',
    ];

    protected function casts(): array
    {
        return [
            'letter_provider' => LetterProvider::class,
            'letter_api_key' => 'encrypted',
        ];
    }

    /**
     * @return BelongsTo<User, $this>
     */
    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }

    public function usesOwnKey(): bool
    {
        return $this->letter_provider !== LetterProvider::Server && filled($this->letter_api_key);
    }

    /**
     * Last characters of the key, so the user can tell which one is saved.
     */
    public function keyHint(): ?string
    {
        return filled($this->letter_api_key) ? '…'.substr((string) $this->letter_api_key, -4) : null;
    }
}
