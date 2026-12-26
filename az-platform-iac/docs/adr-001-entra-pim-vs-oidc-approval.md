# ADR-001: Approval-Gated OIDC Elevation vs. Microsoft Entra ID PIM on the Free Track

**Status:** Accepted  
**Date:** 2026-12-26  
**Scope:** `rg-azsuite-free` (Projects F1–F6)

---

## Context

Enterprise Azure landing zones commonly use **Microsoft Entra ID Privileged Identity Management (PIM)** for Just-In-Time (JIT) role activation (`Eligible` vs. `Active` RBAC assignments with approval workflows and 1–4 hour expirations). However, **Entra ID PIM requires Microsoft Entra ID P2 licensing** (paid per-user subscription), which violates the **\$0 Free-Track constraint** of `azure-project-suite`.

Simultaneously, our live tenant management-group policy (`sys.mfa-delete`, audited via `@azure/mcp` `policy_assignment_list`) enforces MFA on all destructive resource deletes, and our CI/CD pipelines must never store long-lived Azure client secrets or grant standing `Owner`/`Contributor` credentials to PR workflows.

## Decision

Implement a **\$0 Dual-Identity OIDC + Approval-Gated Elevation Pattern**:

1. **Standing CI Identity (`uami-gh-oidc-ci`, Zero Write Access):**
   - Authenticated strictly via **GitHub Actions OIDC Federated Credentials** (`https://token.actions.githubusercontent.com`, audience `api://AzureADTokenExchange`) — **zero stored client secrets**.
   - Holds ONLY **`Reader`** (plus optional custom `Microsoft.Resources/deployments/whatIf/action`) scoped strictly to `rg-azsuite-free`.
   - Runs PR `what-if` previews (`validation-level: providerNoRbac`) and weekly Monday drift checks.
2. **Approval-Gated CD Elevation (GitHub Environment `free-track-prod`):**
   - Any mutating Bicep apply runs in a separate CD job tied to a dedicated GitHub Environment (`free-track-prod`) protected by **required human reviewers** and restricted to `refs/heads/main`.
   - Separate CD federated identity (`subject: repo:.../environment:free-track-prod`) cannot be invoked by unreviewed PR branches or forks.
3. **Time-Bound Local Operator Elevation & MFA Delete Gate:**
   - Interactive destructive operations require MFA-backed `az login --tenant <tenant>` (enforced at management-group scope by `sys.mfa-delete`).
   - Day-to-day IDE inspections use `@azure/mcp` in `--read-only` mode.

## Consequences

- **Pros:** **\$0 licensing cost**; zero long-lived secrets in GitHub; strict CI/CD least-privilege separation; full GitHub Actions + Azure Activity Log audit trail.
- **Trade-offs:** Lacks native Entra PIM self-service time-bound human role expiry in the Azure Portal; if migrating to an enterprise Paid Track org with Entra ID P2, convert human `Contributor`/`Key Vault Secrets Officer` assignments to PIM `Eligible` with 2-hour activation caps while keeping the exact same OIDC CI/CD separation unchanged.
