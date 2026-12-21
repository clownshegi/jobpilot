<?php

use App\Support\Url;

it('returns the host without the www prefix', function (string $url, string $host) {
    expect(Url::host($url))->toBe($host);
})->with([
    'plain host' => ['https://jobs.example.com/vacancy/1', 'jobs.example.com'],
    'www prefix' => ['https://www.example.com/careers', 'example.com'],
    'upper case' => ['https://WWW.Example.COM', 'example.com'],
    'www inside the name stays' => ['https://wwwexample.com', 'wwwexample.com'],
]);

it('returns an empty string when the url has no host', function () {
    expect(Url::host('not a url'))->toBe('');
});
