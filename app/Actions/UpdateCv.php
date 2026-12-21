<?php

namespace App\Actions;

use App\Models\User;

/**
 * Saves the user's CV and, if it changed, re-scores every vacancy against it.
 */
class UpdateCv
{
    public function __construct(private RequestVacancyMatch $requestMatch) {}

    /**
     * @return int how many vacancies are being re-scored
     */
    public function handle(User $user, ?string $cv): int
    {
        $user->cv = filled($cv) ? trim($cv) : null;
        if (! $user->isDirty('cv')) {
            return 0;
        }
        $user->save();

        $count = 0;
        foreach ($user->vacancies()->with('user')->lazyById() as $vacancy) {
            $this->requestMatch->handle($vacancy);
            $count++;
        }

        return $count;
    }
}
