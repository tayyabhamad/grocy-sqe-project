<?php

declare(strict_types=1);

namespace Grocy\Tests\Unit\Tests;

use Grocy\Services\StockService;
use Grocy\Tests\Unit\Support\Fixtures;
use Grocy\Tests\Unit\Support\StockTestCase;
use PHPUnit\Framework\Attributes\Test;
use PHPUnit\Framework\Attributes\TestDox;

/**
 * W2 Consume - StockService::ConsumeProduct
 * FR-05 (FIFO / first due first out, consume booking), FR-06 (reject > stock), FR-07 (spoiled),
 * FR-08 (location / specific stock entry), BR-01 (0 < amount <= available stock) with EP + BVA.
 */
final class ConsumeTest extends StockTestCase
{
	private const NOT_ENOUGH = 'Amount to be consumed cannot be > current unopened stock amount (if supplied, at the desired location)';

	#[Test]
	#[TestDox('UT-FR05-01: worked example - purchase 10, consume 4 => stock 6 and a consume booking of -4')]
	public function consumeReducesStockAndWritesBooking(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);

		$transactionId = $this->consume($p, 4);

		$this->assertSame(6.0, $this->stockAmount($p));
		$consume = $this->bookings($p)[1];
		$this->assertSame(StockService::TRANSACTION_TYPE_CONSUME, $consume->transaction_type);
		$this->assertEquals(-4, $consume->amount);
		$this->assertSame($transactionId, $consume->transaction_id);
		$this->assertSame(date('Y-m-d'), $consume->used_date);
		$this->assertSame($this->stockRows($p)[0]->stock_id, $consume->stock_id);
		$this->assertEquals(0, $consume->spoiled);
		$this->assertSame($this->journalBalance($p), $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-FR05-02: first due first out - the entry due first is used up, then the next one is split')]
	public function firstDueFirstOut(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 3, '2031-01-01');
		$this->purchase($p, 2, '2030-01-01'); // due earlier => must be consumed first

		$this->consume($p, 4);

		$rows = $this->stockRows($p);
		$this->assertCount(1, $rows);
		$this->assertSame('2031-01-01', $rows[0]->best_before_date);
		$this->assertEquals(1, $rows[0]->amount);
		$consumes = array_values(array_filter($this->bookings($p), fn ($b) => $b->transaction_type === 'consume'));
		$this->assertCount(2, $consumes);
		$this->assertEquals(-2, $consumes[0]->amount, 'whole earlier-due entry taken first');
		$this->assertSame('2030-01-01', $consumes[0]->best_before_date);
		$this->assertEquals(-2, $consumes[1]->amount, 'rest taken from the later entry');
		$this->assertSame($consumes[0]->transaction_id, $consumes[1]->transaction_id, 'one transaction');
	}

	#[Test]
	#[TestDox('UT-FR05-03: consume smaller than the first entry splits it and leaves later entries untouched (loop break)')]
	public function smallConsumeTouchesOnlyFirstEntry(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5, '2030-01-01');
		$this->purchase($p, 5, '2031-01-01');

		$this->consume($p, 2);

