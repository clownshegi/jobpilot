<?php

namespace App\Http\Controllers;

use App\Actions\StartDemo;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;

class DemoController extends Controller
{
    public function store(Request $request, StartDemo $startDemo): RedirectResponse
    {
        abort_unless(config('demo.enabled'), 404);

        Auth::login($startDemo->handle());
        $request->session()->regenerate();

        return to_route('dashboard');
    }
}
