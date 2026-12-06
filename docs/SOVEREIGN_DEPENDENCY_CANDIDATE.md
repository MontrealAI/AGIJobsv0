# AGI Jobs v0 dependency candidate

The registry reported 20 high and one critical findings on the parent lockfile. The candidate reported four high and zero critical findings. The remaining direct high finding is in the legacy URI decoder. The candidate retains the legacy consumer's CommonJS dependency path. Dependency advisories and the hosted container OS image findings still require qualification before release.

A clean production dependency install ran under the enrolled Node.js 22.23.3 version with npm 10.9.9 and with package lifecycle scripts disabled. An ordinary archive creation and listing and a loopback WebSocket exchange passed. The smoke checks cover these installed interfaces. The original application sources and chain configuration are byte-identical to the parent.

The tested `package-lock.json` SHA-256 is `2ac56a3200fa1f987316b80a610ac53dc442fa29d8168f986a736a1375191f87`. The hosted SOVEREIGN work-order package and existing source-inventory failures are recorded independently. [Work-order PR](https://github.com/MontrealAI/AGIJobsv0/pull/4037) · [Container qualification](https://github.com/MontrealAI/AGIJobsv0/actions/runs/47673448585)
