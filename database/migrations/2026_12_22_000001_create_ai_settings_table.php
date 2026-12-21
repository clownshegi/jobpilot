<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        // Kept apart from users: the users row is shared with every page, an API key never should be.
        Schema::create('ai_settings', function (Blueprint $table) {
            $table->id();
            $table->foreignId('user_id')->unique()->constrained()->cascadeOnDelete();
            $table->string('letter_provider', 20)->default('server');
            $table->string('letter_model')->nullable();
            $table->string('letter_base_url', 500)->nullable();
            $table->text('letter_api_key')->nullable(); // encrypted with APP_KEY
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('ai_settings');
    }
};
