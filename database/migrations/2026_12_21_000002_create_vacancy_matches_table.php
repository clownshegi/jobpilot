<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('vacancy_matches', function (Blueprint $table) {
            $table->id();
            $table->foreignId('vacancy_id')->unique()->constrained()->cascadeOnDelete();
            $table->string('status', 20)->default('pending');
            $table->unsignedSmallInteger('score')->nullable();
            $table->string('verdict', 20)->nullable();
            $table->jsonb('skills')->nullable();
            $table->jsonb('explanation')->nullable();
            $table->string('message')->nullable();
            $table->timestamps();

            $table->index(['status', 'score']);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('vacancy_matches');
    }
};
