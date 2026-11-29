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
 * BR-04 / FR-09 - state of a booking (stock_log row), StockService::UndoBooking + UndoTransaction.
 *
 * States:  ACTIVE   (undone = 0, no later dependent booking)
 *          BLOCKED  (undone = 0, a later *correlated* booking on the same stock entry exists)
 *          UNDONE   (undone = 1, undone_timestamp set)
 * Events:  undo, dependent booking created (transfer / stock edit), dependent booking undone.
 * See docs/sqe/area1/unit-tests.md for the state diagram and the transition table.
 */
final class UndoStateTest extends StockTestCase
{
	private const ALREADY_UNDONE = 'Booking does not exist or was already undone';

	private const HAS_DEPENDENTS = 'Booking has subsequent dependent bookings, undo not possible';

	private function assertUndone(int $bookingId): void
	{
		$row = $this->fx->query('SELECT undone, undone_timestamp FROM stock_log WHERE id = ?', [$bookingId])[0];
		$this->assertEquals(1, $row->undone, 'booking must be in state UNDONE');
		$this->assertNotEmpty($row->undone_timestamp, 'undone_timestamp must be set');
		$this->assertSame(substr($row->undone_timestamp, 0, 10), date('Y-m-d'));
	}

	private function assertActive(int $bookingId): void
	{
		$this->assertEquals(0, $this->fx->scalar('SELECT undone FROM stock_log WHERE id = ?', [$bookingId]), 'booking must stay ACTIVE');
	}

	#[Test]
	#[TestDox('UT-BR04-01 ST-1 ACTIVE --undo--> UNDONE: undo of a purchase removes its stock entry (stock 10 -> 0)')]
	public function undoPurchase(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$booking = $this->lastBookingId($p);

		$this->stock()->UndoBooking($booking);

		$this->assertUndone($booking);
		$this->assertSame([], $this->stockRows($p));
		$this->assertSame(0.0, $this->journalBalance($p));
	}

	#[Test]
	#[TestDox('UT-BR04-02 ST-2 ACTIVE --undo--> UNDONE: undo of a consume puts the amount back (6 -> 10) with the original stock_id')]
	public function undoConsume(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE, 3.0);
		$this->consume($p, 4);
		$consume = $this->lastBookingId($p);
		$stockId = $this->stockRows($p)[0]->stock_id;

		$this->stock()->UndoBooking($consume);

		$this->assertUndone($consume);
		$this->assertSame(10.0, $this->stockAmount($p));
		$restored = $this->fx->query('SELECT * FROM stock WHERE product_id = ? AND amount = 4', [$p])[0];
		$this->assertSame($stockId, $restored->stock_id);
		$this->assertSame('2030-01-01', $restored->best_before_date);
		$this->assertEquals(Fixtures::FRIDGE, $restored->location_id);
		$this->assertEquals(3.0, $restored->price);
		$this->assertEquals(0, $restored->open);
		$this->assertSame($this->journalBalance($p), $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR04-03 ST-3 UNDONE --undo--> rejected: a purchase cannot be undone twice, stock unchanged')]
	public function undoPurchaseTwiceIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$booking = $this->lastBookingId($p);
		$this->stock()->UndoBooking($booking);

		$this->assertRejectedWithoutChange($p, self::ALREADY_UNDONE, fn () => $this->stock()->UndoBooking($booking));
		$this->assertUndone($booking);
	}

	#[Test]
	#[TestDox('UT-BR04-04 ST-4 UNDONE --undo--> rejected: a consume cannot be undone twice (stock not doubled)')]
	public function undoConsumeTwiceIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->consume($p, 4);
		$consume = $this->lastBookingId($p);
		$this->stock()->UndoBooking($consume);

		$this->assertRejectedWithoutChange($p, self::ALREADY_UNDONE, fn () => $this->stock()->UndoBooking($consume));
		$this->assertSame(10.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR04-05 ST-5 non-existent booking --undo--> rejected')]
	public function undoUnknownBookingIsRejected(): void
	{
		$this->expectExceptionMessage(self::ALREADY_UNDONE);
		$this->stock()->UndoBooking(999999);
	}

	#[Test]
	#[TestDox('UT-BR04-06 ST-6 ACTIVE --transfer--> BLOCKED --undo--> rejected: purchase with a later transfer cannot be undone')]
	public function undoPurchaseWithLaterTransferIsRejected(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE);
		$purchase = $this->lastBookingId($p);
		$this->stock()->TransferProduct($p, 3, Fixtures::FRIDGE, $pantry);

		$this->assertRejectedWithoutChange($p, self::HAS_DEPENDENTS, fn () => $this->stock()->UndoBooking($purchase));
		$this->assertActive($purchase);
	}

