<?php

namespace App\Http\Requests;

use App\Enums\AiStatus;
use App\Enums\LetterLanguage;
use App\Models\CoverLetter;
use App\Models\User;
use App\Models\Vacancy;
use Illuminate\Container\Attributes\CurrentUser;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;
use Illuminate\Validation\Validator;

class StoreCoverLetterRequest extends FormRequest
{
    /**
     * @return array<string, mixed>
     */
    public function rules(): array
    {
        return [
            'language' => ['required', Rule::enum(LetterLanguage::class)],
        ];
    }

    /**
     * @return array<int, callable(Validator): void>
     */
    public function after(#[CurrentUser] User $user): array
    {
        return [
            function (Validator $validator) use ($user) {
                if (blank($user->cv)) {
                    $validator->errors()->add('language', 'Add your CV in Settings first: the letter is written from it.');
                }

                $limit = config()->integer('demo.letters_per_account');
                if ($user->isDemo() && CoverLetter::whereRelation('vacancy', 'user_id', $user->id)->count() >= $limit) {
                    $validator->errors()->add('language', "A demo account can write {$limit} letters. Your own instance has no limit.");
                }

                /** @var Vacancy $vacancy */
                $vacancy = $this->route('vacancy');
                if ($vacancy->coverLetters()->where('status', AiStatus::Pending)->exists()) {
                    $validator->errors()->add('language', 'A letter for this vacancy is already being written.');
                }
            },
        ];
    }
}
