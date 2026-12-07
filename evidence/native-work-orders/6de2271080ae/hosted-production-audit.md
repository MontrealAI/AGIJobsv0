# Hosted production audit at 6de22710

The untouched GitHub Actions archive `hosted-production-audit-16031284624.zip` is 47,682 bytes. Its SHA-256, `006c99b9d9e335c74c5183c763d62fa3f36a01f262ef79aa0274d0162a91937b`, matches the service artifact record. [Original artifact](https://github.com/MontrealAI/AGIJobsv0/actions/runs/47755808851/artifacts/16031284624) · [Hosted job](https://github.com/MontrealAI/AGIJobsv0/actions/runs/47755808851/job/146418779568)

The current root production audit returned zero high and critical findings. The full 22-lock production scan identified high findings in 15 distinct dependency graphs, including one pnpm workspace. The four underlying upstream advisories affect ws, Effect, DOMPurify and follow-redirects. The source-bound summary, per-lock npm and pnpm reports and exact failure logs are included. This is an unfavorable source-specific result retained independently of subsequent versions.
