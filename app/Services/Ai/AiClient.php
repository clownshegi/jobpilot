<?php

namespace App\Services\Ai;

use App\Enums\LetterProvider;
use App\Exceptions\AiServiceException;
use App\Models\AiSettings;
use App\Models\Vacancy;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Client\PendingRequest;
use Illuminate\Http\Client\RequestException;
use Illuminate\Http\Client\Response;
use Illuminate\Support\Facades\Http;

/**
 * HTTP client for the Python AI service (ai-service/). Called from queued jobs only, never from a web request.
 */
class AiClient
{
    public function __construct(
        private string $url,
        private ?string $token,
        private int $timeout,
    ) {}

    public function match(string $cv, Vacancy $vacancy): MatchResult
    {
        $data = $this->post('/v1/match', [
            'cv' => $cv,
            'vacancy' => $this->vacancyPayload($vacancy),
            'vacancy_id' => $vacancy->id,
        ]);

        return MatchResult::fromResponse($data);
    }

    /**
     * @return array{text: string, model: string}
     */
    public function coverLetter(string $cv, Vacancy $vacancy, string $language, ?AiSettings $settings = null): array
    {
        $data = $this->post('/v1/cover-letter', [
            'cv' => $cv,
            'vacancy' => $this->vacancyPayload($vacancy),
            'language' => $language,
            // The user's own model and key; without it the service uses its configured model.
            'generator' => $settings?->usesOwnKey() ? array_filter([
                'provider' => $settings->letter_provider->value,
                'model' => $settings->letter_model,
                'api_key' => $settings->letter_api_key,
                'base_url' => $settings->letter_provider === LetterProvider::OpenAi ? $settings->letter_base_url : null,
            ]) : null,
        ]);

        return ['text' => (string) $data['text'], 'model' => (string) $data['model']];
    }

    public function forgetVacancy(int $vacancyId): void
    {
        $this->send(fn (PendingRequest $request) => $request->delete("/v1/vacancies/{$vacancyId}/embedding"));
    }

    /**
     * @return array{title: string, company: string, description: string}
     */
    private function vacancyPayload(Vacancy $vacancy): array
    {
        return [
            'title' => $vacancy->title,
            'company' => $vacancy->company->name,
            'description' => (string) $vacancy->description,
        ];
    }

    /**
     * @param  array<string, mixed>  $payload
     * @return array<string, mixed>
     */
    private function post(string $path, array $payload): array
    {
        $response = $this->send(fn (PendingRequest $request) => $request->post($path, $payload));

        /** @var array<string, mixed> */
        return $response->json();
    }

    /**
     * @param  callable(PendingRequest): Response  $call
     */
    private function send(callable $call): Response
    {
        $request = Http::baseUrl($this->url)
            ->acceptJson()
            ->timeout($this->timeout)
            ->when($this->token, fn (PendingRequest $request, string $token) => $request->withToken($token));

        try {
            return $call($request)->throw();
        } catch (ConnectionException $exception) {
            throw new AiServiceException('The AI service is unreachable.', previous: $exception);
        } catch (RequestException $exception) {
            $detail = $exception->response->json('detail');
            $message = is_string($detail) ? $detail : "HTTP {$exception->response->status()}";

            throw new AiServiceException("The AI service failed: {$message}", previous: $exception);
        }
    }
}
