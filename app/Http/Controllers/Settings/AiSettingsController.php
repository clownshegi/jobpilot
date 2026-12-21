<?php

namespace App\Http\Controllers\Settings;

use App\Actions\UpdateAiSettings;
use App\Enums\LetterProvider;
use App\Http\Controllers\Controller;
use App\Http\Requests\Settings\UpdateAiSettingsRequest;
use App\Models\User;
use Illuminate\Container\Attributes\CurrentUser;
use Illuminate\Http\RedirectResponse;
use Inertia\Inertia;
use Inertia\Response;

class AiSettingsController extends Controller
{
    public function edit(#[CurrentUser] User $user): Response
    {
        $settings = $user->aiSettings;

        return Inertia::render('settings/Ai', [
            'settings' => [
                'provider' => $settings->letter_provider->value ?? LetterProvider::Server->value,
                'model' => $settings->letter_model ?? '',
                'base_url' => $settings->letter_base_url ?? 'https://api.openai.com/v1',
                // Never the key itself: only whether one is saved and its last characters.
                'key_hint' => $settings?->keyHint(),
            ],
            'providers' => LetterProvider::options(),
        ]);
    }

    public function update(UpdateAiSettingsRequest $request, #[CurrentUser] User $user, UpdateAiSettings $updateAiSettings): RedirectResponse
    {
        $updateAiSettings->handle(
            $user,
            $request->enum('provider', LetterProvider::class) ?? LetterProvider::Server,
            model: $request->string('model')->trim()->value(),
            baseUrl: $request->string('base_url')->trim()->value(),
            apiKey: $request->string('api_key')->trim()->value(),
        );

        return back();
    }
}
