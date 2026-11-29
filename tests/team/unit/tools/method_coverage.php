<?php

declare(strict_types=1);

// Prints per-method line / branch / path coverage of Grocy\Services\StockService from the
// serialized PHPUnit coverage (build/coverage/coverage.cov) as a Markdown table and, optionally, JSON.
// Branch and path data come from Xdebug (pathCoverage="true"); a "branch" is an Xdebug
// opcode branch (edge set of the CFG), a "path" a complete entry-to-exit path.
//
// Usage (repo root):
//   php tests/team/unit/tools/method_coverage.php [build/coverage/coverage.cov] [out.json]

require_once dirname(__DIR__, 4) . '/packages/autoload.php';

$covFile = $argv[1] ?? 'build/coverage/coverage.cov';
$jsonOut = $argv[2] ?? null;

$data = require $covFile;
/** @var SebastianBergmann\CodeCoverage\Data\ProcessedCodeCoverageData $processed */
$processed = $data['codeCoverage'];

$class = new ReflectionClass(Grocy\Services\StockService::class);
$fileName = $class->getFileName();

$lineCoverage = null;
foreach ($processed->lineCoverage() as $file => $lines)
{
	// paths in the serialized data are relative to $data['basePath']
	$absolute = is_file($file) ? $file : $data['basePath'] . DIRECTORY_SEPARATOR . $file;
	if (realpath($absolute) === realpath($fileName))
	{
		$lineCoverage = $lines;
		$functionCoverage = $processed->functionCoverage()[$file] ?? [];
	}
}
if ($lineCoverage === null)
{
	fwrite(STDERR, "StockService.php not found in $covFile\n");
	exit(2);
}

$rows = [];
foreach ($class->getMethods() as $method)
{
	if ($method->getDeclaringClass()->getName() !== $class->getName())
	{
		continue;
	}
	$start = $method->getStartLine();
	$end = $method->getEndLine();
	$executable = 0;
	$executed = 0;
	foreach ($lineCoverage as $line => $tests)
	{
		if ($line >= $start && $line <= $end && $tests !== null)
		{
			$executable++;
			if (count($tests) > 0)
			{
				$executed++;
			}
		}
	}

	$fn = $functionCoverage[$class->getName() . '->' . $method->getName()] ?? null;
	$fnBranches = $fn === null ? [] : $fn->branches;
	$fnPaths = $fn === null ? [] : $fn->paths;
	$branches = count($fnBranches);
	$branchesHit = count(array_filter($fnBranches, static fn ($b) => !empty($b->hit)));
	$paths = count($fnPaths);
	$pathsHit = count(array_filter($fnPaths, static fn ($p) => !empty($p->hit)));

	$uncoveredLines = [];
	foreach ($lineCoverage as $line => $tests)
	{
		if ($line >= $start && $line <= $end && $tests !== null && count($tests) === 0)
		{
			$uncoveredLines[] = $line;
		}
	}
	$uncoveredBranches = [];
	foreach ($fnBranches as $id => $b)
	{
		if (empty($b->hit))
		{
			$uncoveredBranches[] = 'b' . $id . '@L' . $b->line_start . '-' . $b->line_end;
		}
	}

	$rows[] = [
		'method' => $method->getName(),
		'start' => $start,
		'end' => $end,
		'lines' => [$executed, $executable],
		'branches' => [$branchesHit, $branches],
		'paths' => [$pathsHit, $paths],
		'uncovered_lines' => $uncoveredLines,
		'uncovered_branches' => $uncoveredBranches,
	];
}

$pct = static fn (array $a): string => $a[1] === 0 ? 'n/a' : sprintf('%.2f%%', 100 * $a[0] / $a[1]);
echo "| Method | Lines | Line % | Branches | Branch % | Paths | Path % | Uncovered lines |\n|---|---|---|---|---|---|---|---|\n";
foreach ($rows as $r)
{
	printf(
		"| %s (L%d-%d) | %d/%d | %s | %d/%d | %s | %d/%d | %s | %s |\n",
		$r['method'], $r['start'], $r['end'],
		$r['lines'][0], $r['lines'][1], $pct($r['lines']),
		$r['branches'][0], $r['branches'][1], $pct($r['branches']),
		$r['paths'][0], $r['paths'][1], $pct($r['paths']),
		$r['uncovered_lines'] === [] ? '-' : implode(',', $r['uncovered_lines'])
	);
}

if ($jsonOut !== null)
{
	file_put_contents($jsonOut, json_encode($rows, JSON_PRETTY_PRINT));
}
