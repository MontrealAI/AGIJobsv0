import test from 'node:test';
import assert from 'node:assert/strict';
import { selectSovereignOrder } from '../../../integrations/alpha-agent/sovereign-work-order.mjs';
import { createInvoiceJobs } from '../src/invoice.mjs';
import { sealWorkOrder } from '../src/compiler.mjs';

const job = await sealWorkOrder(createInvoiceJobs().find(order => order.family === 'evidence'));
const input = {
  schema: 'alpha.sovereign-order.v1',
  handoffSha256: '1'.repeat(64),
  sourceSha256: '2'.repeat(64),
  jobs: [job],
};

test('selects the exact unsigned draft without reinterpreting its original budget', async () => {
  const exported = await selectSovereignOrder(input, job.jobId);
  assert.equal(exported.target, 'sovereign-test');
  assert.equal(exported.deliverable, 'alpha-catalog-reconciliation');
  assert.deepEqual(exported.order, { jobId: job.jobId, missionId: job.missionId, digest: job.digest });
  assert.equal(Object.hasOwn(exported.order, 'budget'), false);
  assert.equal(exported.handoffSha256, input.handoffSha256);
});

test('refuses an ambiguous, modified, or previously authorized order', async () => {
  for (const jobs of [
    [job, job],
    [{ ...job, objective: 'Different acceptance target' }],
    [{ ...job, signatureStatus: 'AUTHORIZED_SIGNATURE' }],
    [await sealWorkOrder(createInvoiceJobs().find(order => order.family === 'challenge'))],
  ]) {
    await assert.rejects(selectSovereignOrder({ ...input, jobs }, job.jobId));
  }
  await assert.rejects(selectSovereignOrder(input, 'missing-job'));
});
