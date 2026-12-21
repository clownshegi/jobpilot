<?php

use App\Enums\AiStatus;
use App\Enums\MatchVerdict;
use App\Events\VacancyMatchUpdated;
use App\Exceptions\AiServiceException;
use App\Jobs\ForgetVacancyEmbedding;
use App\Jobs\MatchVacancy;
use App\Models\User;
use App\Models\Vacancy;
use App\Services\Ai\AiClient;
use Illuminate\Http\Client\Request;
use Illuminate\Support\Facades\Event;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Queue;

beforeEach(function () {
    config(['services.ai.url' => 'http://ai.test', 'services.ai.token' => 'secret-token']);
    Http::preventStrayRequests();
});

function matchResponse(array $overrides = []): array
{
    return [
        'score' => 82,
        'verdict' => 'strong',
        'similarity' => 0.78,
        'semantic' => 0.89,
        'skill_coverage' => 0.75,
        'skills' => [
            'matched_required' => ['Laravel', 'PostgreSQL'],
            'missing_required' => ['Kubernetes'],
            'matched_optional' => [],
            'missing_optional' => ['Go'],
        ],
        'explanation' => ['Your CV reads very close to this vacancy overall.', 'You cover 2 of 3 required skills.'],
        'model' => 'nomic-embed-text',
        ...$overrides,
    ];
}

test('a new vacancy is queued for scoring when the user has a CV', function () {
    Queue::fake();
    $vacancy = Vacancy::factory()->for(User::factory()->withCv())->create();

    Queue::assertPushedOn('ai', MatchVacancy::class, fn (MatchVacancy $job) => $job->vacancy->is($vacancy));
    expect($vacancy->match)->status->toBe(AiStatus::Pending);
});

test('without a CV nothing is scored', function () {
    Queue::fake();
    $vacancy = Vacancy::factory()->create();

    Queue::assertNotPushed(MatchVacancy::class);
    expect($vacancy->match)->toBeNull();
});

test('editing the text of a vacancy re-scores it, other fields do not', function () {
    Queue::fake();
    $vacancy = Vacancy::factory()->for(User::factory()->withCv())->create();
    Queue::fake(); // forget the job queued on create

    $vacancy->update(['salary_min' => 5000]);
    Queue::assertNotPushed(MatchVacancy::class);

    $vacancy->update(['description' => 'Laravel, PostgreSQL and Kubernetes.']);
    Queue::assertPushed(MatchVacancy::class, 1);
});

test('scoring stores the result and tells the open pages', function () {
    Event::fake([VacancyMatchUpdated::class]);
    Http::fake(['ai.test/v1/match' => Http::response(matchResponse())]);

    $vacancy = Vacancy::factory()->for(User::factory()->withCv())->create(['title' => 'Laravel Developer']);

    $match = $vacancy->match()->sole();
    expect($match)
        ->status->toBe(AiStatus::Done)
        ->score->toBe(82)
        ->verdict->toBe(MatchVerdict::Strong)
        ->and($match->skills['missing_required'])->toBe(['Kubernetes']);

    Http::assertSent(fn (Request $request) => $request->hasHeader('Authorization', 'Bearer secret-token')
        && $request['vacancy_id'] === $vacancy->id
        && $request['vacancy']['title'] === 'Laravel Developer'
        && $request['vacancy']['company'] === $vacancy->company->name
        && str_contains($request['cv'], 'Laravel developer'));
    Event::assertDispatched(VacancyMatchUpdated::class, fn ($event) => $event->match->status === AiStatus::Done);
});

test('when the AI service keeps failing the match is marked as failed', function () {
    Queue::fake();
    $vacancy = Vacancy::factory()->for(User::factory()->withCv())->create();

    (new MatchVacancy($vacancy))->failed(new AiServiceException('down'));

    expect($vacancy->match()->sole())
        ->status->toBe(AiStatus::Failed)
        ->message->toContain('AI service is unavailable');
});

test('the client turns service errors into AiServiceException', function (Closure $response, string $message) {
    Http::fake(['ai.test/*' => $response]);
    Queue::fake();
    $vacancy = Vacancy::factory()->create();

    expect(fn () => app(AiClient::class)->match(str_repeat('Laravel developer. ', 5), $vacancy))
        ->toThrow(AiServiceException::class, $message);
})->with([
    'model down' => [fn () => Http::response(['detail' => 'The model provider is unavailable.'], 503), 'The model provider is unavailable.'],
    'unreachable' => [fn () => Http::failedConnection(), 'unreachable'],
]);

test('deleting a vacancy removes its embedding from the AI service', function () {
    Queue::fake();
    $vacancy = Vacancy::factory()->for(User::factory()->withCv())->create();

    $vacancy->delete();

    Queue::assertPushedOn('ai', ForgetVacancyEmbedding::class, fn (ForgetVacancyEmbedding $job) => $job->vacancyId === $vacancy->id);
});

test('a vacancy that was never scored is deleted without calling the AI service', function () {
    Queue::fake();
    $vacancy = Vacancy::factory()->create();

    $vacancy->delete();

    Queue::assertNotPushed(ForgetVacancyEmbedding::class);
});

test('the vacancy page shows the match', function () {
    Queue::fake();
    $user = User::factory()->withCv()->create();
    $vacancy = Vacancy::factory()->for($user)->create();
    $vacancy->application()->create(['status' => 'wishlist', 'position' => 0]);
    $vacancy->match()->update(['status' => AiStatus::Done, 'score' => 64, 'verdict' => MatchVerdict::Partial]);

    $this->actingAs($user)
        ->get(route('vacancies.show', $vacancy))
        ->assertInertia(fn ($page) => $page
            ->where('hasCv', true)
            ->where('vacancy.match.score', 64)
            ->where('vacancy.match.verdict_label', 'Partial match')
            ->where('coverLetter', null));
});

test('vacancies can be sorted by match, unscored ones last', function () {
    Queue::fake();
    $user = User::factory()->withCv()->create();
    $scores = ['Weak fit' => 20, 'Not scored' => null, 'Strong fit' => 90];
    foreach ($scores as $title => $score) {
        $vacancy = Vacancy::factory()->for($user)->create(['title' => $title]);
        $score === null
            ? $vacancy->match()->delete()
            : $vacancy->match()->update(['status' => AiStatus::Done, 'score' => $score]);
    }

    $this->actingAs($user)
        ->get(route('vacancies.index', ['sort' => 'match']))
        ->assertInertia(fn ($page) => $page
            ->where('vacancies.data.0.title', 'Strong fit')
            ->where('vacancies.data.1.title', 'Weak fit')
            ->where('vacancies.data.2.title', 'Not scored')
            ->where('filters.sort', 'match'));

    $this->actingAs($user)->get(route('vacancies.index', ['sort' => 'salary']))->assertSessionHasErrors('sort');
});
