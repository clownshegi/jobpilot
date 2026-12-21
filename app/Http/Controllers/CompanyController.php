<?php

namespace App\Http\Controllers;

use App\Events\BoardChanged;
use App\Http\Requests\CompanyRequest;
use App\Http\Resources\CompanyResource;
use App\Models\Company;
use App\Models\User;
use Illuminate\Container\Attributes\CurrentUser;
use Illuminate\Http\RedirectResponse;
use Illuminate\Support\Facades\Gate;
use Inertia\Inertia;
use Inertia\Response;

class CompanyController extends Controller
{
    public function index(#[CurrentUser] User $user): Response
    {
        $companies = $user->companies()
            ->withCount('vacancies')
            ->orderBy('name')
            ->get();

        return Inertia::render('companies/Index', [
            'companies' => CompanyResource::collection($companies),
        ]);
    }

    public function store(CompanyRequest $request, #[CurrentUser] User $user): RedirectResponse
    {
        $user->companies()->create($request->validated());

        return back();
    }

    public function update(CompanyRequest $request, Company $company): RedirectResponse
    {
        Gate::authorize('update', $company);

        $company->update($request->validated());
        BoardChanged::dispatch($company->user_id);

        return back();
    }

    public function destroy(Company $company): RedirectResponse
    {
        Gate::authorize('delete', $company);

        $company->delete();
        BoardChanged::dispatch($company->user_id);

        return to_route('companies.index');
    }
}
