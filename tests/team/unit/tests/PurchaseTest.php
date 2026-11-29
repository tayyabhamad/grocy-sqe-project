<?php

declare(strict_types=1);

namespace Grocy\Tests\Unit\Tests;

use Grocy\Services\StockService;
use Grocy\Tests\Unit\Support\Fixtures;
use Grocy\Tests\Unit\Support\StockTestCase;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\Attributes\Test;
use PHPUnit\Framework\Attributes\TestDox;

/**
 * W1 Purchase - StockService::AddProduct
 * FR-01 (store stock entry + purchase booking), FR-03 (reject invalid input, no change),
 * BR-01 (amount > 0) with EP and 3-point BVA.
 */
final class PurchaseTest extends StockTestCase
{
	#[Test]
	#[TestDox('UT-FR01-01: purchase of 10 creates one stock entry and one purchase booking; stock 0 -> 10 (worked example)')]
	public function purchaseCreatesStockEntryAndBooking(): void
	{
		$p = $this->fx->product();
		$this->assertSame(0.0, $this->stockAmount($p));

		$transactionId = $this->purchase($p, 10, '2030-01-01', Fixtures::FRIDGE, 2.5);

		$this->assertNotEmpty($transactionId);
		$this->assertSame(10.0, $this->stockAmount($p));
		$rows = $this->stockRows($p);
		$this->assertCount(1, $rows);
		$this->assertSame('2030-01-01', $rows[0]->best_before_date);
		$this->assertEquals(Fixtures::FRIDGE, $rows[0]->location_id);
		$this->assertEquals(2.5, $rows[0]->price);

		$bookings = $this->bookings($p);
		$this->assertCount(1, $bookings);
		$this->assertSame(StockService::TRANSACTION_TYPE_PURCHASE, $bookings[0]->transaction_type);
		$this->assertEquals(10, $bookings[0]->amount);
		$this->assertSame($transactionId, $bookings[0]->transaction_id);
		$this->assertSame($rows[0]->stock_id, $bookings[0]->stock_id, 'booking and stock entry share the stock_id (shared record)');
		$this->assertEquals(0, $bookings[0]->undone);
		$this->assertEquals(1, $bookings[0]->user_id);
	}

	#[Test]
	#[TestDox('UT-FR01-02: a caller-supplied transaction id is kept and returned')]
	public function suppliedTransactionIdIsUsed(): void
	{
		$p = $this->fx->product();
		$transactionId = 'ut-fixed-transaction';

		$returned = $this->stock()->AddProduct($p, 1, '2030-01-01', StockService::TRANSACTION_TYPE_PURCHASE, date('Y-m-d'), null, null, null, $transactionId);

		$this->assertSame('ut-fixed-transaction', $returned);
		$this->assertSame('ut-fixed-transaction', $this->bookings($p)[0]->transaction_id);
	}

	/**
	 * EP: valid classes of the transaction type accepted by AddProduct.
	 */
	public static function validTransactionTypes(): array
	{
		return [
			'UT-FR01-03 purchase' => [StockService::TRANSACTION_TYPE_PURCHASE],
			'UT-FR01-04 inventory-correction' => [StockService::TRANSACTION_TYPE_INVENTORY_CORRECTION],
			'UT-FR01-05 self-production' => [StockService::TRANSACTION_TYPE_SELF_PRODUCTION],
		];
	}

	#[Test]
	#[DataProvider('validTransactionTypes')]
	#[TestDox('UT-FR01-03..05: AddProduct accepts transaction type $type (EP valid class)')]
	public function validTransactionTypeIsAccepted(string $type): void
	{
		$p = $this->fx->product();

		$this->stock()->AddProduct($p, 3, '2030-01-01', $type, date('Y-m-d'), null);

		$this->assertSame(3.0, $this->stockAmount($p));
		$this->assertSame($type, $this->bookings($p)[0]->transaction_type);
	}