	#[Test]
	#[TestDox('UT-BR04-07 ST-7 BLOCKED --undo dependent--> ACTIVE --undo--> UNDONE: after undoing the transfer the purchase can be undone')]
	public function undoAfterDependentWasUndone(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE);
		$purchase = $this->lastBookingId($p);
		$this->stock()->TransferProduct($p, 3, Fixtures::FRIDGE, $pantry);
		$transferFrom = (int)$this->fx->scalar("SELECT id FROM stock_log WHERE product_id = ? AND transaction_type = 'transfer_from'", [$p]);

		$this->stock()->UndoBooking($transferFrom); // undoes transfer_from + transfer_to (correlated)
		$this->assertSame(10.0, $this->stockAmount($p, Fixtures::FRIDGE));
		$this->assertSame(0.0, $this->stockAmount($p, $pantry));

		$this->stock()->UndoBooking($purchase);
		$this->assertUndone($purchase);
		$this->assertSame(0.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR04-08 ST-8 ACTIVE self-production --undo--> rejected ("cannot be undone"), booking stays ACTIVE')]
	public function undoSelfProductionIsRejected(): void
	{
		$p = $this->fx->product();
		$this->stock()->AddProduct($p, 2, '2030-01-01', StockService::TRANSACTION_TYPE_SELF_PRODUCTION, date('Y-m-d'), null);
		$booking = $this->lastBookingId($p);

		$this->assertRejectedWithoutChange($p, 'This booking cannot be undone', fn () => $this->stock()->UndoBooking($booking));
		$this->assertActive($booking);
	}

	#[Test]
	#[TestDox('UT-BR04-09 ST-1 for inventory-correction (+): ACTIVE --undo--> UNDONE removes the added entry')]
	public function undoPositiveInventoryCorrection(): void
	{
		$p = $this->fx->product();
		$this->stock()->AddProduct($p, 5, '2030-01-01', StockService::TRANSACTION_TYPE_INVENTORY_CORRECTION, date('Y-m-d'), null);
		$booking = $this->lastBookingId($p);

		$this->stock()->UndoBooking($booking);

		$this->assertUndone($booking);
		$this->assertSame(0.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR04-10 ST-2 for inventory-correction (-): ACTIVE --undo--> UNDONE puts the removed amount back')]
	public function undoNegativeInventoryCorrection(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5);
		$this->stock()->ConsumeProduct($p, 2, false, StockService::TRANSACTION_TYPE_INVENTORY_CORRECTION);
		$booking = $this->lastBookingId($p);

		$this->stock()->UndoBooking($booking);

		$this->assertUndone($booking);
		$this->assertSame(5.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR04-11: undo of a consume of an opened entry restores it as opened (open = 1, opened_date kept)')]
	public function undoConsumeOfOpenedEntry(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 2);
		$this->stock()->OpenProduct($p, 2);
		$this->consume($p, 1);
		$consume = $this->lastBookingId($p);

		$this->stock()->UndoBooking($consume);

		$this->assertUndone($consume);
		$restored = $this->fx->query('SELECT * FROM stock WHERE product_id = ? ORDER BY id DESC LIMIT 1', [$p])[0];
		$this->assertEquals(1, $restored->open);
		$this->assertSame(date('Y-m-d'), $restored->opened_date);
	}

	#[Test]
	#[TestDox('UT-BR04-12: inventory-correction booking with amount 0 (legacy / corrupt row) cannot be undone')]
	public function undoZeroInventoryCorrectionIsRejected(): void
	{
		// Only reachable with data not created by AddProduct/ConsumeProduct (both reject amount 0);
		// needed for MC/DC of the "amount < 0" condition at UndoBooking L1523.
		$p = $this->fx->product();
		$booking = $this->fx->insert('stock_log', [
			'product_id' => $p, 'amount' => 0, 'stock_id' => 'ut-zero', 'transaction_type' => 'inventory-correction', 'user_id' => 1,
		]);

		$this->expectExceptionMessage('This booking cannot be undone');
		$this->stock()->UndoBooking($booking);
	}

	// ------------------------------------------------------------------ UndoTransaction (FR-09 "whole transaction")

	#[Test]
	#[TestDox('UT-BR04-13: undo of a whole consume transaction that spanned two stock entries restores both')]
	public function undoTransaction(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 3, '2030-01-01');
		$this->purchase($p, 3, '2031-01-01');
		$tid = $this->consume($p, 5); // 3 from the first entry + 2 from the second

		$this->stock()->UndoTransaction($tid);

		$this->assertSame(6.0, $this->stockAmount($p));
		$this->assertSame(0, (int)$this->fx->scalar("SELECT COUNT(*) FROM stock_log WHERE transaction_id = ? AND undone = 0", [$tid]));
	}

	#[Test]
	#[TestDox('UT-BR04-14: undo of an already undone transaction is rejected (UNDONE --undo--> rejected)')]
	public function undoTransactionTwiceIsRejected(): void
	{
		$p = $this->fx->product();
		$tid = $this->purchase($p, 3);
		$this->stock()->UndoTransaction($tid);

		$this->assertRejectedWithoutChange($p, 'This transaction was not found or already undone', fn () => $this->stock()->UndoTransaction($tid));
	}

	#[Test]
	#[TestDox('UT-BR04-15: undo of an unknown transaction is rejected')]
	public function undoUnknownTransactionIsRejected(): void
	{
		$this->expectExceptionMessage('This transaction was not found or already undone');
		$this->stock()->UndoTransaction('ut-no-such-transaction');
	}

	#[Test]
	#[TestDox('UT-BR04-16: UndoTransaction of a whole transfer undoes both transfer bookings via the skip-correlated path (skip = true)')]
	public function undoTransactionOfTransfer(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE);
		$tid = null;
		$this->stock()->TransferProduct($p, 10, Fixtures::FRIDGE, $pantry, 'default', $tid);

		$this->stock()->UndoTransaction($tid);

		$this->assertSame(10.0, $this->stockAmount($p, Fixtures::FRIDGE));
		$this->assertSame(0.0, $this->stockAmount($p, $pantry));
	}

	#[Test]
	#[Group('added-after-baseline')]
	#[TestDox('UT-BR04-24 T5: UndoTransaction of a purchase whose entry was transferred later is rejected (BLOCKED, skip-correlated path)')]
	public function undoTransactionWithDependentsIsRejected(): void
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$tid = $this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE);
		$this->stock()->TransferProduct($p, 3, Fixtures::FRIDGE, $pantry);