		$rows = $this->stockRows($p);
		$this->assertCount(2, $rows);
		$this->assertEquals(3, $rows[0]->amount);
		$this->assertEquals(5, $rows[1]->amount);
		$this->assertCount(3, $this->bookings($p), 'exactly one consume booking');
	}

	#[Test]
	#[TestDox('UT-FR05-04: ConsumeProduct accepts transaction type inventory-correction (EP valid class)')]
	public function inventoryCorrectionTypeIsAccepted(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5);

		$this->stock()->ConsumeProduct($p, 2, false, StockService::TRANSACTION_TYPE_INVENTORY_CORRECTION);

		$this->assertSame(3.0, $this->stockAmount($p));
		$this->assertSame('inventory-correction', $this->bookings($p)[1]->transaction_type);
	}

	#[Test]
	#[TestDox('UT-FR05-05: ConsumeProduct with transaction type "purchase" is rejected, stock unchanged (EP invalid type)')]
	public function invalidTransactionTypeIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5);
		$this->assertRejectedWithoutChange(
			$p,
			'Transaction type purchase is not valid (StockService.ConsumeProduct)',
			fn () => $this->stock()->ConsumeProduct($p, 1, false, StockService::TRANSACTION_TYPE_PURCHASE)
		);
	}

	#[Test]
	#[TestDox('UT-FR05-06: consume of a non-existent product is rejected (EP invalid: unknown id)')]
	public function unknownProductIsRejected(): void
	{
		$this->expectExceptionMessage('Product does not exist or is inactive');
		$this->consume(999999, 1);
	}

	#[Test]
	#[TestDox('UT-FR05-07: consume of an inactive product is rejected, stock unchanged (EP invalid: inactive)')]
	public function inactiveProductIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5);
		$this->fx->query('UPDATE products SET active = 0 WHERE id = ?', [$p]);
		$this->assertRejectedWithoutChange($p, 'Product does not exist or is inactive', fn () => $this->consume($p, 1));
	}

	#[Test]
	#[TestDox('UT-FR05-08: a caller-supplied transaction id is used for the consume booking')]
	public function suppliedTransactionIdIsUsed(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5);
		$tid = 'ut-consume-tx';

		$returned = $this->stock()->ConsumeProduct($p, 1, false, StockService::TRANSACTION_TYPE_CONSUME, 'default', null, null, $tid);

		$this->assertSame('ut-consume-tx', $returned);
		$this->assertSame('ut-consume-tx', $this->bookings($p)[1]->transaction_id);
	}

	#[Test]
	#[TestDox('UT-FR05-09: with "auto add below min. stock" enabled, consuming below min stock adds the product to shopping list 1')]
	public function autoAddToShoppingListBelowMinStock(): void
	{
		$p = $this->fx->product(['min_stock_amount' => 5]);
		$this->purchase($p, 6);
		$this->fx->setUserSetting('shopping_list_auto_add_below_min_stock_amount', '1');
		$this->fx->setUserSetting('shopping_list_auto_add_below_min_stock_amount_list_id', '1');

		$this->consume($p, 3);

		$entry = $this->fx->query('SELECT * FROM shopping_list WHERE product_id = ?', [$p]);
		$this->assertCount(1, $entry);
		$this->assertEquals(2, $entry[0]->amount, 'missing amount = 5 - 3');
	}

	#[Test]
	#[TestDox('UT-FR05-10: without the auto-add setting nothing is put on the shopping list')]
	public function noAutoAddByDefault(): void
	{
		$p = $this->fx->product(['min_stock_amount' => 5]);
		$this->purchase($p, 6);

		$this->consume($p, 3);

		$this->assertSame([], $this->fx->query('SELECT * FROM shopping_list WHERE product_id = ?', [$p]));
	}

	#[Test]
	#[TestDox('UT-FR05-11: opened entries are consumed before unopened ones (opened first rule)')]
	public function openedEntryIsConsumedFirst(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 2, '2030-01-01');
		$this->purchase($p, 2, '2031-01-01');
		$later = $this->stockRows($p)[1];
		$this->fx->query('UPDATE stock SET open = 1, opened_date = ? WHERE id = ?', [date('Y-m-d'), $later->id]);

		$this->consume($p, 1);

		$consume = $this->bookings($p)[2];
		$this->assertSame($later->stock_id, $consume->stock_id, 'opened entry used although due later');
	}

	// ---------------------------------------------------------------- FR-06 / BR-01 upper limit

	#[Test]
	#[TestDox('UT-FR06-01: worked example - stock 6, consume 7 is rejected and stock stays 6')]
	public function consumeMoreThanStockIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->consume($p, 4);

		$this->assertRejectedWithoutChange($p, self::NOT_ENOUGH, fn () => $this->consume($p, 7));
		$this->assertSame(6.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-FR06-02: consume of a product with no stock at all is rejected (EP invalid: empty stock)')]
	public function consumeWithoutStockIsRejected(): void
	{
		$p = $this->fx->product();
		$this->assertRejectedWithoutChange($p, self::NOT_ENOUGH, fn () => $this->consume($p, 1));
	}

	#[Test]
	#[TestDox('UT-BR01-05: BVA lower limit just above - consume 0.0001 of 10 is accepted')]
	public function consumeJustAboveZero(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->consume($p, 0.0001);
		$this->assertEqualsWithDelta(9.9999, $this->stockAmount($p), 1e-9);
	}

	#[Test]
	#[TestDox('UT-BR01-06: BVA lower limit at - consume 0 is rejected, stock unchanged')]
	public function consumeZeroIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->assertRejectedWithoutChange($p, 'Amount can\'t be <= 0', fn () => $this->consume($p, 0));
	}

	#[Test]
	#[TestDox('UT-BR01-07: BVA lower limit just below - consume -0.0001 is rejected, stock unchanged')]
	public function consumeJustBelowZeroIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->assertRejectedWithoutChange($p, 'Amount can\'t be <= 0', fn () => $this->consume($p, -0.0001));
	}

	#[Test]
	#[TestDox('UT-BR01-08: BVA upper limit just below - consume 9.9999 of 10 is accepted')]
	public function consumeJustBelowStock(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->consume($p, 9.9999);
		$this->assertEqualsWithDelta(0.0001, $this->stockAmount($p), 1e-9);
	}

	#[Test]
	#[TestDox('UT-BR01-09: BVA upper limit at - consume exactly the stock (10 of 10) is accepted, entry deleted')]
	public function consumeExactlyStock(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->consume($p, 10);
		$this->assertSame(0.0, $this->stockAmount($p));
		$this->assertSame([], $this->stockRows($p));
		$this->assertEquals(-10, $this->bookings($p)[1]->amount);
	}

	#[Test]
	#[TestDox('UT-BR01-10: BVA upper limit just above - consume 10.0001 of 10 is rejected, stock unchanged')]
	public function consumeJustAboveStockIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->assertRejectedWithoutChange($p, self::NOT_ENOUGH, fn () => $this->consume($p, 10.0001));
	}

	// ---------------------------------------------------------------- FR-08 location / BR-01 limit per location

	private function stockAtTwoLocations(?int &$pantry): int
	{
		$p = $this->fx->product();
		$pantry = $this->fx->location('UT Pantry');
		$this->purchase($p, 6, '2030-01-01', Fixtures::FRIDGE);
		$this->purchase($p, 4, '2031-01-01', $pantry);

		return $p;
	}

	#[Test]
	#[TestDox('UT-BR01-11: BVA location limit just below - consume 3.9999 at a location holding 4 is accepted')]
	public function consumeAtLocationJustBelowLimit(): void
	{
		$p = $this->stockAtTwoLocations($pantry);
		$this->consume($p, 3.9999, $pantry);
		$this->assertEqualsWithDelta(0.0001, $this->stockAmount($p, $pantry), 1e-9);
		$this->assertSame(6.0, $this->stockAmount($p, Fixtures::FRIDGE), 'other location untouched');
	}

	#[Test]
	#[TestDox('UT-BR01-12: BVA location limit at - consume 4 at a location holding 4 is accepted')]
	public function consumeAtLocationAtLimit(): void
	{
		$p = $this->stockAtTwoLocations($pantry);
		$this->consume($p, 4, $pantry);
		$this->assertSame(0.0, $this->stockAmount($p, $pantry));
		$this->assertSame(6.0, $this->stockAmount($p, Fixtures::FRIDGE));
	}

	#[Test]
	#[TestDox('UT-BR01-13: BVA location limit just above - consume 4.0001 at a location holding 4 is rejected although total stock is 10')]
	public function consumeAtLocationJustAboveLimitIsRejected(): void
	{
		$p = $this->stockAtTwoLocations($pantry);
		$this->assertRejectedWithoutChange($p, self::NOT_ENOUGH, fn () => $this->consume($p, 4.0001, $pantry));
	}

	#[Test]
	#[TestDox('UT-FR08-01: consume at a non-existent location is rejected (EP invalid location)')]
	public function consumeAtUnknownLocationIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5);
		$this->assertRejectedWithoutChange($p, 'Location does not exist', fn () => $this->consume($p, 1, 999999));
	}

	#[Test]
	#[TestDox('UT-FR08-02: consume of one specific stock entry uses that entry, not the FIFO one')]
	public function consumeSpecificStockEntry(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 3, '2030-01-01');
		$this->purchase($p, 3, '2031-01-01');
		$specific = $this->stockRows($p)[1]->stock_id; // due later, FIFO would not pick it

		$this->stock()->ConsumeProduct($p, 2, false, StockService::TRANSACTION_TYPE_CONSUME, $specific);

		$this->assertSame($specific, $this->bookings($p)[2]->stock_id);
		$this->assertEquals(1, $this->fx->scalar('SELECT amount FROM stock WHERE stock_id = ?', [$specific]));
		$this->assertEquals(3, $this->stockRows($p)[0]->amount);
	}

	#[Test]
	#[TestDox('UT-FR07-01: a spoiled consume stores spoiled = 1 on the booking')]
	public function spoiledFlagIsStored(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 5);
		$this->consume($p, 1, null, true);
		$this->assertEquals(1, $this->bookings($p)[1]->spoiled);
	}
}
