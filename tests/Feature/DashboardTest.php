<?php

use App\Enums\AiStatus;
use App\Enums\ApplicationStatus;
use App\Enums\MatchVerdict;
use App\Jobs\MatchVacancy;
use App\Models\User;
use App\Models\Vacancy;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Queue;

uses(RefreshDatabase::class);

beforeEach(fn () => Queue::fake([MatchVacancy::class]));

/**
 * A vacancy whose application went through the given statuses, recorded like the board does.
 */
function applicationThrough(User $user, ApplicationStatus ...$statuses): Vacancy
{
    $vacancy = Vacancy::factory()->for($user)->create();
    $application = $vacancy->application()->create(['status' => $statuses[0], 'position' => 0]);
    foreach (array_slice($statuses, 1) as $status) {
        $application->statusChanges()->create(['from_status' => $application->status, 'to_status' => $status]);
        $application->update(['status' => $status]);
    }

    return $vacancy;
}

function scored(Vacancy $vacancy, int $score): Vacancy
{
    // With a CV on file, creating the vacancy already queued a pending match.
    $vacancy->match()->updateOrCreate([], [
        'status' => AiStatus::Done,
        'score' => $score,
        'verdict' => $score >= 70 ? MatchVerdict::Strong : MatchVerdict::Weak,
        'skills' => [],
        'explanation' => [],
    ]);

    return $vacancy;
}

test('guests are redirected to the login page', function () {
    $this->get('/dashboard')->assertRedirect('/login');
});

test('authenticated users can visit the dashboard', function () {
    $this->actingAs(User::factory()->create())->get('/dashboard')->assertOk();
});

test('the funnel counts how far each application got', function () {
    $user = User::factory()->create();
    applicationThrough($user, ApplicationStatus::Wishlist);
    applicationThrough($user, ApplicationStatus::Applied);
    applicationThrough($user, ApplicationStatus::Applied, ApplicationStatus::Rejected);
    applicationThrough($user, ApplicationStatus::Applied, ApplicationStatus::Screening, ApplicationStatus::Interview, ApplicationStatus::Rejected);
    applicationThrough($user, ApplicationStatus::Applied, ApplicationStatus::Screening, ApplicationStatus::Interview, ApplicationStatus::Offer);
    applicationThrough(User::factory()->create(), ApplicationStatus::Offer); // someone else's

    $this->actingAs($user)->get('/dashboard')->assertInertia(fn ($page) => $page
        ->where('funnel', [
            ['status' => 'applied', 'label' => 'Applied', 'count' => 4, 'rate' => 100],
            ['status' => 'screening', 'label' => 'Screening', 'count' => 2, 'rate' => 50],
            ['status' => 'interview', 'label' => 'Interview', 'count' => 2, 'rate' => 50],
            ['status' => 'offer', 'label' => 'Offer', 'count' => 1, 'rate' => 25],
        ]));
});

test('the funnel has no rates before anything is sent', function () {
    $user = User::factory()->create();
    applicationThrough($user, ApplicationStatus::Wishlist);

    $this->actingAs($user)->get('/dashboard')->assertInertia(fn ($page) => $page
        ->where('funnel.0.count', 0)
        ->where('funnel.0.rate', null));
});

test('best matches are the open vacancies with the highest scores', function () {
    $user = User::factory()->withCv()->create();
    $good = scored(applicationThrough($user, ApplicationStatus::Wishlist), 91);
    $fair = scored(applicationThrough($user, ApplicationStatus::Applied), 64);
    scored(applicationThrough($user, ApplicationStatus::Applied, ApplicationStatus::Rejected), 99);
    applicationThrough($user, ApplicationStatus::Wishlist); // not scored yet
    scored(applicationThrough(User::factory()->create(), ApplicationStatus::Wishlist), 95); // someone else's

    $this->actingAs($user)->get('/dashboard')->assertInertia(fn ($page) => $page
        ->where('hasCv', true)
        ->has('bestMatches', 2)
        ->where('bestMatches.0.id', $good->id)
        ->where('bestMatches.0.match.score', 91)
        ->where('bestMatches.1.id', $fair->id));
});
