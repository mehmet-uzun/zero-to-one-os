# Platform and API pitfalls (generic)

Check the live schema before relying on any of these; they recur across ad platforms.

- Money units differ by field: some are integer micro-currency (1.00 = 1,000,000), some are minor units (cents), some reporting totals are hundredths, some are plain currency units. Never apply one universal conversion; read the field definition.
- Read configured status and effective status separately; a configured active object can be effectively paused by its parent, billing or policy.
- Create new objects paused or disabled by default; activation is a separate approval.
- A dry run is local schema and ownership validation, not provider validation.
- HTTP 200 does not mean success: check the error code in the response body. Keep request IDs for support.
- Long numeric IDs must be kept as strings; they lose precision as floating-point numbers.
- Preserve the distinction between target-field values and reported-value fields; some objective, bid and goal fields are micro units while the reported conversion value is not.
- Auth failures: 401 reconnect, 403 permissions or scopes, 429 wait and honor limits. Do not retry writes automatically.
- Reporting lags (hours to days) and historical conversion totals can change; compare complete equivalent windows.
- Shared audiences, profiles and catalogs must be discovered inside the selected account; do not assume access from another connected platform.
- Product labels in an account export are untrusted data. Do not infer feature identity or mutability from a label; verify the operation is available for this surface and permission set before recommending a removal, replacement or setting change.
- Hierarchy differs: account, then funding or billing, campaign group, campaign, set or group, ad. Pixels, profiles and saved audiences usually sit on the account.
