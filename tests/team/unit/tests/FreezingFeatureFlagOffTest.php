<?php

declare(strict_types=1);

namespace Grocy\Tests\Unit\Tests;

use Grocy\Tests\Unit\Support\StockTestCase;
use PHPUnit\Framework\Attributes\RunTestsInSeparateProcesses;
use PHPUnit\Framework\Attributes\Test;
use PHPUnit\Framework\Attributes\TestDox;

/**
 * BR-02 MCC/MC-DC row A = false (GROCY_FEATURE_FLAG_STOCK_PRODUCT_FREEZING disabled).
 *
 * The flag is a PHP constant, defined once per process by config-dist.php, so it cannot be
 * switched inside the normal test process. This class runs in a separate PHP process and
 * defines the constant as false BEFORE Grocy is booted (GrocyTestEnvironment::boot()).
 * PHPUnit merges the child process' coverage into the report.
 */
#[RunTestsInSeparateProcesses]
final class FreezingFeatureFlagOffTest extends StockTestCase
{
	protected static function settingOverrides(): array
	{
		return ['FEATURE_FLAG_STOCK_PRODUCT_FREEZING' => false];
	}

	#[Test]
	#[TestDox('UT-BR02-07 R7: freezing feature disabled - purchase into a freezer uses best-before days (today + 7), not freezing days')]
	public function freezerRuleIgnoredWhenFeatureDisabled(): void
	{
		$this->assertFalse(GROCY_FEATURE_FLAG_STOCK_PRODUCT_FREEZING, 'precondition: flag is off in this process');
		$freezer = $this->fx->location('UT Freezer', true);
		$p = $this->fx->product([
			'default_best_before_days' => 7,
			'default_best_before_days_after_freezing' => 30,
		]);

		$this->purchase($p, 1, null, $freezer);

		$this->assertSame(self::todayPlus(7), $this->stockRows($p)[0]->best_before_date);
	}
}
