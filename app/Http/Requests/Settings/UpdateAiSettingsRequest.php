<?php

namespace App\Http\Requests\Settings;

use App\Enums\LetterProvider;
use App\Models\User;
use App\Support\UrlGuard;
use Closure;
use Illuminate\Container\Attributes\CurrentUser;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class UpdateAiSettingsRequest extends FormRequest
{
    /**
     * @return array<string, mixed>
     */
    public function rules(#[CurrentUser] User $user): array
    {
        $saved = $user->aiSettings;
        // A saved key only carries over while the provider stays the same: an OpenAI key won't work for Claude.
        $hasUsableKey = $saved?->letter_api_key !== null && $saved->letter_provider->value === $this->input('provider');

        return [
            'provider' => ['required', Rule::enum(LetterProvider::class)],
            'model' => ['exclude_if:provider,server', 'required', 'string', 'max:200'],
            'base_url' => [
                'exclude_unless:provider,openai', 'required', 'string', 'max:500', 'url:https',
                // The AI service calls this URL, so it must not point into our own network.
                function (string $attribute, mixed $value, Closure $fail) {
                    if (! app(UrlGuard::class)->isAllowed((string) $value)) {
                        $fail('Use the public address of the API.');
                    }
                },
            ],
            'api_key' => ['exclude_if:provider,server', $hasUsableKey ? 'nullable' : 'required', 'string', 'min:8', 'max:500'],
        ];
    }

    /**
     * @return array<string, string>
     */
    public function messages(): array
    {
        return [
            'base_url.url' => 'Use an https:// address, for example https://openrouter.ai/api/v1.',
        ];
    }
}
