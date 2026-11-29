# Mutation evidence — notes

* `baseline/` — first complete Infection run on the suite as it was before any mutation-driven test was added.
* `baseline-v2/` — the same 103 baseline tests with version 2 of the SQL operators (placeholder kept).
* `final/` — run after adding the MC/DC completion tests and the mutation-killer tests UT-MK-01..10.
* `recheck/` — only the 4 custom operators, after UT-MK-11 was added for the one new v2 survivor (L1577).
* Each folder: `infection.log` (text log, all mutants with diffs and the PHPUnit output), `infection.html`
  (Stryker HTML report), `infection.json.gz` (machine-readable JSON log, gzip-compressed losslessly because the raw file is ~51 MB; read with `gzip -dc infection.json.gz`), `summary.log`, `per-mutator.md`, `console.txt`
  (the full console output of the run, including the timing at the end).

Tool problems met while setting up (all worked around in the config, none affects the results):

1. `Unable to locate a phpunit executable` — Composer's vendor dir is `packages/`, so `phpUnit.customPath`
   points to `packages/phpunit/phpunit/phpunit`.
2. On Windows, Infection 0.35 passes `--coverage-xml=<tmpDir>` unquoted, so a `tmpDir` inside
   "...\Semester 6\..." is split at the space ("Test file ...coverage-xml not found"). `tmpDir` is therefore left at
   the default (system temp dir).
3. With a global/profile `ignore` list, custom mutators are wrapped in `Infection\Mutator\IgnoreMutator`; the HTML
   reporter then calls `IgnoreMutator::getDefinition()` and aborts ("does not have a definition") after all
   mutants ran. Custom mutators are therefore configured without `ignore` and restrict their scope themselves
   (`tests/team/mutation/src/Mutator/BusinessRuleScope.php`).
