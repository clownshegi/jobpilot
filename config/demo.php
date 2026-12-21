<?php

return [

    /*
    | Public demo mode: "Try the demo" gives every visitor a temporary account filled with
    | sample data, and sign-up is closed (the demo server sends no email).
    */

    'enabled' => (bool) env('DEMO_MODE', false),

    // Demo accounts, with everything in them, are deleted this long after they were created.
    'ttl_hours' => (int) env('DEMO_TTL_HOURS', 24),

    // Cover letters cost model time or API money, so a demo account gets a few.
    'letters_per_account' => (int) env('DEMO_LETTERS_PER_ACCOUNT', 5),

];
