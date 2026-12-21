<?php

namespace App\Http\Controllers;

use App\Actions\BuildApplicationFunnel;
use App\Enums\AiStatus;
use App\Enums\ApplicationStatus;
use App\Http\Resources\VacancyResource;
use App\Models\User;
use App\Models\VacancyMatch;
use Illuminate\Container\Attributes\CurrentUser;
use Inertia\Inertia;
use Inertia\Response;

class DashboardController extends Controller
{
    public function __invoke(#[CurrentUser] User $user, BuildApplicationFunnel $funnel): Response
    {
        $counts = $user->jobApplications()
            ->toBase()
            ->selectRaw('job_applications.status, count(*) as total')
            ->groupBy('job_applications.status')
            ->pluck('total', 'status');

        return Inertia::render('Dashboard', [
            'stats' => array_map(fn (ApplicationStatus $status) => [
                'status' => $status->value,
                'label' => $status->label(),
                'count' => (int) ($counts[$status->value] ?? 0),
            ], ApplicationStatus::cases()),
            'funnel' => $funnel->handle($user),
            // Open vacancies that fit the CV best: the ones worth applying to next.
            'bestMatches' => VacancyResource::collection(
                $user->vacancies()
                    ->with(['company', 'application', 'match'])
                    ->whereRelation('match', 'status', AiStatus::Done)
                    ->whereDoesntHave('application', fn ($query) => $query->whereIn('status', [ApplicationStatus::Rejected, ApplicationStatus::Offer]))
                    ->orderByDesc(VacancyMatch::select('score')->whereColumn('vacancy_id', 'vacancies.id'))
                    ->limit(5)
                    ->get(),
            ),
            'hasCv' => filled($user->cv),
            'recentVacancies' => VacancyResource::collection(
                $user->vacancies()->with(['company', 'application'])->latest()->limit(5)->get(),
            ),
        ]);
    }
}
