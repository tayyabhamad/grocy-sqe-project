<?php

declare(strict_types=1);

namespace Grocy\Tests\Unit\Support;

use Grocy\Services\StockService;
use PHPUnit\Framework\TestCase;

/**
 * Base class: every test gets a fresh copy of the migrated golden DB and new service singletons.
 */
abstract class StockTestCase extends TestCase
{
	protected Fixtures $fx;

	/**
	 * Settings (GROCY_<name>) to define before Grocy is booted. Only honoured when the test
	 * class runs in a separate process (#[RunTestsInSeparateProcesses]).
	 *
	 * @return array<string, mixed>
	 */
	protected static function settingOverrides(): array
	{
		return [];
	}

	protected function setUp(): void
	{
		GrocyTestEnvironment::boot(static::settingOverrides());
		GrocyTestEnvironment::freshDatabase();
		$this->fx = new Fixtures();
	}

	protected function tearDown(): void
	{
		GrocyTestEnvironment::resetSingletons();
	}

	protected function stock(): StockService
	{
		return StockService::GetInstance();
	}

	/** Current total stock amount of a product (sum of its stock rows) - the "shared record". */
	protected function stockAmount(int $productId, ?int $locationId = null): float
	{
		if ($locationId === null)
		{
			return (float)$this->fx->scalar('SELECT IFNULL(SUM(amount), 0) FROM stock WHERE product_id = ?', [$productId]);
		}

		return (float)$this->fx->scalar('SELECT IFNULL(SUM(amount), 0) FROM stock WHERE product_id = ? AND location_id = ?', [$productId, $locationId]);
	}

	/** @return list<object> stock rows of the product, oldest first */
	protected function stockRows(int $productId): array
	{
		return $this->fx->query('SELECT * FROM stock WHERE product_id = ? ORDER BY id', [$productId]);
	}

	/** @return list<object> journal (stock_log) of the product, oldest first */
	protected function bookings(int $productId): array
	{
		return $this->fx->query('SELECT * FROM stock_log WHERE product_id = ? ORDER BY id', [$productId]);
	}

	/** Sum of all active (not undone) journal amounts - must always equal stockAmount(). */
	protected function journalBalance(int $productId): float
	{
		return (float)$this->fx->scalar("SELECT IFNULL(SUM(amount), 0) FROM stock_log WHERE product_id = ? AND undone = 0 AND transaction_type IN ('purchase', 'consume', 'inventory-correction', 'self-production')", [$productId]);
	}

	protected function lastBookingId(int $productId): int
	{
		return (int)$this->fx->scalar('SELECT MAX(id) FROM stock_log WHERE product_id = ?', [$productId]);
	}

	/** Purchase helper (W1) with an explicit due date unless given otherwise. */
	protected function purchase(int $productId, float $amount, ?string $dueDate = '2030-01-01', ?int $locationId = null, ?float $price = null): string
	{
		return $this->stock()->AddProduct($productId, $amount, $dueDate, StockService::TRANSACTION_TYPE_PURCHASE, date('Y-m-d'), $price, $locationId);
	}

	/** Consume helper (W2). */
	protected function consume(int $productId, float $amount, ?int $locationId = null, bool $spoiled = false): string
	{
		return $this->stock()->ConsumeProduct($productId, $amount, $spoiled, StockService::TRANSACTION_TYPE_CONSUME, 'default', null, $locationId);
	}

	protected static function today(): string
	{
		return date('Y-m-d');
	}

	protected static function todayPlus(int $days): string
	{
		return date('Y-m-d', strtotime('+' . $days . ' days'));
	}

	/**
	 * Asserts that $action throws an \Exception with exactly $message and that the
	 * product's stock and journal are unchanged afterwards.
	 */
	protected function assertRejectedWithoutChange(int $productId, string $message, callable $action): void
	{
		$stockBefore = $this->stockRows($productId);
		$journalBefore = $this->bookings($productId);

		try
		{
			$action();
			$this->fail('Expected exception "' . $message . '" was not thrown');
		}
		catch (\PHPUnit\Framework\AssertionFailedError $e)
		{
			throw $e;
		}
		catch (\Exception $e)
		{
			$this->assertSame($message, $e->getMessage());
		}

		$this->assertEquals($stockBefore, $this->stockRows($productId), 'stock rows changed although the action was rejected');
		$this->assertEquals($journalBefore, $this->bookings($productId), 'journal changed although the action was rejected');
	}
}
