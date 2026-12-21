<?php

namespace App\Actions;

use App\Models\User;
use App\Models\Vacancy;

class PruneDemoAccounts
{
    /**
     * Deletes demo accounts past their expiry time and returns how many there were.
     */
    public function handle(): int
    {
        $expired = User::query()->whereNotNull('demo_expires_at')->where('demo_expires_at', '<=', now())->get();

        foreach ($expired as $user) {
            // One by one through Eloquent, so the observer also removes each vacancy's embedding
            // from the AI service; a cascading delete in the database would leave them behind.
            $user->vacancies()->each(fn (Vacancy $vacancy) => $vacancy->delete());
            $user->delete();
        }

        return $expired->count();
    }
}
