<?php

declare(strict_types=1);

// Prints the ACTUAL behaviour of Grocy 4.7.1 for each Area 1 defect (D-A1-01..05), on a fresh
// migrated test DB with synthetic fixtures. Evidence for docs/sqe/defects/found-area1.md.
// Usage (repo root): php tests/team/unit/tools/defect_probe.php

require_once dirname(__DIR__) . '/bootstrap.php';

use Grocy\Services\StockService;
use Grocy\Tests\Unit\Support\Fixtures;
use Grocy\Tests\Unit\Support\GrocyTestEnvironment;

GrocyTestEnvironment::boot();

function fresh(): Fixtures
{
	GrocyTestEnvironment::freshDatabase();

	return new Fixtures();
}

function state(Fixtures $fx, int $p): string
{
	$stock = (float)$fx->scalar('SELECT IFNULL(SUM(amount),0) FROM stock WHERE product_id = ?', [$p]);
	$journal = (float)$fx->scalar("SELECT IFNULL(SUM(amount),0) FROM stock_log WHERE product_id = ? AND undone = 0 AND transaction_type IN ('purchase','consume','inventory-correction')", [$p]);
	$rows = $fx->query('SELECT id, transaction_type, amount, undone, location_id FROM stock_log WHERE product_id = ? ORDER BY id', [$p]);
	$log = implode('; ', array_map(fn ($r) => "#{$r->id} {$r->transaction_type} {$r->amount} undone={$r->undone} loc={$r->location_id}", $rows));

	return "stock=$stock journal_balance=$journal | journal: $log";
}

function attempt(callable $fn): string
{
	try
	{
		$r = $fn();

		return 'RETURNED ' . var_export($r, true);
	}
	catch (\Exception $e)
	{
		return 'EXCEPTION "' . $e->getMessage() . '"';
	}
}

$s = static fn (): StockService => StockService::GetInstance();
$today = date('Y-m-d');
echo "Grocy defect probe - " . date('c') . ' - PHP ' . PHP_VERSION . ' - SQLite ' . \SQLite3::version()['versionString'] . "\n\n";

// D-A1-01 -----------------------------------------------------------------------------------
$fx = fresh();
$p = $fx->product();
$s()->AddProduct($p, 10, '2030-01-01', 'purchase', $today, null);
$purchase = (int)$fx->scalar('SELECT MAX(id) FROM stock_log WHERE product_id = ?', [$p]);
$s()->ConsumeProduct($p, 4, false, 'consume');
echo "D-A1-01 undo purchase after partial consume\n  before: " . state($fx, $p) . "\n";
echo '  UndoBooking(purchase #' . $purchase . '): ' . attempt(fn () => $s()->UndoBooking($purchase)) . "\n";
echo '  after:  ' . state($fx, $p) . "\n\n";

// D-A1-02 -----------------------------------------------------------------------------------
$fx = fresh();
$p = $fx->product();
$s()->AddProduct($p, 2, '2030-01-01', 'purchase', $today, null);
$s()->AddProduct($p, 8, '2031-01-01', 'purchase', $today, null);
$specific = $fx->query('SELECT stock_id FROM stock WHERE product_id = ? ORDER BY id', [$p])[0]->stock_id;
echo "D-A1-02 consume 5 from a specific stock entry holding 2 (total stock 10)\n  before: " . state($fx, $p) . "\n";
echo '  ConsumeProduct(amount 5, stock_entry ' . $specific . '): ' . attempt(fn () => $s()->ConsumeProduct($p, 5, false, 'consume', $specific)) . "\n";
echo '  after:  ' . state($fx, $p) . "\n\n";

// D-A1-03 -----------------------------------------------------------------------------------
$fx = fresh();
$p = $fx->product();
echo "D-A1-03 purchase with due date at non-existent location 999999\n";
echo '  AddProduct(location 999999, due 2030-01-01): ' . attempt(fn () => $s()->AddProduct($p, 1, '2030-01-01', 'purchase', $today, null, 999999)) . "\n";
echo '  after:  ' . state($fx, $p) . "\n";
echo '  same without due date: ' . attempt(fn () => $s()->AddProduct($p, 1, null, 'purchase', $today, null, 999999)) . "\n\n";

// D-A1-04 -----------------------------------------------------------------------------------
$fx = fresh();
$p = $fx->tareProduct(200);
$s()->AddProduct($p, 1200, '2030-01-01', 'purchase', $today, null);
echo "D-A1-04 tare product (tare 200, net 1000 => gross 1200), consume with gross 1300\n  before: " . state($fx, $p) . "\n";
echo '  ConsumeProduct(amount 1300): ' . attempt(fn () => $s()->ConsumeProduct($p, 1300, false, 'consume')) . "\n";
echo '  after:  ' . state($fx, $p) . "\n\n";

// D-A1-05 -----------------------------------------------------------------------------------
$fx = fresh();
$parent = $fx->product(['no_own_stock' => 1]);
$child = $fx->product(['parent_product_id' => $parent]);
$s()->AddProduct($child, 5, '2030-01-01', 'purchase', $today, null, Fixtures::FRIDGE);
echo "D-A1-05 parent (no own stock) with sub product holding 5; consume 2 of the parent with substitution\n";
echo '  aggregated stock of parent (GetProductDetails stock_amount_aggregated): ' . $s()->GetProductDetails($parent)['stock_amount_aggregated'] . "\n";
echo '  ConsumeProduct(parent, 2, allowSubproductSubstitution=true): ' . attempt(fn () => $s()->ConsumeProduct($parent, 2, false, 'consume', 'default', null, null, $tid, true)) . "\n";
echo '  child after: ' . state($fx, $child) . "\n";

GrocyTestEnvironment::resetSingletons();
