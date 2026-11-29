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
 * FR-05 - consume with sub-product substitution (ConsumeProduct L435-444, L473-478):
 * a parent product may be consumed from the stock entries of its sub products, converting the
 * amount with the product-specific quantity unit conversion when the units differ.
 */
final class SubProductSubstitutionTest extends StockTestCase
{
	private function consumeWithSubstitution(int $p, float $amount): void
	{
		$this->stock()->ConsumeProduct($p, $amount, false, StockService::TRANSACTION_TYPE_CONSUME, 'default', null, null, $tid, true);
	}

	#[Test]
	#[TestDox('UT-FR05-12: sub product in another unit (1 Piece = 2 Pack) is used first (due earlier) and the rest comes from the parent')]
	public function subProductWithConversion(): void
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
		$this->purchase($parent, 5, '2031-01-01');
		$this->purchase($child, 4, '2030-01-01'); // 4 Pack = 2 Piece, due first

		$this->consumeWithSubstitution($parent, 3); // = 2 Piece from the child (all 4 Pack) + 1 Piece from the parent

		$this->assertSame(0.0, $this->stockAmount($child));
		$this->assertSame(4.0, $this->stockAmount($parent));
		$childBooking = $this->bookings($child)[1];
		$this->assertEquals(-4, $childBooking->amount, 'child booking is in the child unit (Pack)');
	}

	#[Test]
	#[TestDox('UT-FR05-13: sub product in another unit WITHOUT a conversion is consumed 1:1')]
	public function subProductWithoutConversion(): void
	{
		$parent = $this->fx->product();
		$child = $this->fx->product([
			'parent_product_id' => $parent,
			'qu_id_purchase' => Fixtures::QU_PACK, 'qu_id_stock' => Fixtures::QU_PACK,
			'qu_id_consume' => Fixtures::QU_PACK, 'qu_id_price' => Fixtures::QU_PACK,
		]);
		$this->purchase($parent, 5, '2031-01-01');
		$this->purchase($child, 2, '2030-01-01');

		$this->consumeWithSubstitution($parent, 3);

		$this->assertSame(0.0, $this->stockAmount($child));
		$this->assertSame(4.0, $this->stockAmount($parent));
	}

	#[Test]
	#[TestDox('UT-FR05-14: substitution allowed but the next entry is the parent itself - no conversion applied')]
	public function substitutionAllowedParentEntryFirst(): void
	{
		$parent = $this->fx->product();
		$child = $this->fx->product(['parent_product_id' => $parent]);
		$this->purchase($parent, 5, '2030-01-01'); // parent due first
		$this->purchase($child, 5, '2031-01-01');

		$this->consumeWithSubstitution($parent, 2);

		$this->assertSame(3.0, $this->stockAmount($parent));
		$this->assertSame(5.0, $this->stockAmount($child));
	}

	#[Test]
	#[Group('added-after-baseline')]
	#[TestDox('UT-FR05-15: substitution allowed, the parent entry is due first and taken whole (no conversion), the rest comes from the sub product')]
	public function substitutionParentEntryTakenWhole(): void
	{
		$parent = $this->fx->product();
		$child = $this->fx->product(['parent_product_id' => $parent]);
		$this->purchase($parent, 2, '2030-01-01');
		$this->purchase($parent, 3, '2032-01-01');
		$this->purchase($child, 5, '2031-01-01');

		$this->consumeWithSubstitution($parent, 4); // 2 (parent, whole) + 2 (child, split)

		$this->assertSame(3.0, $this->stockAmount($parent));
		$this->assertSame(3.0, $this->stockAmount($child));
	}
}
