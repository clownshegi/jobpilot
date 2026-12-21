<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * The public demo sends no email, so it offers one-click demo accounts instead of sign-up.
 */
class EnsureRegistrationIsOpen
{
    public function handle(Request $request, Closure $next): Response
    {
        abort_if(config('demo.enabled'), 404);

        return $next($request);
    }
}
