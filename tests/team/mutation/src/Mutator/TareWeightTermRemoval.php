<?php

declare(strict_types=1);

namespace Grocy\Tests\Mutation\Mutator;

use Infection\Mutator\Definition;
use Infection\Mutator\Mutator;
use Infection\Mutator\MutatorCategory;
use PhpParser\Node;
use PhpParser\Node\Expr\BinaryOp;

/**
 * BR-03 custom operator: forgets the container (tare) weight in an arithmetic expression,
 * i.e. "$x - ...->tare_weight" becomes "$x" and "$a + ...->tare_weight" becomes "$a".
 *
 *   - $amount = $amount - $productDetails->stock_amount - $productDetails->product->tare_weight;
 *   + $amount = $amount - $productDetails->stock_amount;
 *
 * @implements Mutator<BinaryOp\Minus|BinaryOp\Plus>
 */
final class TareWeightTermRemoval implements Mutator
{
	use BusinessRuleScope;

	public static function getDefinition(): Definition
	{
		return new Definition(
			'BR-03: removes the tare_weight operand from a "+" or "-" expression (tare weight ignored).',
			MutatorCategory::SEMANTIC_REDUCTION,
			'Assert the exact posted (net) amount of tare-weight purchases and consumes.',
			<<<'DIFF'
				- $amount = $amount - $productDetails->stock_amount - $productDetails->product->tare_weight;
				+ $amount = $amount - $productDetails->stock_amount;
				DIFF,
		);
	}

	public function getName(): string
	{
		return 'TareWeightTermRemoval';
	}

	public function canMutate(Node $node): bool
	{
		if ((!$node instanceof BinaryOp\Minus && !$node instanceof BinaryOp\Plus) || !self::isInBusinessRuleScope($node))
		{
			return false;
		}

		return self::isTare($node->right) || self::isTare($node->left);
	}

	public function mutate(Node $node): iterable
	{
		// keep the non-tare operand (right operand checked first: "$x - tare" / "$x + tare")
		yield self::isTare($node->right) ? $node->left : $node->right;
	}

	private static function isTare(Node $node): bool
	{
		return $node instanceof Node\Expr\PropertyFetch
			&& $node->name instanceof Node\Identifier
			&& $node->name->toString() === 'tare_weight';
	}
}
