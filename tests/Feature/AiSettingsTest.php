<?php

use App\Actions\WriteCoverLetter;
use App\Enums\AiStatus;
use App\Enums\LetterLanguage;
use App\Enums\LetterProvider;
use App\Exceptions\AiServiceException;
use App\Jobs\GenerateCoverLetter;
use App\Jobs\MatchVacancy;
use App\Models\User;
use App\Models\Vacancy;
use App\Support\UrlGuard;
use Illuminate\Http\Client\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Queue;

const OPENAI_KEY = 'sk-test-1234567890abcd';

beforeEach(function () {
    config(['services.ai.url' => 'http://ai.test', 'services.ai.token' => 'secret-token']);
    Http::preventStrayRequests();
    Queue::fake([MatchVacancy::class, GenerateCoverLetter::class]);
    // No real DNS: "internal.test" plays a host inside our network.
    app()->instance(UrlGuard::class, new class extends UrlGuard
    {
        protected function resolve(string $host): array
        {
            return $host === 'internal.test' ? ['10.0.0.5'] : ['93.184.215.14'];
        }
    });
});

function ownOpenAiKey(User $user): void
{
    test()->actingAs($user->fresh())->put(route('ai-settings.update'), [
        'provider' => 'openai',
        'base_url' => 'https://openrouter.ai/api/v1',
        'model' => 'openai/gpt-4o-mini',
        'api_key' => OPENAI_KEY,
    ])->assertSessionHasNoErrors();
}

test('by default letters use JobPilot\'s model', function () {
    $this->actingAs(User::factory()->create())
        ->get(route('ai-settings.edit'))
        ->assertInertia(fn ($page) => $page
            ->component('settings/Ai')
            ->where('settings.provider', 'server')
            ->where('settings.key_hint', null)
            ->has('providers', 3));
});

test('an API key is stored encrypted and never sent back to the browser', function () {
    $user = User::factory()->create();
    ownOpenAiKey($user);

    $settings = $user->aiSettings()->sole();
    expect($settings)
        ->letter_provider->toBe(LetterProvider::OpenAi)
        ->letter_api_key->toBe(OPENAI_KEY)
        ->and(DB::table('ai_settings')->value('letter_api_key'))->not->toContain(OPENAI_KEY);

    $response = $this->actingAs($user->fresh())->get(route('ai-settings.edit'));
    $response->assertInertia(fn ($page) => $page->where('settings.key_hint', '…abcd')->where('settings.model', 'openai/gpt-4o-mini'));
    expect($response->getContent())->not->toContain(OPENAI_KEY);
});

test('an empty key field keeps the saved key, a new provider needs a new key', function () {
    $user = User::factory()->create();
    ownOpenAiKey($user);

    $this->actingAs($user->fresh())->put(route('ai-settings.update'), [
        'provider' => 'openai', 'base_url' => 'https://openrouter.ai/api/v1', 'model' => 'openai/gpt-4.1', 'api_key' => '',
    ])->assertSessionHasNoErrors();
    expect($user->aiSettings()->sole())->letter_model->toBe('openai/gpt-4.1')->letter_api_key->toBe(OPENAI_KEY);

    $this->actingAs($user->fresh())->put(route('ai-settings.update'), [
        'provider' => 'anthropic', 'model' => 'claude-sonnet-5-5', 'api_key' => '',
    ])->assertSessionHasErrors('api_key');
});

test('the API address must be a public https URL', function (string $url) {
    $this->actingAs(User::factory()->create())->put(route('ai-settings.update'), [
        'provider' => 'openai', 'base_url' => $url, 'model' => 'gpt-4o-mini', 'api_key' => OPENAI_KEY,
    ])->assertSessionHasErrors('base_url');
})->with([
    'plain http' => 'http://api.example.com/v1',
    'internal host' => 'https://internal.test/v1',
    'private IP' => 'https://192.168.1.10/v1',
    'not a URL' => 'openrouter',
]);

test('going back to JobPilot\'s model deletes the stored key', function () {
    $user = User::factory()->create();
    ownOpenAiKey($user);

    $this->actingAs($user)->put(route('ai-settings.update'), ['provider' => 'server'])->assertSessionHasNoErrors();

    expect($user->aiSettings()->exists())->toBeFalse();
});

test('letters are written with the user\'s own key', function () {
    Http::fake(['ai.test/v1/cover-letter' => Http::response(['text' => 'Dear team', 'model' => 'openai/gpt-4o-mini'])]);
    $vacancy = Vacancy::factory()->for(User::factory()->withCv())->create();
    ownOpenAiKey($vacancy->user);
    $letter = $vacancy->coverLetters()->create(['language' => LetterLanguage::English]);

    (new GenerateCoverLetter($letter))->handle(app(WriteCoverLetter::class));

    expect($letter->refresh())->status->toBe(AiStatus::Done)->model->toBe('openai/gpt-4o-mini');
    Http::assertSent(fn (Request $request) => $request['generator'] === [
        'provider' => 'openai',
        'model' => 'openai/gpt-4o-mini',
        'api_key' => OPENAI_KEY,
        'base_url' => 'https://openrouter.ai/api/v1',
    ]);
});

test('without an own key the service\'s model writes the letter', function () {
    Http::fake(['ai.test/v1/cover-letter' => Http::response(['text' => 'Dear team', 'model' => 'qwen2.5:14b'])]);
    $vacancy = Vacancy::factory()->for(User::factory()->withCv())->create();
    $letter = $vacancy->coverLetters()->create(['language' => LetterLanguage::English]);

    (new GenerateCoverLetter($letter))->handle(app(WriteCoverLetter::class));

    Http::assertSent(fn (Request $request) => $request['generator'] === null);
});

test('a provider error tells the user what went wrong', function () {
    $letter = Vacancy::factory()->for(User::factory()->withCv())->create()
        ->coverLetters()->create(['language' => LetterLanguage::English]);

    (new GenerateCoverLetter($letter))->failed(new AiServiceException('The AI service failed: OpenAI-compatible API error 401: invalid key'));

    expect($letter->refresh()->message)->toBe("Couldn't write the letter. The AI service failed: OpenAI-compatible API error 401: invalid key");
});

test('the vacancy page names the model of the user\'s own key', function () {
    $vacancy = Vacancy::factory()->for(User::factory()->withCv())->create();
    $vacancy->application()->create(['status' => 'wishlist', 'position' => 0]);
    ownOpenAiKey($vacancy->user);

    $this->actingAs($vacancy->user->fresh())
        ->get(route('vacancies.show', $vacancy))
        ->assertInertia(fn ($page) => $page->where('letterModel', 'openai/gpt-4o-mini'));
});

test('guests cannot see or change AI settings', function () {
    $this->get(route('ai-settings.edit'))->assertRedirect(route('login'));
    $this->put(route('ai-settings.update'), ['provider' => 'server'])->assertRedirect(route('login'));
});
