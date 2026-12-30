# Slice: app-store search ads platform

Platform slice `app-store` (ads inside an app store's search results and product pages). Categories: `measurement`, `structure`, `keywords`, `creative`, `budget`, `policy`.

| ID | Category | Sev | Check | Pass when | Evidence |
|---|---|---|---|---|---|
| APP-01 | measurement | critical | Store-level attribution interface integrated | the OS attribution token or framework is collected and sent to the measurement partner | integration record |
| APP-02 | measurement | high | Partner data reconciled with platform data | install and event counts reconciled by cohort; privacy thresholds acknowledged | partner vs platform table, same window |
| APP-03 | structure | medium | Campaign split by intent | brand, competitor, category, discovery separated | campaign list |
| APP-04 | keywords | medium | Search match is a deliberate choice | used for discovery with a harvest process; exact keywords for proven terms; negatives for overlap between groups | keyword report |
| APP-05 | keywords | medium | Search-term harvest cadence | new converting terms promoted; irrelevant terms excluded with evidence | search-term report |
| APP-06 | creative | medium | Custom product pages matched to keyword themes | page per intent where it is available | page list |
| APP-07 | creative | medium | Store listing quality | screenshots, preview and rating consistent with the ad promise | listing capture |
| APP-08 | budget | high | Bids and budgets per intent tied to payback | bid caps tied to payback or retention, not installs alone | economics |
| APP-09 | policy | medium | Experiment and policy | tests defined; guideline compliance checked | records |
