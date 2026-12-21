<?php

namespace App\Http\Controllers\Settings;

use App\Actions\UpdateCv;
use App\Http\Controllers\Controller;
use App\Http\Requests\Settings\UpdateCvRequest;
use App\Models\User;
use Illuminate\Container\Attributes\CurrentUser;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Inertia\Inertia;
use Inertia\Response;

class CvController extends Controller
{
    public function edit(Request $request, #[CurrentUser] User $user): Response
    {
        return Inertia::render('settings/Cv', [
            'cv' => $user->cv ?? '',
            'status' => $request->session()->get('status'),
        ]);
    }

    public function update(UpdateCvRequest $request, #[CurrentUser] User $user, UpdateCv $updateCv): RedirectResponse
    {
        $rescored = $updateCv->handle($user, $request->validated('cv'));

        return back()->with('status', match (true) {
            $user->cv === null => 'CV removed.',
            $rescored > 0 => "CV saved. Re-scoring {$rescored} ".str('vacancy')->plural($rescored).'…',
            default => 'CV saved.',
        });
    }
}
