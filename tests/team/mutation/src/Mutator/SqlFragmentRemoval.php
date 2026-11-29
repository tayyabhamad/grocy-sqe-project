<?php

declare(strict_types=1);

namespace Grocy\Tests\Mutation\Mutator;

use Infection\Mutator\Mutator;
use PhpParser\Node;

/**
 * Base for business-rule mutators that neutralise one condition of an SQL WHERE string literal
 * passed to LessQL (->where('...', $params)). Grocy encodes several business rules only in such strings,
 * which none of Infection's built-in mutators touch.
 *
 * A condition that contains a placeholder (:2, :3) is not deleted but turned into a tautology that keeps
 * the placeholder, e.g. "location_id = :2" -> "(location_id = :2 OR 1 = 1)". Deleting it (version 1 of these
 * operators) left more bound parameters than placeholders, so PDO threw "Invalid parameter number" and the
 * mutant was killed by a crash instead of by a business-rule assertion.
 *
 * @implements Mutator<Node\Scalar\String_>
 */
abstract class SqlFragmentRemoval implements Mutator
{
	use BusinessRuleScope;

	/** @return array<string, string> fragment => replacement; the first fragment found in the literal is replaced */
	abstract protected function replacements(): array;

	public function getName(): string
	{
		$parts = explode(chr(92), static::class); // chr(92) = backslash

		return end($parts);
	}

	public function canMutate(Node $node): bool
	{
		if (!$node instanceof Node\Scalar\String_ || !self::isInBusinessRuleScope($node))
		{
			return false;
		}
		foreach (array_keys($this->replacements()) as $fragment)
		{
			if (str_contains($node->value, $fragment))
			{
				return true;
			}
		}

		return false;
	}

	public function mutate(Node $node): iterable
	{
		foreach ($this->replacements() as $fragment => $replacement)
		{
			if (str_contains($node->value, $fragment))
			{
				yield new Node\Scalar\String_(str_replace($fragment, $replacement, $node->value), $node->getAttributes());

				return;
			}
		}
	}
}
