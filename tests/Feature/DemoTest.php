<?php

use App\Enums\ApplicationStatus;
use App\Enums\LetterLanguage;
use App\Jobs\ForgetVacancyEmbedding;
use App\Jobs\GenerateCoverLetter;
use App\Jobs\MatchVacancy;
use App\Models\User;
use App\Models\Vacancy;
use Illuminate\Support\Facades\Queue;

beforeEach(function () {
    config(['demo.enabled' => true, 'demo.ttl_hours' => 24, 'demo.letters_per_account' => 2]);
    Queue::fake([MatchVacancy::class, GenerateCoverLetter::class, ForgetVacancyEmbedding::class]);
});

test('a visitor gets their own demo account with sample data', function () {
    $this->post(route('demo.start'))->assertRedirect(route('dashboard'));

    $user = User::sole();
    $this->assertAuthenticatedAs($user);
    expect($user)
        ->isDemo()->toBeTrue()
        ->email->toEndWith('@demo.invalid')
        ->email_verified_at->not->toBeNull()
        ->cv->toContain('Laravel')
        ->and($user->demo_expires_at->diffInHours(now()->addDay()))->toBeLessThan(1)
        ->and($user->vacancies()->count())->toBe(10)
        ->and($user->jobApplications()->where('status', ApplicationStatus::Offer)->count())->toBe(1);
    Queue::assertPushed(MatchVacancy::class, 10);
});

test('two visitors never share data', function () {
    $this->post(route('demo.start'));
    auth()->logout();
    $this->post(route('demo.start'));

    expect(User::count())->toBe(2)
        ->and(Vacancy::distinct()->count('user_id'))->toBe(2);
});

test('demo accounts are created only in demo mode', function () {
    config(['demo.enabled' => false]);

    $this->post(route('demo.start'))->assertNotFound();
    expect(User::count())->toBe(0);
});

test('one visitor can start only a few demo accounts an hour', function () {
    foreach (range(1, 5) as $_) {
        $this->post(route('demo.start'));
        auth()->logout();
    }

    $this->post(route('demo.start'))->assertTooManyRequests();
});

test('sign-up is closed in demo mode', function () {
    $this->get(route('register'))->assertNotFound();
    $this->post(route('register'), [
        'name' => 'X', 'email' => 'x@example.com', 'password' => 'password', 'password_confirmation' => 'password',
    ])->assertNotFound();

    config(['demo.enabled' => false]);
    $this->get(route('register'))->assertOk();
});

test('expired demo accounts are deleted with their data, others are kept', function () {
    $this->post(route('demo.start'));
    $expired = User::sole();
    $active = User::factory()->create(['demo_expires_at' => now()->addDays(2)]);
    $real = User::factory()->create();

    $this->travel(25)->hours();
    $this->artisan('demo:prune')->expectsOutputToContain('Deleted 1 expired demo account(s).')->assertSuccessful();

    expect(User::find($expired->id))->toBeNull()
        ->and(Vacancy::where('user_id', $expired->id)->exists())->toBeFalse()
        ->and($active->fresh())->not->toBeNull()
        ->and($real->fresh())->not->toBeNull();
    // Each vacancy's embedding is removed from the AI service too.
    Queue::assertPushed(ForgetVacancyEmbedding::class, 10);
});

test('a demo account can write only a few cover letters', function () {
    $this->post(route('demo.start'));
    $vacancies = User::sole()->vacancies()->take(3)->get();

    foreach ($vacancies->take(2) as $vacancy) {
        $this->post(route('cover-letters.store', $vacancy), ['language' => LetterLanguage::English->value])->assertSessionHasNoErrors();
    }

    $this->post(route('cover-letters.store', $vacancies[2]), ['language' => LetterLanguage::English->value])
        ->assertSessionHasErrors(['language' => 'A demo account can write 2 letters. Your own instance has no limit.']);
});

test('the landing page offers the demo', function () {
    $this->get(route('home'))->assertInertia(fn ($page) => $page->where('demo', true));
});
