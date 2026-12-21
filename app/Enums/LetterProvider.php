<?php

namespace App\Enums;

/**
 * Who writes a user's cover letters: the AI service's own model, or a hosted API with the user's key.
 */
enum LetterProvider: string
{
    case Server = 'server';
    case OpenAi = 'openai';
    case Anthropic = 'anthropic';

    public function label(): string
    {
        return match ($this) {
            self::Server => "JobPilot's model",
            self::OpenAi => 'OpenAI-compatible API (OpenAI, OpenRouter, Groq…)',
            self::Anthropic => 'Anthropic (Claude)',
        };
    }

    /**
     * @return list<array{value: string, label: string}>
     */
    public static function options(): array
    {
        return array_map(
            fn (self $provider) => ['value' => $provider->value, 'label' => $provider->label()],
            self::cases(),
        );
    }
}