	#[Test]
	#[TestDox('UT-FR01-06: stock label type 2 (label per unit) creates one stock entry of 1 per unit')]
	public function labelPerUnitCreatesOneEntryPerUnit(): void
	{
		$p = $this->fx->product();

		$this->stock()->AddProduct($p, 3, '2030-01-01', StockService::TRANSACTION_TYPE_PURCHASE, date('Y-m-d'), null, null, null, $tid, 2);

		$rows = $this->stockRows($p);
		$this->assertCount(3, $rows);
		foreach ($rows as $row)
		{
			$this->assertEquals(1, $row->amount);
		}
		$this->assertCount(3, array_unique(array_map(fn ($r) => $r->stock_id, $rows)), 'each unit has its own stock_id');
		$this->assertCount(3, $this->bookings($p));
		$this->assertSame(3.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-FR01-07: stock label type 1 (single label) with label printer disabled creates one entry')]
	public function singleLabelCreatesOneEntry(): void
	{
		$p = $this->fx->product();

		$this->stock()->AddProduct($p, 3, '2030-01-01', StockService::TRANSACTION_TYPE_PURCHASE, date('Y-m-d'), null, null, null, $tid, 1);

		$this->assertCount(1, $this->stockRows($p));
		$this->assertSame(3.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-FR01-08: note and shopping location are stored on booking and stock entry')]
	public function noteAndShoppingLocationAreStored(): void
	{
		$p = $this->fx->product();
		$shop = $this->fx->insert('shopping_locations', ['name' => 'UT Shop']);

		$this->stock()->AddProduct($p, 2, '2030-01-01', StockService::TRANSACTION_TYPE_PURCHASE, '2026-01-15', 1.25, Fixtures::FRIDGE, $shop, $tid, 0, false, 'ut note');

		$row = $this->stockRows($p)[0];
		$booking = $this->bookings($p)[0];
		$this->assertSame('ut note', $row->note);
		$this->assertSame('ut note', $booking->note);
		$this->assertEquals($shop, $row->shopping_location_id);
		$this->assertEquals($shop, $booking->shopping_location_id);
		$this->assertSame('2026-01-15', $row->purchased_date);
	}

	// ---------------------------------------------------------------- FR-03 / EP invalid classes

	#[Test]
	#[TestDox('UT-FR03-01: purchase of a non-existent product is rejected (EP invalid: unknown id)')]
	public function unknownProductIsRejected(): void
	{
		$this->expectExceptionMessage('Product does not exist or is inactive');
		$this->purchase(999999, 1);
	}

	#[Test]
	#[TestDox('UT-FR03-02: purchase of an inactive product is rejected, no stock change (EP invalid: inactive)')]
	public function inactiveProductIsRejected(): void
	{
		$p = $this->fx->product(['active' => 0]);
		$this->assertRejectedWithoutChange($p, 'Product does not exist or is inactive', fn () => $this->purchase($p, 1));
	}

	#[Test]
	#[TestDox('UT-FR03-03: AddProduct with transaction type "consume" is rejected (EP invalid type)')]
	public function invalidTransactionTypeIsRejected(): void
	{
		$p = $this->fx->product();
		$this->assertRejectedWithoutChange(
			$p,
			'Transaction type consume is not valid (StockService.AddProduct)',
			fn () => $this->stock()->AddProduct($p, 1, '2030-01-01', StockService::TRANSACTION_TYPE_CONSUME, date('Y-m-d'), null)
		);
	}

	#[Test]
	#[TestDox('UT-FR03-04: purchase without due date at a non-existent location is rejected')]
	public function unknownLocationWithoutDueDateIsRejected(): void
	{
		$p = $this->fx->product();
		$this->assertRejectedWithoutChange($p, 'Location does not exist', fn () => $this->purchase($p, 1, null, 999999));
	}

	#[Test]
	#[TestDox('UT-FR03-05: purchase without due date at an inactive location is rejected')]
	public function inactiveLocationWithoutDueDateIsRejected(): void
	{
		$p = $this->fx->product();
		$inactive = $this->fx->location('UT Closed Store', false, false);
		$this->assertRejectedWithoutChange($p, 'Location does not exist', fn () => $this->purchase($p, 1, null, $inactive));
	}

	// ---------------------------------------------------------------- BR-01 amount > 0 (EP + BVA)

	#[Test]
	#[TestDox('UT-BR01-01: BVA just above the limit - purchase amount 0.0001 is accepted')]
	public function amountJustAboveZeroIsAccepted(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 0.0001);
		$this->assertEqualsWithDelta(0.0001, $this->stockAmount($p), 1e-9);
	}

	#[Test]
	#[TestDox('UT-BR01-02: BVA at the limit - purchase amount 0 is rejected, stock unchanged')]
	public function amountZeroIsRejected(): void
	{
		$p = $this->fx->product();
		$this->assertRejectedWithoutChange($p, 'Amount can\'t be <= 0', fn () => $this->purchase($p, 0));
	}

	#[Test]
	#[TestDox('UT-BR01-03: BVA just below the limit - purchase amount -0.0001 is rejected, stock unchanged')]
	public function amountJustBelowZeroIsRejected(): void
	{
		$p = $this->fx->product();
		$this->assertRejectedWithoutChange($p, 'Amount can\'t be <= 0', fn () => $this->purchase($p, -0.0001));
	}

	#[Test]
	#[TestDox('UT-BR01-04: EP invalid class (amount < 0) - purchase amount -5 is rejected')]
	public function negativeAmountIsRejected(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 4);
		$this->assertRejectedWithoutChange($p, 'Amount can\'t be <= 0', fn () => $this->purchase($p, -5));
		$this->assertSame(4.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-FR01-09: two identical purchases are compacted into one stock entry of 2 (CompactStockEntries)')]
	public function identicalPurchasesAreCompacted(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 1, '2030-01-01', Fixtures::FRIDGE, 1.0);
		$this->purchase($p, 1, '2030-01-01', Fixtures::FRIDGE, 1.0);

		$rows = $this->stockRows($p);
		$this->assertCount(1, $rows);
		$this->assertEquals(2, $rows[0]->amount);
		$bookings = $this->bookings($p);
		$this->assertSame($bookings[0]->stock_id, $bookings[1]->stock_id, 'journal points to the kept stock_id');
		$this->assertSame($rows[0]->stock_id, $bookings[1]->stock_id);
	}
}
