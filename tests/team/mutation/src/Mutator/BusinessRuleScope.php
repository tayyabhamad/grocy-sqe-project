<?php

declare(strict_types=1);

namespace Grocy\Tests\Mutation\Mutator;

use PhpParser\Node;

/**
 * Restricts a custom mutator to the in-scope business-rule methods.
 *
 * Infection's "ignore" settings wrap a mutator in Infection\Mutator\IgnoreMutator, and Infection 0.35's
 * HTML reporter then fails for custom mutators ("IgnoreMutator does not have a definition"). The custom
 * mutators therefore carry their scope themselves and are configured without "ignore".
 * Uses the node attributes set by Infection's ReflectionVisitor ("reflectionClass", "functionName").
 */
trait BusinessRuleScope
{
	/** Keep in sync with IN_SCOPE in tests/team/mutation/generate_config.py */
	private static array $inScopeMethods = ['AddProduct', 'ConsumeProduct', 'UndoBooking', 'UndoTransaction', 'ProductExists', 'LocationExists'];

	private static function isInBusinessRuleScope(Node $node): bool
	{
		$class = $node->getAttribute('reflectionClass');
		if ($class === null || !method_exists($class, 'getName') || $class->getName() !== 'Grocy\\Services\\StockService')
		{
			return false;
		}

		return in_array($node->getAttribute('functionName', ''), self::$inScopeMethods, true);
	}
}
