<?php

declare(strict_types=1);

namespace Grocy\Tests\Mutation\Mutator;

use Infection\Mutator\Definition;
use Infection\Mutator\MutatorCategory;

/**
 * BR-04 custom operator: removes the "undone = 0" guard from a stock_log query, i.e. lets an
 * already UNDONE booking be selected again (state UNDONE -> UNDONE would become possible).
 *
 *   - where('id = :1 AND undone = 0', $bookingId)
 *   + where('id = :1', $bookingId)
 */
final class UndoneGuardRemoval extends SqlFragmentRemoval
{
	public static function getDefinition(): Definition
	{
		return new Definition(
			'BR-04: removes the "undone = 0" state guard from a stock_log WHERE clause.',
			MutatorCategory::SEMANTIC_REDUCTION,
			'Add a test that undoes the same booking / transaction twice and expects a rejection.',
			<<<'DIFF'
				- $this->DB->stock_log()->where('id = :1 AND undone = 0', $bookingId)
				+ $this->DB->stock_log()->where('id = :1', $bookingId)
				DIFF,
		);
	}

	protected function replacements(): array
	{
		// no placeholder involved, so the guard can simply be deleted
		return [' AND undone = 0' => '', 'undone = 0 AND ' => ''];
	}
}
