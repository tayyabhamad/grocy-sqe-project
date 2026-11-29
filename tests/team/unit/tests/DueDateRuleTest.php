<?php

declare(strict_types=1);

namespace Grocy\Tests\Unit\Tests;

use Grocy\Tests\Unit\Support\Fixtures;
use Grocy\Tests\Unit\Support\StockTestCase;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\Attributes\Test;
use PHPUnit\Framework\Attributes\TestDox;

/**
 * BR-02 / FR-02 - default due date when a purchase has no due date (AddProduct L145-180).
 *
 * Decision (L157):  A = GROCY_FEATURE_FLAG_STOCK_PRODUCT_FREEZING
 *                   B = $locationId !== null
 *                   C = location.is_freezer == 1
 *                   D = product.default_best_before_days_after_freezing >= -1
 * then L159 E = freezing days == -1, L168 F = best_before_days == -1, L172 G = best_before_days > 0.
 * Row A = false is in FreezingFeatureFlagOffTest (needs a separate PHP process).
 * Each data set key is the test ID; see docs/sqe/area1/mcdc.md for the decision table / MCC rows.
 */
final class DueDateRuleTest extends StockTestCase
{
	/**
	 * @return array<string, array{0: ?string, 1: string, 2: int, 3: int, 4: string}>
	 *   [due date given, location key (none|fridge|freezer), freezing days, best-before days, expected due date expression]
	 */
	public static function decisionTable(): array
	{
		return [
			// R1: due date supplied -> used as given, whole rule skipped
			'UT-BR02-01 R1 date given at freezer' => ['2030-05-05', 'freezer', 30, 7, '2030-05-05'],
			// R2: A B C D true, E true -> never overdue
			'UT-BR02-02 R2 freezer, freezing days -1 (BVA at -1)' => [null, 'freezer', -1, 7, '2999-12-31'],
			// R3: A B C D true, E false -> today + freezing days
			'UT-BR02-03 R3 freezer, freezing days 30' => [null, 'freezer', 30, 7, '+30'],
			// R4: A B C true, D false -> fall through to best-before days
			'UT-BR02-04 R4 freezer, freezing days -2 (BVA just below -1)' => [null, 'freezer', -2, 7, '+7'],
			// R5: A B true, C false -> fall through
			'UT-BR02-05 R5 non-freezer location' => [null, 'fridge', 30, 7, '+7'],
			// R6: A true, B false -> fall through (no location given)
			'UT-BR02-06 R6 no location' => [null, 'none', 30, 7, '+7'],
			// R8: else-branch F true -> never overdue
			'UT-BR02-08 R8 best-before -1 (BVA at -1)' => [null, 'fridge', 0, -1, '2999-12-31'],
			// R9: G true -> today + days
			'UT-BR02-09 R9 best-before 1 (BVA just above 0)' => [null, 'fridge', 0, 1, '+1'],
			// R10: G false -> today
			'UT-BR02-10 R10 best-before 0 (BVA at 0)' => [null, 'fridge', 0, 0, '+0'],
			// BVA: freezing days just above -1 => today + 0
			'UT-BR02-11 freezer, freezing days 0 (BVA just above -1)' => [null, 'freezer', 0, 7, '+0'],
			// BVA: best-before days just below -1 => neither -1 nor > 0 => today
			'UT-BR02-12 best-before -2 (BVA just below -1)' => [null, 'fridge', 0, -2, '+0'],
			// R9 with freezer location but rule D false and best-before > 0 already covered; freezer + -1 best before:
			'UT-BR02-13 freezer, freezing -2, best-before -1' => [null, 'freezer', -2, -1, '2999-12-31'],
		];
	}

	#[Test]
	#[DataProvider('decisionTable')]
	#[TestDox('BR-02 decision table: $_dataName')]
	public function defaultDueDate(?string $given, string $location, int $freezingDays, int $bestBeforeDays, string $expected): void
	{
		$freezer = $this->fx->location('UT Freezer', true);
		$locationId = match ($location)
		{
			'none' => null,
			'fridge' => Fixtures::FRIDGE,
			'freezer' => $freezer,
		};
		$p = $this->fx->product([
			'default_best_before_days' => $bestBeforeDays,
			'default_best_before_days_after_freezing' => $freezingDays,
		]);

		$this->purchase($p, 1, $given, $locationId);

		$expectedDate = str_starts_with($expected, '+') ? self::todayPlus((int)substr($expected, 1)) : $expected;
		$this->assertSame($expectedDate, $this->stockRows($p)[0]->best_before_date);
		$this->assertSame($expectedDate, $this->bookings($p)[0]->best_before_date);
	}
}
