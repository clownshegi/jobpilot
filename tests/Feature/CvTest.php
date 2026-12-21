<?php

use App\Enums\AiStatus;
use App\Jobs\MatchVacancy;
use App\Models\User;
use App\Models\Vacancy;
use Illuminate\Support\Facades\Queue;

const CV = "Backend developer, 4 years with PHP and Laravel.\nPostgreSQL, Redis, Docker, REST APIs, Pest.";

beforeEach(fn () => Queue::fake());

test('the CV page shows the saved CV', function () {
    $user = User::factory()->withCv(CV)->create();

    $this->actingAs($user)
        ->get(route('cv.edit'))
        ->assertInertia(fn ($page) => $page->component('settings/Cv')->where('cv', CV));
});

test('saving a CV re-scores every vacancy', function () {
    $user = User::factory()->create();
    Vacancy::factory()->for($user)->count(3)->create();
    Vacancy::factory()->create(); // someone else's

    $this->actingAs($user)
        ->from(route('cv.edit'))
        ->put(route('cv.update'), ['cv' => CV])
        ->assertRedirect(route('cv.edit'))
        ->assertSessionHas('status', 'CV saved. Re-scoring 3 vacancies…');

    expect($user->refresh()->cv)->toBe(CV);
    Queue::assertPushed(MatchVacancy::class, 3);
    expect($user->vacancies()->whereRelation('match', 'status', AiStatus::Pending)->count())->toBe(3);
});

test('saving the same CV again does not re-score', function () {
    $user = User::factory()->withCv(CV)->create();
    Vacancy::factory()->for($user)->create();
    Queue::fake();

    $this->actingAs($user)->put(route('cv.update'), ['cv' => CV."\n"])->assertSessionHas('status', 'CV saved.');

    Queue::assertNothingPushed();
});

test('removing the CV removes the scores', function () {
    $user = User::factory()->withCv(CV)->create();
    $vacancy = Vacancy::factory()->for($user)->create();
    expect($vacancy->match()->exists())->toBeTrue();

    $this->actingAs($user)->put(route('cv.update'), ['cv' => ''])->assertSessionHas('status', 'CV removed.');

    expect($user->refresh()->cv)->toBeNull()
        ->and($vacancy->match()->exists())->toBeFalse();
});

test('a CV must have some content', function () {
    $user = User::factory()->create();

    $this->actingAs($user)->put(route('cv.update'), ['cv' => 'PHP dev'])->assertSessionHasErrors('cv');
    $this->actingAs($user)->put(route('cv.update'), ['cv' => str_repeat('a', 20001)])->assertSessionHasErrors('cv');

    expect($user->refresh()->cv)->toBeNull();
});

test('the CV is not shared with every page', function () {
    $user = User::factory()->withCv(CV)->create();

    $this->actingAs($user)
        ->get(route('dashboard'))
        ->assertInertia(fn ($page) => $page->missing('auth.user.cv'));
});

test('guests cannot see or change a CV', function () {
    $this->get(route('cv.edit'))->assertRedirect(route('login'));
    $this->put(route('cv.update'), ['cv' => CV])->assertRedirect(route('login'));
});
