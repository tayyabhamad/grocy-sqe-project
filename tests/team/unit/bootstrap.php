<?php

declare(strict_types=1);

// PHPUnit bootstrap for the Area 1 white-box unit suite.
// Only loads Composer; Grocy itself is booted lazily by
// Grocy\Tests\Unit\Support\GrocyTestEnvironment::boot() in each test's setUp, so that
// a test running in a separate process can override a feature-flag constant first.

require_once dirname(__DIR__, 3) . '/packages/autoload.php';
