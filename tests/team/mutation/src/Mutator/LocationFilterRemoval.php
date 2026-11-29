<?php

declare(strict_types=1);

namespace Grocy\Tests\Mutation\Mutator;

use Infection\Mutator\Definition;
use Infection\Mutator\MutatorCategory;

/**
 * BR-01 / FR-06 custom operator: makes a stock query location-agnostic, e.g. the consume limit
 * "amount <= stock AT THE GIVEN LOCATION" becomes "amount <= TOTAL stock of the product".
 *
 *   - where('product_id = :1 AND location_id = :2', $productId, $locationId)->sum('amount')
 *   + where('product_id = :1 AND (location_id = :2 OR 1 = 1)', $productId, $locationId)->sum('amount')
 */
final class LocationFilterRemoval extends SqlFragmentRemoval
{
	public static function getDefinition(): Definition
	{
		return new Definition(
			'BR-01: replaces the per-location stock check by the location-agnostic (total) one.',
			MutatorCategory::SEMANTIC_REDUCTION,
			'Add a boundary test with stock at two locations that consumes just above the stock of one location.',
			<<<'DIFF'
				- where('product_id = :1 AND location_id = :2', $productId, $locationId)
				+ where('product_id = :1 AND (location_id = :2 OR 1 = 1)', $productId, $locationId)
				DIFF,
		);
	}

	protected function replacements(): array
	{
		// keep the :2 placeholder (the location id is still bound) but make the condition always true
		return [' AND location_id = :2' => ' AND (location_id = :2 OR 1 = 1)'];
	}
}
