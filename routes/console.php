<?php

use App\Actions\PruneDemoAccounts;
use Illuminate\Foundation\Inspiring;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\Schedule;

Artisan::command('inspire', function () {
    $this->comment(Inspiring::quote());
})->purpose('Display an inspiring quote');

Artisan::command('demo:prune', function (PruneDemoAccounts $pruneDemoAccounts) {
    $this->info("Deleted {$pruneDemoAccounts->handle()} expired demo account(s).");
})->purpose('Delete public-demo accounts past their expiry time');

Schedule::command('demo:prune')->hourly();
