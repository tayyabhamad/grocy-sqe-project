<?php

declare(strict_types=1);

namespace Grocy\Tests\Unit\Tests;

use Grocy\Tests\Unit\Support\Fixtures;
use Grocy\Tests\Unit\Support\StockTestCase;
use PHPUnit\Framework\Attributes\Test;
use PHPUnit\Framework\Attributes\TestDox;

/**
 * FR-09 / BR-04 for the remaining booking types UndoBooking handles (transfer, open, stock edit).
 * These bookings are created by other stock actions (out of the W1/W2 scope as *actions*), but they
 * are the *dependent bookings* that block an undo (BR-04) and every branch of UndoBooking is in scope,
 * so they are created here as fixtures through the real service methods.
 */
final class UndoOtherBookingTypesTest extends StockTestCase
{
	private function idOf(int $p, string $type): int
	{
		return (int)$this->fx->scalar('SELECT MAX(id) FROM stock_log WHERE product_id = ? AND transaction_type = ?', [$p, $type]);
	}

	#[Test]
	#[TestDox('UT-BR04-17: undo of a whole-entry transfer (via transfer_to, correlated) moves the entry back')]
	public function undoWholeTransferViaTransferTo(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE);
		$this->stock()->TransferProduct($p, 10, Fixtures::FRIDGE, $pantry);
		$this->assertSame(10.0, $this->stockAmount($p, $pantry));

		$this->stock()->UndoBooking($this->idOf($p, 'transfer_to'));

		$this->assertSame(10.0, $this->stockAmount($p, Fixtures::FRIDGE));
		$this->assertSame(0.0, $this->stockAmount($p, $pantry));
		$this->assertSame(0, (int)$this->fx->scalar("SELECT COUNT(*) FROM stock_log WHERE product_id = ? AND transaction_type LIKE 'transfer%' AND undone = 0", [$p]));
	}

	#[Test]
	#[TestDox('UT-BR04-18: undo of the 2nd partial transfer to the same location reduces the target entry (amount stays > 0)')]
	public function undoSecondPartialTransfer(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE);
		$this->stock()->TransferProduct($p, 3, Fixtures::FRIDGE, $pantry);
		$this->stock()->TransferProduct($p, 2, Fixtures::FRIDGE, $pantry);

		$this->stock()->UndoBooking($this->idOf($p, 'transfer_from'));

		$this->assertSame(3.0, $this->stockAmount($p, $pantry));
		$this->assertSame(7.0, $this->stockAmount($p, Fixtures::FRIDGE));
	}

	#[Test]
	#[TestDox('UT-BR04-19: undo of a transfer whose target entry was consumed meanwhile is rejected')]
	public function undoTransferAfterTargetConsumed(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE);
		$this->stock()->TransferProduct($p, 10, Fixtures::FRIDGE, $pantry);
		$this->consume($p, 10, $pantry);

		$this->expectExceptionMessage('Booking does not exist or was already undone');
		$this->stock()->UndoBooking($this->idOf($p, 'transfer_from'));
	}

	#[Test]
	#[TestDox('UT-BR04-20: undo of "product opened" clears the open flag')]
	public function undoOpen(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 2, '2030-01-01');
		$this->stock()->OpenProduct($p, 2);
		$this->assertEquals(1, $this->stockRows($p)[0]->open);

		$this->stock()->UndoBooking($this->idOf($p, 'product-opened'));

		$row = $this->stockRows($p)[0];
		$this->assertEquals(0, $row->open);
		$this->assertNull($row->opened_date);
		$this->assertSame('2030-01-01', $row->best_before_date);
	}

	#[Test]
	#[TestDox('UT-BR04-21: undo of a stock edit (unopened entry) restores the old amount, date and location')]
	public function undoStockEditOfUnopenedEntry(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$this->purchase($p, 5, '2030-01-01', Fixtures::FRIDGE, 1.0);
		$row = $this->stockRows($p)[0];
		$this->stock()->EditStockEntry((int)$row->id, 8, '2032-02-02', $pantry, null, 2.0, false, $row->purchased_date);
		$this->assertSame(8.0, $this->stockAmount($p));

		$this->stock()->UndoBooking($this->idOf($p, 'stock-edit-new'));

		$restored = $this->stockRows($p)[0];
		$this->assertEquals(5, $restored->amount);
		$this->assertSame('2030-01-01', $restored->best_before_date);
		$this->assertEquals(Fixtures::FRIDGE, $restored->location_id);
		$this->assertEquals(0, $restored->open);
	}

	#[Test]
	#[TestDox('UT-BR04-22: undo of a stock edit of an opened entry restores it as opened')]
	public function undoStockEditOfOpenedEntry(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5, '2030-01-01');
		$this->stock()->OpenProduct($p, 5);
		$row = $this->stockRows($p)[0];
		$this->stock()->EditStockEntry((int)$row->id, 4, '2030-01-01', Fixtures::FRIDGE, null, null, false, $row->purchased_date);

		$this->stock()->UndoBooking($this->idOf($p, 'stock-edit-old'));

		$restored = $this->stockRows($p)[0];
		$this->assertEquals(5, $restored->amount);
		$this->assertEquals(1, $restored->open);
	}

	#[Test]
	#[TestDox('UT-BR04-23: undo of a stock edit whose stock entry no longer exists is rejected')]
	public function undoStockEditOfDeletedEntry(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5, '2030-01-01');
		$row = $this->stockRows($p)[0];
		$this->stock()->EditStockEntry((int)$row->id, 4, '2030-01-01', Fixtures::FRIDGE, null, null, false, $row->purchased_date);
		$this->consume($p, 4);

		$this->expectExceptionMessage('Booking does not exist or was already undone');
		$this->stock()->UndoBooking($this->idOf($p, 'stock-edit-old'));
	}
}
