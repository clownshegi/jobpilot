<?php

namespace App\Models;

use Database\Factories\UserFactory;
use Illuminate\Contracts\Auth\MustVerifyEmail;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Database\Eloquent\Relations\HasManyThrough;
use Illuminate\Database\Eloquent\Relations\HasOne;
use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;

class User extends Authenticatable implements MustVerifyEmail
{
    /** @use HasFactory<UserFactory> */
    use HasFactory, Notifiable;

    /**
     * The attributes that are mass assignable.
     *
     * @var list<string>
     */
    protected $fillable = [
        'name',
        'email',
        'password',
        'cv',
    ];

    /**
     * The attributes that should be hidden for serialization.
     *
     * @var list<string>
     */
    protected $hidden = [
        'password',
        'remember_token',
        // The user is shared with every Inertia page; the CV is only sent where it is needed.
        'cv',
    ];

    /**
     * Get the attributes that should be cast.
     *
     * @return array<string, string>
     */
    protected function casts(): array
    {
        return [
            'email_verified_at' => 'datetime',
            'password' => 'hashed',
            'demo_expires_at' => 'datetime',
        ];
    }

    /**
     * A temporary public-demo account (see StartDemo).
     */
    public function isDemo(): bool
    {
        return $this->demo_expires_at !== null;
    }

    /**
     * @return HasMany<Company, $this>
     */
    public function companies(): HasMany
    {
        return $this->hasMany(Company::class);
    }

    /**
     * @return HasOne<AiSettings, $this>
     */
    public function aiSettings(): HasOne
    {
        return $this->hasOne(AiSettings::class);
    }

    /**
     * @return HasMany<Vacancy, $this>
     */
    public function vacancies(): HasMany
    {
        return $this->hasMany(Vacancy::class);
    }

    /**
     * @return HasMany<VacancyImport, $this>
     */
    public function vacancyImports(): HasMany
    {
        return $this->hasMany(VacancyImport::class);
    }

    /**
     * @return HasManyThrough<JobApplication, Vacancy, $this>
     */
    public function jobApplications(): HasManyThrough
    {
        return $this->hasManyThrough(JobApplication::class, Vacancy::class);
    }
}
