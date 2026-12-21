<?php

namespace App\Actions;

use App\Enums\ApplicationStatus;
use App\Models\ApplicationStatusChange;
use App\Models\JobApplication;
use App\Models\User;

/**
 * How many applications got to each stage, and what share of sent applications that is.
 *
 * "Got to" uses the status history, so an application rejected after an interview still counts
 * as an interview. One that was rejected with no history behind it counts as sent: a company
 * can only turn down an application it received.
 */
class BuildApplicationFunnel
{
    private const STAGES = [
        ApplicationStatus::Applied,
        ApplicationStatus::Screening,
        ApplicationStatus::Interview,
        ApplicationStatus::Offer,
    ];

    /**
     * @return list<array{status: string, label: string, count: int, rate: int|null}>
     */
    public function handle(User $user): array
    {
        $furthest = $user->jobApplications()
            ->with('statusChanges')
            ->get()
            ->map(fn (JobApplication $application) => $this->furthestStage($application));

        $sent = $furthest->filter(fn (int $stage) => $stage >= 1)->count();

        return array_map(function (ApplicationStatus $status) use ($furthest, $sent) {
            $count = $furthest->filter(fn (int $stage) => $stage >= $status->stage())->count();

            return [
                'status' => $status->value,
                'label' => $status->label(),
                'count' => $count,
                // Percent of sent applications; null until something is sent, to avoid a 0 % that means nothing.
                'rate' => $sent > 0 ? (int) round($count / $sent * 100) : null,
            ];
        }, self::STAGES);
    }

    private function furthestStage(JobApplication $application): int
    {
        $stages = $application->statusChanges
            ->flatMap(fn (ApplicationStatusChange $change) => [$change->from_status?->stage(), $change->to_status->stage()])
            ->push($application->status->stage())
            ->filter(fn (?int $stage) => $stage !== null);

        return max($stages->max() ?? 0, $application->status === ApplicationStatus::Rejected ? 1 : 0);
    }
}
