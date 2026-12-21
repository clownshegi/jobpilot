<?php

namespace App\Http\Controllers;

use App\Actions\RequestCoverLetter;
use App\Enums\LetterLanguage;
use App\Http\Requests\StoreCoverLetterRequest;
use App\Models\Vacancy;
use Illuminate\Http\RedirectResponse;
use Illuminate\Support\Facades\Gate;

class CoverLetterController extends Controller
{
    public function store(StoreCoverLetterRequest $request, Vacancy $vacancy, RequestCoverLetter $requestCoverLetter): RedirectResponse
    {
        Gate::authorize('update', $vacancy);

        $requestCoverLetter->handle($vacancy, $request->enum('language', LetterLanguage::class) ?? LetterLanguage::English);

        return back();
    }
}
