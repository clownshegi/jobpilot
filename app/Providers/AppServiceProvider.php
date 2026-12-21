<?php

namespace App\Providers;

use App\Services\Ai\AiClient;
use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        $this->app->bind(AiClient::class, fn () => new AiClient(
            url: (string) config('services.ai.url'),
            token: config('services.ai.token'),
            timeout: (int) config('services.ai.timeout'),
        ));
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        // Catch N+1 queries and typos in attribute names early; never in production.
        Model::shouldBeStrict(! $this->app->isProduction());

        // Inertia props are plain objects; only paginated collections keep the data/links/meta envelope.
        JsonResource::withoutWrapping();

        // Each demo account queues ten AI scoring jobs, so one visitor can't start an unlimited number.
        RateLimiter::for('demo', fn (Request $request) => Limit::perHour(5)->by((string) $request->ip()));
    }
}
