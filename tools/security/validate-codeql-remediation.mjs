import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import sovereignScope from './sovereign-integration-protected-scope.cjs';
import { validateDiscoveryProtectedScope } from './discovery-protected-scope.mjs';
import {auditInstalledGitRoot,installedGit,validateInstalledProtectedScope,INSTALLED_PROTECTED_BASELINE} from './discovery-installed-protected-scope.mjs';

import {selectLedgerSource,verifyInstalledLedgerPrefix,verifyLedgerSourceClosure} from './discovery-installed-ledger-prefix.mjs';

const root = path.resolve(import.meta.dirname, '../..');
const git = (...args) => installedGit(root,...args);
const selectedSource = selectLedgerSource(git);
const {commit,tree,installed:installedEdition} = selectedSource;
if(installedEdition) auditInstalledGitRoot(root);
const directory = path.join(root, 'docs/security/remediation-2026-10-19');
const ledger = JSON.parse(fs.readFileSync(path.join(directory, 'findings.json'), 'utf8'));
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const key = result => {
  const loc = result.locations[0].physicalLocation;
  return JSON.stringify([result.ruleId, loc.artifactLocation.uri, loc.region]);
};
const results = [], rawRuns = [];
for (const [filename, expected] of [['original-codeql.zip', ledger.baseline.original.sha256], ['fresh-codeql.zip', ledger.baseline.fresh.sha256]]) {
  const file = path.join(directory, 'baseline', filename);
  assert.equal(sha256(fs.readFileSync(file)), expected, filename);
  const run = JSON.parse(execFileSync('unzip', ['-p', file, 'javascript.sarif'], { encoding: 'utf8', maxBuffer: 16 * 1024 * 1024 })).runs[0];
  rawRuns.push(run); results.push(run.results);
}
assert.deepEqual(results[0].map(key).sort(), results[1].map(key).sort(), 'fresh baseline must retain every result including duplicates');
assert.equal(results[0].length, 96);
assert.equal(ledger.findings.length, 96);
const allowed = new Set(['Fixed', 'Already fixed on selected baseline', 'Demonstrably false positive', 'Unresolved']);
const rules = new Map([rawRuns[0].tool.driver, ...rawRuns[0].tool.extensions].flatMap(component => component.rules ?? []).map(rule => [rule.id, rule]));
const counts = {}, ids = new Set();
for (const [index, finding] of ledger.findings.entries()) {
  assert.equal(finding.id, `F${String(index + 1).padStart(3, '0')}`);
  assert.ok(!ids.has(finding.id)); ids.add(finding.id);
  assert.equal(finding.rule, results[0][index].ruleId);
  const score = rules.get(finding.rule).properties?.['security-severity'] ?? null;
  assert.equal(finding.securityScore, score, `${finding.id}: scanner score changed`);
  assert.equal(finding.severity, score === null ? 'quality' : Number(score) >= 7 ? 'high' : 'medium', `${finding.id}: scanner severity changed`);
  assert.equal(finding.location.path, results[0][index].locations[0].physicalLocation.artifactLocation.uri);
  assert.deepEqual(finding.location.region, results[0][index].locations[0].physicalLocation.region);
  assert.ok(allowed.has(finding.disposition), finding.id);
  assert.ok(finding.owner && finding.exposure && finding.fixOrJustification && finding.dataflow, finding.id);
  if (finding.disposition === 'Unresolved') {
    assert.ok(finding.blocker && finding.nextAction, finding.id);
    if (process.argv.includes('--require-closed')) throw new Error(`${finding.id}: ${finding.blocker}`);
  } else {
    assert.ok(finding.regressionEvidence.length, finding.id);
    for (const evidence of finding.regressionEvidence) assert.ok(fs.existsSync(path.resolve(root, evidence.path)), `${finding.id}: missing ${evidence.path}`);
  }
  counts[finding.severity] ??= {};
  counts[finding.severity][finding.disposition] = (counts[finding.severity][finding.disposition] ?? 0) + 1;
}
assert.equal(ledger.riskAcceptance.length, 0, 'risk acceptance requires a separate explicit owner decision');
assert.equal(ledger.baseline.deployedJobsSource, '818b3a246871e4cd4dde86558dbb91ef82b15eef');
assert.equal(git('show', `${ledger.baseline.commit}:.github/codeql/config.yml`), fs.readFileSync(path.join(root, '.github/codeql/config.yml'), 'utf8').trim(), 'scanner query/path policy changed');
const protectedPath = file => /^(contracts\/|config\/|deployment-config\/|deployment\/|deployments\/)/.test(file) || /(?:compiler-evidence|compiler-provenance|mainnet-deployment|deployment-addresses|configuration-readback|solidity-compiler|ethereum-mainnet)/.test(file) || (/receipts/i.test(file) && /\.json$/.test(file));
const protectedFiles = git('ls-tree', '-r', '--name-only', ledger.baseline.commit).split('\n').filter(protectedPath);
if (installedEdition) assert.equal(INSTALLED_PROTECTED_BASELINE, '83065adf18a6ee987f8fa479a496a052d35db682');
const scopeBaseline = installedEdition ? INSTALLED_PROTECTED_BASELINE : ledger.baseline.commit;
const changes = git('diff', '--name-only', scopeBaseline, commit).split('\n').filter(Boolean);
const nativeEdition = sovereignScope.selected(git, commit);
assert.ok(!nativeEdition || installedEdition, 'SOVEREIGN source cannot downgrade the installed ledger edition');
let protectedScope;
if (nativeEdition) protectedScope = sovereignScope.verify(root, commit, git, changes.filter(protectedPath));
else if (installedEdition) protectedScope = validateInstalledProtectedScope(root, scopeBaseline, changes.filter(protectedPath));
else protectedScope = validateDiscoveryProtectedScope(root, ledger.baseline.commit, changes.filter(protectedPath));
const historicalProtectedPrefix = installedEdition
  ? verifyInstalledLedgerPrefix({ledgerBaseline:ledger.baseline,commit,tree,scope:protectedScope,readGit:git,protectedPath,nativeEdition})
  : null;
assert.equal(git('diff', '--name-only', commit), '', 'uncommitted tracked changes cannot be bound to HEAD qualification');
verifyLedgerSourceClosure({commit,installed:installedEdition,readGit:git});
assert.equal(ledger.qualification.productionApproved, false);
const result = { commit, tree, baselineResults: 96, counts, protectedFiles: protectedFiles.length, unchangedQueryConfiguration: true, ...(nativeEdition ? {sovereignIntegrationScope:protectedScope} : {discoveryScope:protectedScope}), historicalProtectedPrefix, sourceReviewed: false, nativeQualified: false, releaseQualified: false, publicationApproved: false, productionApproved: false };
const out = path.join(root, 'reports/security/remediation'); fs.mkdirSync(out, { recursive: true });
fs.writeFileSync(path.join(out, 'ledger-validation.json'), JSON.stringify(result, null, 2) + '\n');
console.log(JSON.stringify(result));
