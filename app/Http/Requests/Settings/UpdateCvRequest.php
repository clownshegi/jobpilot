<?php

namespace App\Http\Requests\Settings;

use Illuminate\Foundation\Http\FormRequest;

class UpdateCvRequest extends FormRequest
{
    /**
     * @return array<string, mixed>
     */
    public function rules(): array
    {
        return [
            // The AI service needs some text to work with; an empty field removes the CV.
            'cv' => ['nullable', 'string', 'min:50', 'max:20000'],
        ];
    }

    /**
     * @return array<string, string>
     */
    public function messages(): array
    {
        return [
            'cv.min' => 'Paste a bit more of your CV: at least :min characters.',
        ];
    }
}
