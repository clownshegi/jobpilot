<?php

namespace Database\Seeders;

use App\Actions\FillDemoWorkspace;
use App\Models\User;
use Illuminate\Database\Seeder;

/**
 * Demo data for local development and screenshots.
 * Log in as demo@jobpilot.test with the password "password" (the UserFactory default).
 */
class DatabaseSeeder extends Seeder
{
    public function run(FillDemoWorkspace $fillDemoWorkspace): void
    {
        $user = User::factory()->create([
            'name' => 'Demo User',
            'email' => 'demo@jobpilot.test',
            // With a CV every vacancy is queued for a match score (needs Horizon and the AI service).
            'cv' => FillDemoWorkspace::cv(),
        ]);

        $fillDemoWorkspace->handle($user);
    }
}