		$this->assertRejectedWithoutChange($p, self::HAS_DEPENDENTS, fn () => $this->stock()->UndoTransaction($tid));
	}

	#[Test]
	#[TestDox('UT-BR04-25 (DEF fix, D-A1-01, A-02): undo of a purchase whose stock entry was partly consumed is rejected (ACTIVE with dependent consume --undo--> rejected)')]
	public function undoPurchaseAfterPartialConsumeIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$purchase = $this->lastBookingId($p);
		$this->consume($p, 4); // consume booking on the same stock_id, correlation_id = NULL

		$this->assertRejectedWithoutChange($p, self::HAS_DEPENDENTS, fn () => $this->stock()->UndoBooking($purchase));
		$this->assertSame($this->journalBalance($p), $this->stockAmount($p), 'stock and journal must agree');
		$this->assertEquals(0, $this->fx->scalar('SELECT undone FROM stock_log WHERE id = ?', [$purchase]), 'purchase must stay active');
	}

	#[Test]
	#[TestDox('UT-BR04-26 (DEF fix, MC/DC: inventory-correction with amount > 0): undo of a positive inventory correction whose entry was partly consumed is rejected')]
	public function undoPositiveInventoryCorrectionAfterConsumeIsRejected(): void
	{
		$p = $this->fx->product();
		$this->stock()->AddProduct($p, 5, '2030-01-01', StockService::TRANSACTION_TYPE_INVENTORY_CORRECTION, date('Y-m-d'), null);
		$booking = $this->lastBookingId($p);
		$this->consume($p, 2);

		$this->assertRejectedWithoutChange($p, self::HAS_DEPENDENTS, fn () => $this->stock()->UndoBooking($booking));
	}

	#[Test]
	#[TestDox('UT-BR04-27 (DEF fix, MC/DC: inventory-correction with amount < 0): a negative inventory correction does not create the entry, so a later consume does not block its undo')]
	public function undoNegativeInventoryCorrectionWithLaterConsumeIsAllowed(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5);
		$this->stock()->ConsumeProduct($p, 2, false, StockService::TRANSACTION_TYPE_INVENTORY_CORRECTION);
		$booking = $this->lastBookingId($p);
		$this->consume($p, 1);

		$this->stock()->UndoBooking($booking);

		$this->assertUndone($booking);
		$this->assertSame(4.0, $this->stockAmount($p));
	}
}
