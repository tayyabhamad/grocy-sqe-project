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
 * Tests added after the baseline Infection run (docs/sqe/area1/mutation.md section 4).
 * Each test names the surviving mutant(s) it kills (line + Infection mutator); the analysis of every
 * surviving mutant, including the equivalent ones that are deliberately not "killed", is in mutation.md.
 * Group "added-after-baseline": lets the baseline suite be re-run for comparison (mutation.md).
 */
#[Group('added-after-baseline')]
final class MutationKillerTest extends StockTestCase
{
	#[Test]
	#[TestDox('UT-MK-01 (kills L116 Throw_): purchase of an unknown product with amount 0 reports the product error first')]
	public function purchaseValidationOrder(): void
	{
		// Without the throw at L116 the amount check (L120) would answer first.
		$this->expectExceptionMessage('Product does not exist or is inactive');
		$this->purchase(999999, 0);
	}

	#[Test]
	#[TestDox('UT-MK-02 (kills L369 Throw_): consume of an unknown product with amount 0 reports the product error first')]
	public function consumeValidationOrder(): void
	{
		$this->expectExceptionMessage('Product does not exist or is inactive');
		$this->consume(999999, 0);
	}

	#[Test]
	#[TestDox('UT-MK-03 (kills L198 Increment/DecrementInteger): label-per-unit purchase writes one booking of exactly 1 per unit; journal = stock')]
	public function labelPerUnitBookingsAreOneEach(): void
	{
		$p = $this->fx->product();
		$this->stock()->AddProduct($p, 3, '2030-01-01', StockService::TRANSACTION_TYPE_PURCHASE, date('Y-m-d'), null, null, null, $tid, 2);

		foreach ($this->bookings($p) as $booking)
		{
			$this->assertEquals(1, $booking->amount);
		}
		$this->assertSame(3.0, $this->journalBalance($p));
		$this->assertSame($this->stockAmount($p), $this->journalBalance($p));
	}

	#[Test]
	#[TestDox('UT-MK-04 (kills L365 FalseValue consumeExactAmount): a tare consume with the default arguments treats the amount as gross')]
	public function tareConsumeDefaultIsGross(): void
	{
		$p = $this->fx->tareProduct(200);
		$this->purchase($p, 1200); // net 1000

		$this->stock()->ConsumeProduct($p, 1100, false, StockService::TRANSACTION_TYPE_CONSUME); // all defaults

		$this->assertSame(900.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-MK-05 (kills L365 FalseValue allowSubproductSubstitution): by default a sub product is never consumed instead of the parent')]
	public function noSubstitutionByDefault(): void
	{
		$parent = $this->fx->product();
		$child = $this->fx->product(['parent_product_id' => $parent]);
		$this->purchase($parent, 5, '2031-01-01');
		$this->purchase($child, 5, '2030-01-01'); // due earlier

		$this->consume($parent, 2);

		$this->assertSame(3.0, $this->stockAmount($parent));
		$this->assertSame(5.0, $this->stockAmount($child));
	}

	#[Test]
	#[TestDox('UT-MK-06 (kills L473 LogicalAnd): a conversion factor of a sub product is not applied to the following parent entries')]
	public function conversionNotReusedForParentEntries(): void
	{
		$parent = $this->fx->product();
		$child = $this->fx->product([
			'parent_product_id' => $parent,
			'qu_id_purchase' => Fixtures::QU_PACK, 'qu_id_stock' => Fixtures::QU_PACK,
			'qu_id_consume' => Fixtures::QU_PACK, 'qu_id_price' => Fixtures::QU_PACK,
		]);
		$this->fx->insert('quantity_unit_conversions', [
			'from_qu_id' => Fixtures::QU_PIECE, 'to_qu_id' => Fixtures::QU_PACK, 'factor' => 2, 'product_id' => $child,
		]);
		$this->purchase($child, 4, '2030-01-01');  // 4 Pack = 2 Piece, used first
		$this->purchase($parent, 1, '2031-01-01'); // then taken whole
		$this->purchase($parent, 5, '2032-01-01'); // then split

		$this->stock()->ConsumeProduct($parent, 4, false, StockService::TRANSACTION_TYPE_CONSUME, 'default', null, null, $tid, true);

		// 2 Piece from the child + 1 + 1 from the parent entries => parent 6 - 2 = 4
		$this->assertSame(0.0, $this->stockAmount($child));
		$this->assertSame(4.0, $this->stockAmount($parent));
	}

	#[Test]
	#[TestDox('UT-MK-07 (kills L1556 DecrementInteger): undoing a whole-entry transfer leaves no (zero-amount) stock row at the target')]
	public function undoTransferLeavesNoEmptyRow(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE);
		$this->stock()->TransferProduct($p, 10, Fixtures::FRIDGE, $pantry);

		$this->stock()->UndoBooking((int)$this->fx->scalar("SELECT id FROM stock_log WHERE product_id = ? AND transaction_type = 'transfer_to'", [$p]));

		$this->assertSame(0, (int)$this->fx->scalar('SELECT COUNT(*) FROM stock WHERE product_id = ? AND location_id = ?', [$p, $pantry]));
		$this->assertCount(1, $this->stockRows($p));
	}

	#[Test]
	#[TestDox('UT-MK-11 (kills custom LocationFilterRemoval at L1577): undoing a transfer puts the amount back at the SOURCE location, not at another row of the same stock entry')]
	public function undoTransferRestoresSourceLocation(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$cellar = $this->fx->location('UT Cellar');
		$this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE);          // row 1: Fridge 10
		$this->stock()->TransferProduct($p, 3, Fixtures::FRIDGE, $pantry); // row 2: Pantry 3 (same stock_id), Fridge 7
		$this->stock()->TransferProduct($p, 2, $pantry, $cellar);          // row 3: Cellar 2 (same stock_id), Pantry 1

		$this->stock()->UndoBooking((int)$this->fx->scalar("SELECT MAX(id) FROM stock_log WHERE product_id = ? AND transaction_type = 'transfer_from'", [$p]));

		$this->assertSame(7.0, $this->stockAmount($p, Fixtures::FRIDGE), 'the first row of the stock entry (Fridge) must not receive the amount');
		$this->assertSame(3.0, $this->stockAmount($p, $pantry));
		$this->assertSame(0.0, $this->stockAmount($p, $cellar));
	}

