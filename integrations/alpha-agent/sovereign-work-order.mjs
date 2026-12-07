import { pathToFileURL } from 'node:url';
import { canonicalize } from '../../packages/successor-core/src/integrity.mjs';
import { verifyWorkOrderSeal } from '../../packages/successor-core/src/compiler.mjs';
import { readJsonFile } from '../../packages/successor-core/src/json-file.mjs';

const sha256 = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);

/** Bind a catalog delivery to its sealed parent evidence order before TEST funding. */
export async function selectSovereignOrder(exported, jobId) {
  if (
    exported?.schema !== 'alpha.sovereign-order.v1' ||
    !sha256(exported.handoffSha256) || !sha256(exported.sourceSha256) ||
    !Array.isArray(exported.jobs)
  ) throw new Error('A validated Alpha sovereign-order export is required.');

  const matches = exported.jobs.filter(job => job?.jobId === jobId);
  if (matches.length !== 1) throw new Error('Select one exact work-order ID from the Alpha export.');
  const [order] = matches;
  if (
    order.family !== 'evidence' || order.state !== 'DRAFT' || order.signatureStatus !== 'UNSIGNED_COMMITMENT' ||
    !await verifyWorkOrderSeal(order)
  ) throw new Error('Select the intact, sealed and unsigned evidence work order.');
  return {
    schema: 'agijobsv0.sovereign-work-order.v1',
    target: 'sovereign-test',
    deliverable: 'alpha-catalog-reconciliation',
    handoffSha256: exported.handoffSha256,
    sourceSha256: exported.sourceSha256,
    order: { jobId: order.jobId, missionId: order.missionId, digest: order.digest },
  };
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  try {
    if (process.argv.length !== 4) {
      throw new Error('Usage: node sovereign-work-order.mjs ALPHA-ORDER.json JOB-ID');
    }
    const exported = readJsonFile(process.argv[2], { maxBytes: 2_000_000 });
    const order = await selectSovereignOrder(exported, process.argv[3]);
    process.stdout.write(canonicalize(order) + '\n');
  } catch (error) {
    process.stderr.write('SOVEREIGN work order refused: ' + error.message + '\n');
    process.exitCode = 1;
  }
}
