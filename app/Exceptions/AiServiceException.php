<?php

namespace App\Exceptions;

use RuntimeException;

/**
 * The AI service is unreachable or failed. Usually temporary, so jobs retry it.
 */
class AiServiceException extends RuntimeException {}
