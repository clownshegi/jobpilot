<?php

namespace App\Enums;

/**
 * State of a result the AI service computes in the background (a match score, a cover letter).
 */
enum AiStatus: string
{
    case Pending = 'pending';
    case Done = 'done';
    case Failed = 'failed';
}
