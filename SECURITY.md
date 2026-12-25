# Security Notes

## Dependency exception: CVE-2026-137940 (pillow)

- **Package:** pillow 13.0.0 — transitive dependency of mlflow (image logging only)
- **Severity:** Medium (CVSS 5.7). Integer overflow in ImageMath DIV_I/MOD_I
  operators -> hardware divide exception (crash / DoS). Affects pillow < 13.1.0.
- **Fixed version:** expected in 13.1.0; NOT yet released on PyPI as of 2026-12-26
  (latest release: 13.0.0, 2026-10-16). pip-audit reports no fix version.

### Exposure analysis
- This service accepts text questions and returns text answers. It never decodes
  images and never calls ImageMath, so the vulnerable code path is unreachable.
- Impact if reached would be a process crash (availability), not code execution.
- Downgrading is not an option: 13.0.0 fixes several critical CVEs (RCE, heap
  overflows) present in older pillow releases.

### Decision
- CI runs `pip-audit --ignore-vuln CVE-2026-137940`. All OTHER vulnerabilities
  still block the pipeline.
- pillow is pinned to 13.0.0 in requirements.txt so the exception applies to one
  exact, audited version.

### Review trigger
- When pillow 13.1.0 lands on PyPI: bump the pin, delete the --ignore-vuln flag,
  re-run pip-audit, and remove this exception.
- Next review: 2027-01-15 (or earlier if the advisory changes).

Reference: https://nvd.nist.gov/vuln/detail/CVE-2026-137940