<?php

namespace App\Actions;

use App\Models\User;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;

/**
 * A temporary account for a public-demo visitor: the sample CV and vacancies, nothing shared with
 * other visitors. PruneDemoAccounts deletes it after config('demo.ttl_hours').
 */
class StartDemo
{
    public function __construct(private FillDemoWorkspace $fillDemoWorkspace) {}

    public function handle(): User
    {
        return DB::transaction(function () {
            $user = User::create([
                'name' => 'Demo visitor',
                // .invalid can never be a real mailbox, so nothing is ever sent anywhere.
                'email' => 'demo-'.Str::lower((string) Str::ulid()).'@demo.invalid',
                'password' => Str::password(32),
                'cv' => FillDemoWorkspace::cv(),
            ]);
            $user->forceFill([
                'email_verified_at' => now(),
                'demo_expires_at' => now()->addHours(config()->integer('demo.ttl_hours')),
            ])->save();

            $this->fillDemoWorkspace->handle($user);

            return $user;
        });
    }
}
