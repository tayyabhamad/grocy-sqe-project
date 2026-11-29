<?php

declare(strict_types=1);

namespace Grocy\Tests\Mutation\Mutator;

use Infection\Mutator\Definition;
use Infection\Mutator\MutatorCategory;

/**
 * BR-04 / A-02 custom operator: drops the correlation filter from the "subsequent dependent
 * bookings" query of UndoBooking, so that ANY later active booking on the same stock entry
 * (also a plain consume) blocks the undo. This is exactly the fix suggested for defect D-A1-01:
 * a surviving mutant means no regular test pins the current (defective) behaviour.
 *
 *   - 'stock_id = :1 AND id != :2 AND (correlation_id IS NOT NULL OR correlation_id != :3) AND id > :2 AND undone = 0'
 *   + 'stock_id = :1 AND id != :2 AND (1 = 1 OR correlation_id != :3) AND id > :2 AND undone = 0'
 */
final class DependentBookingFilterRemoval extends SqlFragmentRemoval
{
	public static function getDefinition(): Definition
	{
		return new Definition(
			'BR-04: counts every later booking on the stock entry as dependent (removes the correlation_id filter).',
			MutatorCategory::SEMANTIC_ADDITION,
			'Decide the intended rule (assumption A-02) and pin it with a test.',
			<<<'DIFF'
				- '... AND (correlation_id IS NOT NULL OR correlation_id != :3) AND id > :2 ...'
				+ '... AND (1 = 1 OR correlation_id != :3) AND id > :2 ...'
				DIFF,
		);
	}

	protected function replacements(): array
	{
		// keep the :3 placeholder (still bound) but make the correlation condition always true
		return ['(correlation_id IS NOT NULL OR correlation_id != :3)' => '(1 = 1 OR correlation_id != :3)'];
	}
}
