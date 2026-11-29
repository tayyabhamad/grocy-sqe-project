<?php

declare(strict_types=1);

namespace Grocy\Tests\Unit\Tests;

use Grocy\Services\StockService;
use Grocy\Tests\Unit\Support\Fixtures;
use Grocy\Tests\Unit\Support\StockTestCase;
use PHPUnit\Framework\Attributes\Group;
use PHPUnit\Framework\Attributes\Test;
use PHPUnit\Framework\Attributes\TestDox;

/**
 * Tests that assert the EXPECTED behaviour where Grocy 4.7.1 is wrong. They FAIL on purpose and
 * are excluded from the default run (phpunit.xml <groups><exclude>known-defect</exclude>) so that a
 * known, recorded defect does not block the pipeline. Run them with:
 *   packages/bin/phpunit -c tests/team/unit/phpunit.xml --no-coverage --group known-defect
 * Each test name carries its defect ID from docs/sqe/defects/found-area1.md.
 */
#[Group('known-defect')]
final class KnownDefectTest extends StockTestCase
{
	#[Test]
	#[TestDox('UT-KD-01 (D-A1-01, A-02, BR-04): undo of a purchase whose stock entry was partly consumed must be refused')]
	public function undoPurchaseAfterPartialConsumeMustBeRefused(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$purchase = $this->lastBookingId($p);
		$this->consume($p, 4); // consume booking on the same stock_id, correlation_id = NULL

		try
		{
			$this->stock()->UndoBooking($purchase);
		}
		catch (\Exception $e)
		{
			$this->assertSame('Booking has subsequent dependent bookings, undo not possible', $e->getMessage());
		}

		// Whatever happens, stock and journal must agree (shared-record invariant)
		$this->assertSame($this->journalBalance($p), $this->stockAmount($p), 'stock and journal disagree after undo');
		$this->assertEquals(0, $this->fx->scalar('SELECT undone FROM stock_log WHERE id = ?', [$purchase]), 'purchase must stay active');
	}

	#[Test]
	#[TestDox('UT-KD-02 (D-A1-02, FR-06/FR-08, BR-01): consume of more than the chosen stock entry holds must be rejected')]
	public function consumeMoreThanSpecificEntryMustBeRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 2, '2030-01-01');
		$this->purchase($p, 8, '2031-01-01');
		$specific = $this->stockRows($p)[0]->stock_id; // holds 2

		$this->assertRejectedWithoutChange(
			$p,
			'Amount to be consumed cannot be > current unopened stock amount (if supplied, at the desired location)',
			fn () => $this->stock()->ConsumeProduct($p, 5, false, StockService::TRANSACTION_TYPE_CONSUME, $specific)
		);
	}

	#[Test]
	#[TestDox('UT-KD-03 (D-A1-03, FR-03): purchase at a non-existent location must be rejected also when a due date is given')]
	public function purchaseAtUnknownLocationWithDueDateMustBeRejected(): void
	{
		$p = $this->fx->product();
		$this->assertRejectedWithoutChange($p, 'Location does not exist', fn () => $this->purchase($p, 1, '2030-01-01', 999999));
	}

	#[Test]
	#[TestDox('UT-KD-04 (D-A1-04, BR-03/FR-04): tare consume with a gross weight above tare + stock must be rejected')]
	public function tareConsumeAboveCurrentGrossMustBeRejected(): void
	{
		$p = $this->fx->tareProduct(200);
		$this->purchase($p, 1200); // net 1000, gross 1200

		$this->assertRejectedWithoutChange(
			$p,
			'The amount cannot be higher than the defined tare weight + current stock amount',
			fn () => $this->stock()->ConsumeProduct($p, 1300, false, StockService::TRANSACTION_TYPE_CONSUME)
		);
	}

	#[Test]
	#[TestDox('UT-KD-05 (D-A1-05, FR-05/BR-01): consume of a parent product with substitution must count the sub-product stock')]
	public function substitutionMustCountSubProductStock(): void
	{
		$parent = $this->fx->product(['no_own_stock' => 1]);
		$child = $this->fx->product(['parent_product_id' => $parent]);
		$this->purchase($child, 5, '2030-01-01', Fixtures::FRIDGE);

		$this->stock()->ConsumeProduct($parent, 2, false, StockService::TRANSACTION_TYPE_CONSUME, 'default', null, null, $tid, true);

		$this->assertSame(3.0, $this->stockAmount($child));
	}
}
