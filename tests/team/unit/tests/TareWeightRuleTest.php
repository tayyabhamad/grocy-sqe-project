<?php

declare(strict_types=1);

namespace Grocy\Tests\Unit\Tests;

use Grocy\Services\StockService;
use Grocy\Tests\Unit\Support\StockTestCase;
use PHPUnit\Framework\Attributes\Group;
use PHPUnit\Framework\Attributes\Test;
use PHPUnit\Framework\Attributes\TestDox;

/**
 * BR-03 / FR-04 - tare weight handling.
 * Purchase (AddProduct L130-143):  T = enable_tare_weight_handling == 1, X = addExactAmount,
 *                                  G = amount' <= tare + stock  (reject)
 * Consume  (ConsumeProduct L387-399): T, Y = consumeExactAmount, L = amount' < tare (reject)
 * Fixture: "flour jar" tare 200 g, net stock 1000 g  => current gross weight 1200 g.
 */
final class TareWeightRuleTest extends StockTestCase
{
	private const PURCHASE_TOO_LOW = 'The amount cannot be lower or equal than the defined tare weight + current stock amount';

	private const CONSUME_TOO_LOW = 'The amount cannot be lower than the defined tare weight';

	/** Tare product with 1000 net in stock (gross 1200). */
	private function flourJar(): int
	{
		$p = $this->fx->tareProduct(200);
		$this->purchase($p, 1200); // gross 1200 on empty stock => posted 1000

		return $p;
	}

	private function purchaseTare(int $p, float $amount, bool $exact = false): void
	{
		$this->stock()->AddProduct($p, $amount, '2030-01-01', StockService::TRANSACTION_TYPE_PURCHASE, date('Y-m-d'), null, null, null, $tid, 0, $exact);
	}

	private function consumeTare(int $p, float $amount, bool $exact = false): void
	{
		$this->stock()->ConsumeProduct($p, $amount, false, StockService::TRANSACTION_TYPE_CONSUME, 'default', null, null, $tid, false, $exact);
	}

	// ------------------------------------------------------------------ purchase decision table