	#[Test]
	#[TestDox('UT-MK-08 (kills L1609 IncrementInteger): undo of one "opened" booking re-closes only one of two identical stock rows')]
	public function undoOpenTouchesOneRowOnly(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$this->purchase($p, 4, '2030-01-01', Fixtures::FRIDGE);
		$this->stock()->TransferProduct($p, 2, Fixtures::FRIDGE, $pantry); // two rows: same stock_id, amount 2, purchased date
		$this->stock()->OpenProduct($p, 2, Fixtures::FRIDGE);
		$this->stock()->OpenProduct($p, 2, $pantry);
		$this->assertSame(2, (int)$this->fx->scalar('SELECT COUNT(*) FROM stock WHERE product_id = ? AND open = 1', [$p]));

		$firstOpen = (int)$this->fx->scalar("SELECT MIN(id) FROM stock_log WHERE product_id = ? AND transaction_type = 'product-opened'", [$p]);
		$this->stock()->UndoBooking($firstOpen);

		$this->assertSame(1, (int)$this->fx->scalar('SELECT COUNT(*) FROM stock WHERE product_id = ? AND open = 1', [$p]), 'the second opened entry must stay opened');
	}

	#[Test]
	#[TestDox('UT-MK-09 (kills L1617 MethodCallRemoval/ArrayItemRemoval, L1618 DecrementInteger): an undone "opened" booking is in state UNDONE')]
	public function undoOpenMarksBookingUndone(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 2, '2030-01-01');
		$this->stock()->OpenProduct($p, 2);
		$open = (int)$this->fx->scalar("SELECT id FROM stock_log WHERE product_id = ? AND transaction_type = 'product-opened'", [$p]);

		$this->stock()->UndoBooking($open);

		$row = $this->fx->query('SELECT undone, undone_timestamp FROM stock_log WHERE id = ?', [$open])[0];
		$this->assertEquals(1, $row->undone);
		$this->assertNotEmpty($row->undone_timestamp);
	}

	#[Test]
	#[TestDox('UT-MK-10 (kills L1659 MethodCallRemoval/ArrayItemRemoval, L1660 DecrementInteger): both bookings of an undone stock edit are UNDONE')]
	public function undoStockEditMarksBothBookingsUndone(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5, '2030-01-01');
		$row = $this->stockRows($p)[0];
		$this->stock()->EditStockEntry((int)$row->id, 8, '2030-01-01', Fixtures::FRIDGE, null, null, false, $row->purchased_date);

		$this->stock()->UndoBooking((int)$this->fx->scalar("SELECT id FROM stock_log WHERE product_id = ? AND transaction_type = 'stock-edit-new'", [$p]));

		$edits = $this->fx->query("SELECT transaction_type, undone, undone_timestamp FROM stock_log WHERE product_id = ? AND transaction_type LIKE 'stock-edit%'", [$p]);
		$this->assertCount(2, $edits);
		foreach ($edits as $edit)
		{
			$this->assertEquals(1, $edit->undone, $edit->transaction_type . ' must be UNDONE');
			$this->assertNotEmpty($edit->undone_timestamp);
		}
		$this->assertSame(5.0, $this->stockAmount($p));
	}
}
