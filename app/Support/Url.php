<?php

namespace App\Support;

use Illuminate\Support\Str;

class Url
{
    /**
     * Host without the "www." prefix, e.g. "jobs.example.com"; empty string if the URL has no host.
     */
    public static function host(string $url): string
    {
        $host = parse_url($url, PHP_URL_HOST);

        return is_string($host) ? Str::chopStart(Str::lower($host), 'www.') : '';
    }
}
