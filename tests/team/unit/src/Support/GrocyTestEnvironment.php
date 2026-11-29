<?php

declare(strict_types=1);

namespace Grocy\Tests\Unit\Support;

use Grocy\Services\BaseService;
use Grocy\Services\DatabaseMigrationService;
use Grocy\Services\DatabaseService;
use Grocy\Services\LocalizationService;
use Grocy\Services\UsersService;
use ReflectionClass;
use RuntimeException;

/**
 * Boots just enough of Grocy to call the services directly (no HTTP, no Slim).
 *
 * - Defines the constants that public/index.php + app.php would define
 *   (GROCY_DATAPATH, GROCY_USER_ID, all settings from config-dist.php via Setting()).
 * - Builds a migrated "golden" SQLite DB once per migration set and caches it in the
 *   system temp dir (shared by all PHPUnit / Infection processes).
 * - Gives every test a fresh copy of the golden DB and resets the service singletons.
 *
 * Booting is lazy (first test's setUp), NOT in the PHPUnit bootstrap, so that a test that runs
 * in a separate process can define a different feature-flag constant before Grocy is booted
 * (see FreezingFeatureFlagOffTest).
 */
final class GrocyTestEnvironment
{
	private static bool $booted = false;

	private static string $dataPath;

	private static string $goldenDbPath;

	public static function repoRoot(): string
	{
		return dirname(__DIR__, 5);
	}

	/**
	 * @param array<string, mixed> $settingOverrides e.g. ['FEATURE_FLAG_STOCK_PRODUCT_FREEZING' => false]
	 */
	public static function boot(array $settingOverrides = []): void
	{
		if (self::$booted)
		{
			if ($settingOverrides !== [])
			{
				foreach ($settingOverrides as $name => $value)
				{
					if (constant('GROCY_' . $name) !== $value)
					{
						throw new RuntimeException("Grocy already booted with a different GROCY_$name; run this test in a separate process");
					}
				}
			}

			return;
		}

		$root = self::repoRoot();
		$base = rtrim(sys_get_temp_dir(), '/\\') . DIRECTORY_SEPARATOR . 'grocy-sqe-unit';
		if (!is_dir($base))
		{
			@mkdir($base, 0777, true);
		}

		// One private data folder per PHP process (Infection runs several processes in parallel)
		self::$dataPath = $base . DIRECTORY_SEPARATOR . 'run-' . getmypid() . '-' . bin2hex(random_bytes(4));
		mkdir(self::$dataPath, 0777, true);

		foreach ($settingOverrides as $name => $value)
		{
			define('GROCY_' . $name, $value);
		}

		if (!defined('GROCY_DATAPATH'))
		{
			define('GROCY_DATAPATH', self::$dataPath);
		}
		if (!defined('GROCY_IS_EMBEDDED_INSTALL'))
		{
			define('GROCY_IS_EMBEDDED_INSTALL', false);
		}
		if (!defined('GROCY_USER_ID'))
		{
			// User 1 = default "admin" user created by migration 0027
			define('GROCY_USER_ID', 1);
		}

		// Same as app.php: every setting not defined yet gets its default value
		require_once $root . '/config-dist.php';

		// Same error reporting as app.php in production mode
		error_reporting(E_ALL ^ (E_NOTICE | E_WARNING | E_DEPRECATED));

		self::$goldenDbPath = self::buildGoldenDatabase($base, $root);
		self::$booted = true;

		register_shutdown_function(static function (): void
		{
			self::resetSingletons();
			self::removeDirectory(self::$dataPath);
		});
	}

	/**
	 * Fresh, migrated, empty-of-test-data database for the next test.
	 */
	public static function freshDatabase(): void
	{
		self::resetSingletons();
		$target = self::$dataPath . DIRECTORY_SEPARATOR . 'grocy.db';
		if (!@copy(self::$goldenDbPath, $target))
		{
			throw new RuntimeException('Could not copy golden DB to ' . $target . ' (is a connection still open?)');
		}
	}

	public static function dataPath(): string
	{
		return self::$dataPath;
	}

	/**
	 * Grocy keeps PDO/LessQL connections and caches in static properties.
	 * They must be dropped so the next test gets a new connection to its fresh DB copy.
	 */
	public static function resetSingletons(): void
	{
		self::setStatic(DatabaseService::class, 'DbConnection', null);
		self::setStatic(DatabaseService::class, 'DbConnectionRaw', null);
		self::setStatic(DatabaseService::class, 'instance', null);
		self::setStatic(BaseService::class, 'Instances', []);
		self::setStatic(UsersService::class, 'UserSettingsCache', []);
		self::setStatic(LocalizationService::class, 'InstanceMap', []);
		gc_collect_cycles();
	}

	private static function setStatic(string $class, string $property, mixed $value): void
	{
		$reflection = new ReflectionClass($class);
		$reflection->getProperty($property)->setValue(null, $value);
	}

	private static function buildGoldenDatabase(string $base, string $root): string
	{
		// Cache key: content of all migrations + version (a new migration => new golden DB)
		$hashContext = hash_init('sha256');
		$files = glob($root . '/migrations/*');
		sort($files);
		foreach ($files as $file)
		{
			hash_update($hashContext, basename($file));
			hash_update_file($hashContext, $file);
		}
		hash_update_file($hashContext, $root . '/version.json');
		hash_update($hashContext, \SQLite3::version()['versionString']);
		$golden = $base . DIRECTORY_SEPARATOR . 'golden-' . substr(hash_final($hashContext), 0, 16) . '.db';

		if (is_file($golden) && filesize($golden) > 0)
		{
			return $golden;
		}

		// Migrate into this process' data folder, then publish atomically
		$work = self::$dataPath . DIRECTORY_SEPARATOR . 'grocy.db';
		@unlink($work);
		self::resetSingletons();
		DatabaseMigrationService::GetInstance()->MigrateDatabase();
		self::resetSingletons();

		$tmp = $golden . '.' . getmypid() . '.tmp';
		if (!copy($work, $tmp))
		{
			throw new RuntimeException('Could not write golden DB ' . $tmp);
		}
		if (!@rename($tmp, $golden))
		{
			// Another process won the race; its copy is identical
			@unlink($tmp);
		}

		return $golden;
	}

	private static function removeDirectory(string $dir): void
	{
		if (!is_dir($dir))
		{
			return;
		}
		foreach (scandir($dir) as $entry)
		{
			if ($entry === '.' || $entry === '..')
			{
				continue;
			}
			$path = $dir . DIRECTORY_SEPARATOR . $entry;
			is_dir($path) ? self::removeDirectory($path) : @unlink($path);
		}
		@rmdir($dir);
	}
}