	#[Test]
	#[TestDox('UT-BR03-01 DT-P1 (T=0, X=0): non-tare product, amount posted as entered')]
	public function purchaseNonTare(): void
	{
		$p = $this->fx->product();
		$this->purchaseTare($p, 5);
		$this->assertSame(5.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR03-02 DT-P2 (T=0, X=1): addExactAmount has no effect without tare handling')]
	public function purchaseNonTareExactFlagIgnored(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->purchaseTare($p, 5, true);
		$this->assertSame(15.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR03-03: first tare purchase on empty stock - gross 1200 with tare 200 posts 1000')]
	public function firstTarePurchase(): void
	{
		$p = $this->flourJar();
		$this->assertSame(1000.0, $this->stockAmount($p));
		$this->assertEquals(1000, $this->bookings($p)[0]->amount);
	}

	#[Test]
	#[TestDox('UT-BR03-04 DT-P3 (T=1, X=0, G=false): gross 1500 => posted 1500 - 1000 - 200 = 300')]
	public function purchaseTareGross(): void
	{
		$p = $this->flourJar();
		$this->purchaseTare($p, 1500);
		$this->assertSame(1300.0, $this->stockAmount($p));
		$this->assertEquals(300, $this->bookings($p)[1]->amount);
	}

	#[Test]
	#[TestDox('UT-BR03-05 DT-P4 (T=1, X=0, G=true): gross 1100 <= 1200 is rejected, stock unchanged')]
	public function purchaseTareGrossTooLow(): void
	{
		$p = $this->flourJar();
		$this->assertRejectedWithoutChange($p, self::PURCHASE_TOO_LOW, fn () => $this->purchaseTare($p, 1100));
	}

	#[Test]
	#[TestDox('UT-BR03-06 DT-P5 (T=1, X=1, G=false): exact amount 50 is posted as 50')]
	public function purchaseTareExact(): void
	{
		$p = $this->flourJar();
		$this->purchaseTare($p, 50, true);
		$this->assertSame(1050.0, $this->stockAmount($p));
		$this->assertEquals(50, $this->bookings($p)[1]->amount);
	}

	#[Test]
	#[TestDox('UT-BR03-07 BVA tare+stock just below: gross 1199.9999 is rejected')]
	public function purchaseTareJustBelowLimit(): void
	{
		$p = $this->flourJar();
		$this->assertRejectedWithoutChange($p, self::PURCHASE_TOO_LOW, fn () => $this->purchaseTare($p, 1199.9999));
	}

	#[Test]
	#[TestDox('UT-BR03-08 BVA tare+stock at: gross 1200 (= tare + stock) is rejected')]
	public function purchaseTareAtLimit(): void
	{
		$p = $this->flourJar();
		$this->assertRejectedWithoutChange($p, self::PURCHASE_TOO_LOW, fn () => $this->purchaseTare($p, 1200));
	}

	#[Test]
	#[TestDox('UT-BR03-09 BVA tare+stock just above: gross 1200.0001 is accepted and posts 0.0001')]
	public function purchaseTareJustAboveLimit(): void
	{
		$p = $this->flourJar();
		$this->purchaseTare($p, 1200.0001);
		$this->assertEqualsWithDelta(1000.0001, $this->stockAmount($p), 1e-6);
	}

	// ------------------------------------------------------------------ consume decision table

	#[Test]
	#[TestDox('UT-BR03-10 DT-C1 (T=0, Y=0): non-tare consume posts the entered amount')]
	public function consumeNonTare(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->consumeTare($p, 2);
		$this->assertSame(8.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR03-11 DT-C2 (T=0, Y=1): consumeExactAmount has no effect without tare handling')]
	public function consumeNonTareExactIgnored(): void
	{
		$p = $this->fx->product();
		$this->purchase($p, 10);
		$this->consumeTare($p, 2, true);
		$this->assertSame(8.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR03-12 DT-C3 (T=1, Y=0, L=false): new gross 1100 => consumes |1100 - 1000 - 200| = 100')]
	public function consumeTareGross(): void
	{
		$p = $this->flourJar();
		$this->consumeTare($p, 1100);
		$this->assertSame(900.0, $this->stockAmount($p));
		$this->assertEquals(-100, $this->bookings($p)[1]->amount);
	}

	#[Test]
	#[TestDox('UT-BR03-13 DT-C4 (T=1, Y=0, L=true): gross 150 < tare 200 is rejected, stock unchanged')]
	public function consumeTareBelowTare(): void
	{
		$p = $this->flourJar();
		$this->assertRejectedWithoutChange($p, self::CONSUME_TOO_LOW, fn () => $this->consumeTare($p, 150));
	}

	#[Test]
	#[TestDox('UT-BR03-14 BVA tare just below: gross 199.9999 is rejected')]
	public function consumeTareJustBelowTare(): void
	{
		$p = $this->flourJar();
		$this->assertRejectedWithoutChange($p, self::CONSUME_TOO_LOW, fn () => $this->consumeTare($p, 199.9999));
	}

	#[Test]
	#[TestDox('UT-BR03-15 BVA tare at: gross 200 (empty container) consumes the whole stock of 1000')]
	public function consumeTareAtTare(): void
	{
		$p = $this->flourJar();
		$this->consumeTare($p, 200);
		$this->assertSame(0.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR03-16 BVA tare just above: gross 200.0001 consumes 999.9999')]
	public function consumeTareJustAboveTare(): void
	{
		$p = $this->flourJar();
		$this->consumeTare($p, 200.0001);
		$this->assertEqualsWithDelta(0.0001, $this->stockAmount($p), 1e-6);
	}

	#[Test]
	#[TestDox('UT-BR03-17 DT-C5 (T=1, Y=1, L=false): exact consume of 100 posts 100')]
	public function consumeTareExact(): void
	{
		$p = $this->flourJar();
		$this->consumeTare($p, 100, true);
		$this->assertSame(900.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR03-18 DT-C6 (T=1, Y=1, L=true): exact consume of 1000.0001 (> stock) is rejected with the tare message')]
	public function consumeTareExactMoreThanStock(): void
	{
		$p = $this->flourJar();
		$this->assertRejectedWithoutChange($p, self::CONSUME_TOO_LOW, fn () => $this->consumeTare($p, 1000.0001, true));
	}

	#[Test]
	#[TestDox('UT-BR03-19 BVA exact consume at stock: exact 1000 empties the jar')]
	public function consumeTareExactAllStock(): void
	{
		$p = $this->flourJar();
		$this->consumeTare($p, 1000, true);
		$this->assertSame(0.0, $this->stockAmount($p));
	}

	#[Test]
	#[TestDox('UT-BR03-20: unchanged gross weight (1200) posts 0 - no consume booking, stock unchanged')]
	public function consumeTareUnchangedGross(): void
	{
		$p = $this->flourJar();
		$this->consumeTare($p, 1200);
		$this->assertSame(1000.0, $this->stockAmount($p));
		$this->assertCount(1, $this->bookings($p), 'no consume booking written');
	}

	#[Test]
	#[TestDox('UT-BR03-21 EP invalid: tare purchase amount 0 is rejected by the BR-01 guard before tare handling')]
	public function tarePurchaseZero(): void
	{
		$p = $this->flourJar();
		$this->assertRejectedWithoutChange($p, 'Amount can\'t be <= 0', fn () => $this->purchaseTare($p, 0));
	}

	#[Test]
	#[Group('added-after-baseline')]
	#[TestDox('UT-BR03-22 DT-P4 / MC/DC pair for addExactAmount: gross 50 WITHOUT the exact flag is rejected (same input as UT-BR03-06)')]
	public function purchaseTareSmallGrossRejected(): void
	{
		$p = $this->flourJar();
		$this->assertRejectedWithoutChange($p, self::PURCHASE_TOO_LOW, fn () => $this->purchaseTare($p, 50));
	}

	#[Test]
	#[Group('added-after-baseline')]
	#[TestDox('UT-BR03-23 DT-C4 / MC/DC pair for consumeExactAmount: gross 100 WITHOUT the exact flag is rejected (same input as UT-BR03-17)')]
	public function consumeTareSmallGrossRejected(): void
	{
		$p = $this->flourJar();
		$this->assertRejectedWithoutChange($p, self::CONSUME_TOO_LOW, fn () => $this->consumeTare($p, 100));
	}
}
