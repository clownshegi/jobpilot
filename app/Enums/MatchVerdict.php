<?php

namespace App\Enums;

enum MatchVerdict: string
{
    case Strong = 'strong';
    case Partial = 'partial';
    case Weak = 'weak';

    public function label(): string
    {
        return match ($this) {
            self::Strong => 'Strong match',
            self::Partial => 'Partial match',
            self::Weak => 'Weak match',
        };
    }
}
