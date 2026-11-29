<?php

declare(strict_types=1);

namespace Grocy\Tests\Unit\Support;

use Grocy\Services\DatabaseService;

/**
 * Synthetic fixtures inserted directly into the per-test SQLite copy.
 * Nothing here is real data. The golden DB (after all migrations) contains only:
 * user 1 "admin", location 2 "Fridge", quantity units 2 "Piece" / 3 "Pack", shopping list 1.
 */
final class Fixtures
{
	public const FRIDGE = 2; // "Fridge", created by the migrations, is_freezer = 0

	public const QU_PIECE = 2;

	public const QU_PACK = 3;

	private static int $counter = 0;

	public function location(string $name, bool $isFreezer = false, bool $active = true): int
	{
		return $this->insert('locations', [
			'name' => $name,
			'is_freezer' => $isFreezer ? 1 : 0,
			'active' => $active ? 1 : 0,
		]);
	}

	/**
	 * @param array<string, mixed> $overrides column => value
	 */
	public function product(array $overrides = []): int
	{
		self::$counter++;
		$row = array_merge([
			'name' => 'UT Product ' . self::$counter,
			'location_id' => self::FRIDGE,
			'qu_id_purchase' => self::QU_PIECE,
			'qu_id_stock' => self::QU_PIECE,
			'qu_id_consume' => self::QU_PIECE,
			'qu_id_price' => self::QU_PIECE,
			'default_best_before_days' => 0,
			'default_best_before_days_after_freezing' => 0,
			'enable_tare_weight_handling' => 0,
			'tare_weight' => 0,
			'active' => 1,
		], $overrides);

		return $this->insert('products', $row);
	}

	/** Product with tare weight handling, e.g. a flour jar weighed with its container. */
	public function tareProduct(float $tareWeight = 200.0): int
	{
		return $this->product([
			'enable_tare_weight_handling' => 1,
			'tare_weight' => $tareWeight,
		]);
	}

	/**
	 * @param array<string, mixed> $values
	 */
	public function insert(string $table, array $values): int
	{
		$pdo = DatabaseService::GetInstance()->GetDbConnectionRaw();
		$columns = array_keys($values);
		$sql = 'INSERT INTO ' . $table . ' (' . implode(', ', $columns) . ') VALUES (' . implode(', ', array_fill(0, count($columns), '?')) . ')';
		$statement = $pdo->prepare($sql);
		$statement->execute(array_values($values));

		return (int)$pdo->lastInsertId();
	}

	/**
	 * @return list<object>
	 */
	public function query(string $sql, array $params = []): array
	{
		$statement = DatabaseService::GetInstance()->GetDbConnectionRaw()->prepare($sql);
		$statement->execute($params);

		return $statement->fetchAll(\PDO::FETCH_OBJ);
	}

	public function scalar(string $sql, array $params = []): mixed
	{
		$statement = DatabaseService::GetInstance()->GetDbConnectionRaw()->prepare($sql);
		$statement->execute($params);

		return $statement->fetchColumn();
	}

	public function setUserSetting(string $key, string $value, int $userId = 1): void
	{
		$this->insert('user_settings', ['user_id' => $userId, 'key' => $key, 'value' => $value]);
	}
}
