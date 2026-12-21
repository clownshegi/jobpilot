<?php

use App\Actions\WriteCoverLetter;
use App\Enums\AiStatus;
use App\Enums\LetterLanguage;
use App\Events\CoverLetterUpdated;
use App\Exceptions\AiServiceException;
use App\Jobs\GenerateCoverLetter;
use App\Jobs\MatchVacancy;
use App\Models\CoverLetter;
use App\Models\User;
use App\Models\Vacancy;
use Illuminate\Http\Client\Request;
use Illuminate\Support\Facades\Event;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Queue;

beforeEach(function () {
    config(['services.ai.url' => 'http://ai.test', 'services.ai.token' => 'secret-token']);
    Http::preventStrayRequests();
    Queue::fake([GenerateCoverLetter::class, MatchVacancy::class]);
});

function vacancyWithCv(): Vacancy
{
    return Vacancy::factory()->for(User::factory()->withCv())->create();
}

test('asking for a letter queues it', function () {
    $vacancy = vacancyWithCv();

    $this->actingAs($vacancy->user)
        ->from(route('vacancies.show', $vacancy))
        ->post(route('cover-letters.store', $vacancy), ['language' => 'Czech'])
        ->assertRedirect(route('vacancies.show', $vacancy));

    $letter = $vacancy->coverLetters()->sole();
    expect($letter)->status->toBe(AiStatus::Pending)->language->toBe(LetterLanguage::Czech);
    Queue::assertPushedOn('ai', GenerateCoverLetter::class, fn ($job) => $job->letter->is($letter));
});

test('the job stores the draft', function () {
    Event::fake([CoverLetterUpdated::class]);
    Http::fake(['ai.test/v1/cover-letter' => Http::response(['text' => "Dear hiring team,\n…", 'model' => 'qwen2.5:14b'])]);
    $vacancy = vacancyWithCv();
    $letter = $vacancy->coverLetters()->create(['language' => LetterLanguage::German]);

    (new GenerateCoverLetter($letter))->handle(app(WriteCoverLetter::class));

    expect($letter->refresh())
        ->status->toBe(AiStatus::Done)
        ->body->toStartWith('Dear hiring team')
        ->model->toBe('qwen2.5:14b');
    Http::assertSent(fn (Request $request) => $request['language'] === 'German' && $request['vacancy']['title'] === $vacancy->title);
    Event::assertDispatched(CoverLetterUpdated::class);
});

test('a failed letter says so', function () {
    $letter = vacancyWithCv()->coverLetters()->create(['language' => LetterLanguage::English]);

    (new GenerateCoverLetter($letter))->failed(new AiServiceException('down'));

    expect($letter->refresh())->status->toBe(AiStatus::Failed)->message->toContain('AI service is unavailable');
});

test('a letter needs a CV, a known language and no letter in progress', function () {
    $vacancy = Vacancy::factory()->create();
    $this->actingAs($vacancy->user)
        ->post(route('cover-letters.store', $vacancy), ['language' => 'English'])
        ->assertSessionHasErrors(['language' => 'Add your CV in Settings first: the letter is written from it.']);

    $vacancy = vacancyWithCv();
    $this->actingAs($vacancy->user)
        ->post(route('cover-letters.store', $vacancy), ['language' => 'Klingon'])
        ->assertSessionHasErrors('language');

    $vacancy->coverLetters()->create(['language' => LetterLanguage::English]);
    $this->actingAs($vacancy->user)
        ->post(route('cover-letters.store', $vacancy), ['language' => 'English'])
        ->assertSessionHasErrors(['language' => 'A letter for this vacancy is already being written.']);

    expect(CoverLetter::count())->toBe(1);
});

test('the latest letter is shown on the vacancy page', function () {
    $vacancy = vacancyWithCv();
    $vacancy->application()->create(['status' => 'wishlist', 'position' => 0]);
    $vacancy->coverLetters()->create(['language' => LetterLanguage::English, 'status' => AiStatus::Done, 'body' => 'First']);
    $vacancy->coverLetters()->create(['language' => LetterLanguage::English, 'status' => AiStatus::Done, 'body' => 'Second']);

    $this->actingAs($vacancy->user)
        ->get(route('vacancies.show', $vacancy))
        ->assertInertia(fn ($page) => $page->where('coverLetter.body', 'Second')->has('languages', 5));
});

test('nobody can ask for a letter for someone else\'s vacancy', function () {
    $vacancy = vacancyWithCv();

    $this->actingAs(User::factory()->withCv()->create())
        ->post(route('cover-letters.store', $vacancy), ['language' => 'English'])
        ->assertForbidden();

    expect(CoverLetter::count())->toBe(0);
});
