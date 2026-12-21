<?php

namespace App\Enums;

/**
 * Languages a cover letter can be drafted in: the ones the local model writes well.
 */
enum LetterLanguage: string
{
    case English = 'English';
    case Czech = 'Czech';
    case German = 'German';
    case Polish = 'Polish';
    case Ukrainian = 'Ukrainian';

    /**
     * @return list<array{value: string, label: string}>
     */
    public static function options(): array
    {
        return array_map(fn (self $language) => ['value' => $language->value, 'label' => $language->value], self::cases());
    }
}
