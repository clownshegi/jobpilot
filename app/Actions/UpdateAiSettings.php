<?php

namespace App\Actions;

use App\Enums\LetterProvider;
use App\Models\User;

class UpdateAiSettings
{
    /**
     * Values come from a validated UpdateAiSettingsRequest; an empty $apiKey keeps the saved key.
     */
    public function handle(User $user, LetterProvider $provider, string $model, string $baseUrl, string $apiKey): void
    {
        if ($provider === LetterProvider::Server) {
            // Going back to JobPilot's model: don't keep a key that is no longer used.
            $user->aiSettings()->delete();

            return;
        }

        $settings = $user->aiSettings()->firstOrNew();
        $settings->fill([
            'letter_provider' => $provider,
            'letter_model' => $model,
            'letter_base_url' => $provider === LetterProvider::OpenAi ? $baseUrl : null,
        ]);
        if ($apiKey !== '') {
            $settings->letter_api_key = $apiKey;
        }
        $settings->save();
    }
}
