<?php

namespace App\Actions;

use App\Enums\LetterLanguage;
use App\Events\CoverLetterUpdated;
use App\Jobs\GenerateCoverLetter;
use App\Models\CoverLetter;
use App\Models\Vacancy;

class RequestCoverLetter
{
    public function handle(Vacancy $vacancy, LetterLanguage $language): CoverLetter
    {
        $letter = $vacancy->coverLetters()->create(['language' => $language]);

        GenerateCoverLetter::dispatch($letter);
        CoverLetterUpdated::dispatch($letter);

        return $letter;
    }
}
